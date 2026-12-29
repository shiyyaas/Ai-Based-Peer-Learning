"""Generate a synthetic student cohort for peer-matching experiments.

The generator is deliberately documented and seeded so the benchmark can be
reproduced exactly. It is NOT real student data and its labels are simulated.

Design
------
Every student has a public profile (what the platform can see) plus two hidden
attributes that no matching algorithm may use:

* ``concept_vec`` - a 8-dim vector of the subject they most want help with
  (or teach). Subjects in the same domain share a component, so "Python" and
  "Data Structures" are partly similar.
* ``private_pref`` - an idiosyncratic 8-dim taste vector.

A pair is "accepted" with probability sigmoid(utility) where utility rewards
concept similarity, availability overlap, role fit (teacher clearly ahead of
learner) and hidden taste similarity. Because two of the four terms are hidden,
no scorer can recover the labels perfectly. Reported metrics therefore compare
heuristics *relative to each other*, not against real-world accuracy.
"""

from __future__ import annotations

import json
import math
import random
from dataclasses import dataclass, field, asdict
from pathlib import Path

DOMAINS = {
    "computing": [
        "Python Programming",
        "Data Structures",
        "Database Systems",
        "Operating Systems",
        "Computer Networks",
        "Machine Learning",
        "Web Development",
    ],
    "mathematics": [
        "Discrete Mathematics",
        "Linear Algebra",
        "Probability and Statistics",
        "Calculus",
        "Numerical Methods",
    ],
    "commerce": [
        "Financial Accounting",
        "Business Statistics",
        "Corporate Law",
        "Taxation",
        "Economics",
    ],
    "languages": [
        "Academic English",
        "Malayalam Writing",
        "Technical Communication",
        "Hindi",
    ],
    "science": [
        "Physics",
        "Chemistry",
        "Environmental Science",
        "Biotechnology",
    ],
    "design": [
        "UI Design",
        "Graphic Design",
        "Digital Media",
    ],
}

SLOTS = ["mon_eve", "tue_eve", "wed_eve", "sat_morn", "sat_aft", "sun_eve"]
LEVELS = ["beginner", "intermediate", "advanced"]
MODES = ["online", "in_person", "either"]
LANGUAGES = ["english", "malayalam", "mixed"]

DIM = 8
SEED = 20261229


@dataclass
class Student:
    student_id: str
    year: int
    teaches: list[str]
    teach_level: dict[str, str]
    learns: list[str]
    learn_level: dict[str, str]
    availability: list[str]
    mode: str
    language: str
    profile_completeness: str  # "complete" | "sparse" | "new"
    concept_vec: list[float] = field(default_factory=list)
    private_pref: list[float] = field(default_factory=list)

    def public_view(self) -> dict:
        data = asdict(self)
        data.pop("concept_vec")
        data.pop("private_pref")
        return data


def subject_table(rng: random.Random | None = None) -> dict[str, list[float]]:
    rng = rng or random.Random(SEED)
    domain_index = {d: i for i, d in enumerate(DOMAINS)}
    table: dict[str, list[float]] = {}
    for domain, subjects in DOMAINS.items():
        anchor = [0.0] * DIM
        anchor[domain_index[domain]] = 1.0
        for subject in subjects:
            jitter = [rng.gauss(0, 0.35) for _ in range(DIM)]
            table[subject] = [a + b for a, b in zip(anchor, jitter)]
    return table


def cosine(a: list[float], b: list[float]) -> float:
    dot = sum(x * y for x, y in zip(a, b))
    na = math.sqrt(sum(x * x for x in a)) or 1e-9
    nb = math.sqrt(sum(y * y for y in b)) or 1e-9
    return dot / (na * nb)


def availability_overlap(a: list[str], b: list[str]) -> float:
    if not a or not b:
        return 0.0
    return len(set(a) & set(b)) / min(len(a), len(b))


def role_fit(student_level: str, candidate_level: str) -> float:
    gap = LEVELS.index(candidate_level) - LEVELS.index(student_level)
    if gap >= 2:
        return 1.0
    if gap == 1:
        return 0.85
    if gap == 0:
        return 0.45
    return -0.6


def true_utility(learner: Student, candidate: Student) -> float:
    """Hidden compatibility, used only to simulate acceptance labels."""
    table = _TABLE
    if not learner.learns or not candidate.teaches:
        concept = 0.0
    else:
        concept = max(
            cosine(table[sub_l], table[sub_t])
            for sub_l in learner.learns
            for sub_t in candidate.teaches
        )
    avail = availability_overlap(learner.availability, candidate.availability)
    role_pairs = [
        role_fit(learner.learn_level[l], candidate.teach_level[t])
        for l in learner.learns
        for t in candidate.teaches
    ]
    best_role = max(role_pairs) if role_pairs else 0.0
    taste = cosine(learner.private_pref, candidate.private_pref)
    return 1.5 * concept + 1.1 * avail + 1.0 * best_role + 0.8 * taste - 2.35


def sigmoid(x: float) -> float:
    return 1.0 / (1.0 + math.exp(-x))


_TABLE = subject_table()


def make_student(rng: random.Random, idx: int, completeness: str) -> Student:
    all_subjects = list(_TABLE)
    if completeness == "new":
        # A new user states one learning goal but has not yet offered to teach
        # anything or set availability.
        n_teach, n_learn = 0, 1
    elif completeness == "sparse":
        n_teach, n_learn = rng.choice([0, 1, 1]), 1
    else:
        n_teach, n_learn = rng.choice([1, 2, 3]), rng.choice([0, 1, 1, 2])

    teaches = rng.sample(all_subjects, n_teach)
    remaining = [s for s in all_subjects if s not in teaches]
    learns = rng.sample(remaining, n_learn)
    teach_level = {s: rng.choice(["intermediate", "advanced"]) for s in teaches}
    learn_level = {s: rng.choice(LEVELS) for s in learns}

    slots = [] if completeness == "new" else rng.sample(SLOTS, rng.choice([2, 2, 3, 4]))
    concept = _TABLE[rng.choice(learns or teaches)]
    noise = [rng.gauss(0, 0.5) for _ in range(DIM)]

    return Student(
        student_id=f"S{idx:04d}",
        year=rng.choice([1, 1, 2, 2, 3]),
        teaches=teaches,
        teach_level=teach_level,
        learns=learns,
        learn_level=learn_level,
        availability=slots,
        mode=rng.choice(MODES),
        language=rng.choice(LANGUAGES),
        profile_completeness=completeness,
        concept_vec=[c + n for c, n in zip(concept, noise)],
        private_pref=[rng.gauss(0, 1) for _ in range(DIM)],
    )


def build_cohort(n: int = 300) -> list[Student]:
    rng = random.Random(SEED)
    students: list[Student] = []
    for i in range(n):
        roll = rng.random()
        completeness = "new" if roll < 0.12 else "sparse" if roll < 0.32 else "complete"
        students.append(make_student(rng, i, completeness))
    return students


def build_labels(students: list[Student], label_seed: int = 7) -> dict[tuple[int, int], dict]:
    """{(learner_idx, candidate_idx): {"expected": p, "accepted": 0/1}}."""
    rng = random.Random(label_seed)
    labels: dict[tuple[int, int], dict] = {}
    for i, learner in enumerate(students):
        for j, candidate in enumerate(students):
            if i != j:
                p = sigmoid(true_utility(learner, candidate))
                labels[(i, j)] = {"expected": p, "accepted": int(rng.random() < p)}
    return labels


if __name__ == "__main__":
    cohort = build_cohort()
    out = Path(__file__).with_name("cohort_public.json")
    out.write_text(json.dumps([s.public_view() for s in cohort], indent=1))
    print(f"wrote {len(cohort)} students to {out}")
