"""Evaluate the eligibility-aware recommender on crafted student profiles.

Twelve profiles are hand-built to cover the awkward cases: missing stream,
missing marks, missing entrance exam, non-science streams, postgraduate
applicants and a narrow budget. Expected verdicts were derived by hand from the
catalogue rules, so this doubles as a regression test of the rule engine.

Writes results_programme_recommendation.json and prints two tables.
"""

from __future__ import annotations

import json
from pathlib import Path

from eligibility import check_eligibility
from rank import content_only_baseline, recommend

HERE = Path(__file__).parent

PROFILES = {
    "science_strong": {
        "plus_two_stream": "science",
        "plus_two_subjects": ["Mathematics", "Physics", "Chemistry", "Computer Science"],
        "plus_two_percent": 82,
        "district": "Kottayam",
        "annual_budget_inr": 30000,
        "target_level": "UG",
        "interest_tags": ["computing", "software"],
    },
    "commerce_mid": {
        "plus_two_stream": "commerce",
        "plus_two_subjects": ["Accountancy", "Business Studies", "Economics"],
        "plus_two_percent": 68,
        "district": "Ernakulam",
        "annual_budget_inr": 20000,
        "target_level": "UG",
        "interest_tags": ["commerce", "finance"],
    },
    "arts_low": {
        "plus_two_stream": "arts",
        "plus_two_subjects": ["History", "Malayalam", "English"],
        "plus_two_percent": 55,
        "district": "Thrissur",
        "annual_budget_inr": 15000,
        "target_level": "UG",
        "interest_tags": ["design"],
    },
    "empty_profile": {
        "plus_two_stream": "unknown",
        "plus_two_subjects": [],
        "plus_two_percent": None,
        "district": None,
        "annual_budget_inr": None,
        "target_level": "UG",
        "interest_tags": ["computing"],
    },
    "science_low_marks": {
        "plus_two_stream": "science",
        "plus_two_subjects": ["Mathematics", "Physics", "Chemistry"],
        "plus_two_percent": 40,
        "district": "Kannur",
        "annual_budget_inr": 60000,
        "target_level": "UG",
        "interest_tags": ["computing", "engineering"],
    },
    "pg_applicant": {
        "plus_two_stream": None,
        "plus_two_subjects": [],
        "plus_two_percent": None,
        "completed_degree": "BCA",
        "district": "Kottayam",
        "annual_budget_inr": 50000,
        "target_level": "PG",
        "interest_tags": ["computing", "software"],
    },
    "science_with_keam": {
        "plus_two_stream": "science",
        "plus_two_subjects": ["Mathematics", "Physics", "Chemistry", "Computer Science"],
        "plus_two_percent": None,
        "entrance_exams": {"KEAM": 5000},
        "district": "Kannur",
        "annual_budget_inr": 70000,
        "target_level": "UG",
        "interest_tags": ["computing"],
    },
    "commerce_with_cs": {
        "plus_two_stream": "commerce",
        "plus_two_subjects": ["Accountancy with Computer Applications", "Computer Science", "Mathematics"],
        "plus_two_percent": 75,
        "district": "Ernakulam",
        "annual_budget_inr": 40000,
        "target_level": "UG",
        "interest_tags": ["computing", "ai"],
    },
    "unknown_stream_with_subjects": {
        "plus_two_stream": None,
        "plus_two_subjects": ["Mathematics", "Physics", "Chemistry"],
        "plus_two_percent": 60,
        "district": "Palakkad",
        "annual_budget_inr": 30000,
        "target_level": "UG",
        "interest_tags": ["science", "computing"],
    },
    "science_biology": {
        "plus_two_stream": "science",
        "plus_two_subjects": ["Physics", "Chemistry", "Biology"],
        "plus_two_percent": 88,
        "district": "Thrissur",
        "annual_budget_inr": 30000,
        "target_level": "UG",
        "interest_tags": ["science"],
    },
    "arts_economics": {
        "plus_two_stream": "arts",
        "plus_two_subjects": ["Economics", "History", "Political Science"],
        "plus_two_percent": 62,
        "district": "Kollam",
        "annual_budget_inr": 12000,
        "target_level": "UG",
        "interest_tags": ["commerce"],
    },
    "science_tight_budget": {
        "plus_two_stream": "science",
        "plus_two_subjects": ["Mathematics", "Statistics", "Computer Science"],
        "plus_two_percent": 47,
        "district": "Kollam",
        "annual_budget_inr": 5000,
        "target_level": "UG",
        "interest_tags": ["computing"],
    },
}

# Hand-derived expectations. "known_gap" marks a case where the simplified
# catalogue rule is looser than the prospectus text.
EXPECTED = {
    "science_strong": {
        "P-BCA-01": "eligible", "P-BCA-02": "eligible", "P-BSCS-01": "eligible",
        "P-IMCA-01": "eligible", "P-BCOM-01": "eligible", "P-BTECH-01": "unknown",
        "P-MCA-01": "unknown", "P-BSCE-01": "eligible",
    },
    "commerce_mid": {
        "P-BCA-01": "eligible", "P-BCA-02": "eligible", "P-BSCS-01": "ineligible",
        "P-IMCA-01": "eligible", "P-BCOM-01": "eligible", "P-BTECH-01": "ineligible",
        "P-MCA-01": "ineligible", "P-BSCE-01": "eligible",
    },
    "arts_low": {
        "P-BCA-01": "ineligible", "P-BCA-02": "ineligible", "P-BSCS-01": "ineligible",
        "P-IMCA-01": "ineligible", "P-BCOM-01": "ineligible", "P-BTECH-01": "ineligible",
        "P-MCA-01": "ineligible", "P-BSCE-01": "eligible",
    },
    "empty_profile": {
        "P-BCA-01": "unknown", "P-BCA-02": "unknown", "P-BSCS-01": "unknown",
        "P-IMCA-01": "unknown", "P-BCOM-01": "unknown", "P-BTECH-01": "unknown",
        "P-MCA-01": "unknown", "P-BSCE-01": "eligible",
    },
    "science_low_marks": {
        "P-BCA-01": "eligible", "P-BCA-02": "eligible", "P-BSCS-01": "eligible",
        "P-IMCA-01": "ineligible", "P-BCOM-01": "eligible", "P-BTECH-01": "unknown",
        "P-MCA-01": "unknown", "P-BSCE-01": "eligible",
    },
    "pg_applicant": {
        "P-BCA-01": "unknown", "P-BCA-02": "unknown", "P-BSCS-01": "unknown",
        "P-IMCA-01": "unknown", "P-BCOM-01": "unknown", "P-BTECH-01": "unknown",
        "P-MCA-01": "unknown", "P-BSCE-01": "eligible",
    },
    "science_with_keam": {
        "P-BCA-01": "eligible", "P-BCA-02": "eligible", "P-BSCS-01": "eligible",
        "P-IMCA-01": "unknown", "P-BCOM-01": "eligible", "P-BTECH-01": "eligible",
        "P-MCA-01": "unknown", "P-BSCE-01": "eligible",
    },
    "commerce_with_cs": {
        "P-BCA-01": "eligible", "P-BCA-02": "eligible", "P-BSCS-01": "ineligible",
        "P-IMCA-01": "eligible", "P-BCOM-01": "eligible", "P-BTECH-01": "ineligible",
        "P-MCA-01": "unknown", "P-BSCE-01": "eligible",
    },
    "unknown_stream_with_subjects": {
        "P-BCA-01": "eligible", "P-BCA-02": "eligible", "P-BSCS-01": "unknown",
        "P-IMCA-01": "eligible", "P-BCOM-01": "eligible", "P-BTECH-01": "unknown",
        "P-MCA-01": "unknown", "P-BSCE-01": "eligible",
    },
    "science_biology": {
        "P-BCA-01": "ineligible", "P-BCA-02": "ineligible", "P-BSCS-01": "ineligible",
        "P-IMCA-01": "ineligible", "P-BCOM-01": "ineligible", "P-BTECH-01": "ineligible",
        "P-MCA-01": "ineligible", "P-BSCE-01": "eligible",
    },
    "arts_economics": {
        "P-BCA-01": "ineligible", "P-BCA-02": "ineligible", "P-BSCS-01": "ineligible",
        "P-IMCA-01": "ineligible", "P-BCOM-01": "eligible", "P-BTECH-01": "ineligible",
        "P-MCA-01": "ineligible", "P-BSCE-01": "eligible",
    },
    "science_tight_budget": {
        "P-BCA-01": "eligible", "P-BCA-02": "eligible", "P-BSCS-01": "eligible",
        "P-IMCA-01": "eligible", "P-BCOM-01": "eligible", "P-BTECH-01": "ineligible",
        "P-MCA-01": "unknown", "P-BSCE-01": "eligible",
    },
}


def main():
    catalogue = json.loads((HERE / "catalogue.json").read_text())
    programmes = catalogue["programmes"]
    ids = [p["programme_id"] for p in programmes]

    rows = []
    mismatches = []
    for name, student in PROFILES.items():
        verdicts = {p["programme_id"]: check_eligibility(student, p) for p in programmes}
        statuses = {pid: v.status for pid, v in verdicts.items()}
        for pid in ids:
            if statuses[pid] != EXPECTED[name][pid]:
                mismatches.append(
                    {"profile": name, "programme": pid,
                     "expected": EXPECTED[name][pid], "actual": statuses[pid]}
                )
        rec = recommend(student, programmes, statuses, k=5)

        # constraint checks on the proposed output
        ineligible_ids = [pid for pid, s in statuses.items() if s == "ineligible"]
        unknown_ids = [pid for pid, s in statuses.items() if s == "unknown"]
        proposed_ids = [r["programme_id"] for r in rec["recommendations"]]
        base_ids = [r["programme_id"] for r in content_only_baseline(student, programmes, k=5)]

        rows.append({
            "profile": name,
            "counts": {
                "eligible": sum(1 for s in statuses.values() if s == "eligible"),
                "unknown": len(unknown_ids),
                "ineligible": len(ineligible_ids),
            },
            "proposed_top5": proposed_ids,
            "proposed_ineligible_in_top5": sum(1 for pid in proposed_ids if pid in ineligible_ids),
            "proposed_unknown_in_top5": sum(1 for pid in proposed_ids if pid in unknown_ids),
            "baseline_top5": base_ids,
            "baseline_ineligible_in_top5": sum(1 for pid in base_ids if pid in ineligible_ids),
            "explanations_complete": all(
                len(r["why"]) >= 3 and r["source"]["rule"] and r["admission_likelihood"] == "not_predicted"
                for r in rec["recommendations"]
            ),
            "missing_information_examples": {
                pid: verdicts[pid].missing_information
                for pid in unknown_ids[:3]
            },
        })

    total_cells = sum(len(EXPECTED[p]) for p in EXPECTED)
    summary = {
        "verdict_accuracy": round(1 - len(mismatches) / total_cells, 4),
        "verdict_cells": total_cells,
        "mismatches": mismatches,
        "proposed_ineligible_in_top5_total": sum(r["proposed_ineligible_in_top5"] for r in rows),
        "baseline_ineligible_in_top5_total": sum(r["baseline_ineligible_in_top5"] for r in rows),
        "baseline_top5_slots": 5 * len(rows),
        "baseline_constraint_violation_rate": round(
            sum(r["baseline_ineligible_in_top5"] for r in rows) / (5 * len(rows)), 4
        ),
        "profiles_with_complete_explanations": sum(r["explanations_complete"] for r in rows),
        "profiles": len(rows),
    }

    payload = {
        "meta": {
            "catalogue": "experiments/programme_recommendation/catalogue.json",
            "rules_verified_against": [s["url"] for s in catalogue["_README"]["eligibility_sources"]],
            "institutions_and_fees": "illustrative, not real",
        },
        "summary": summary,
        "per_profile": rows,
        "known_gaps": [
            "P-BCOM-01 encodes 'accountancy plus two more' as a flat required-any list, so it can mark "
            "an economics-only student eligible. The real rule is stricter.",
            "Eligibility fields are Plus-Two-centric. For PG programmes such as MCA the subject rule "
            "should be evaluated against the completed degree, which this catalogue cannot express.",
            "Keralite/non-Keralite nativity and reservation category rules are not encoded.",
            "Subject matching is exact-string after normalisation. Board-specific subject names "
            "('Accountancy' vs 'Book-Keeping and Accountancy') need a synonym table.",
            "Some rules combine 'all of' and 'two of' conditions; the schema supports all-of and "
            "any-of but not 'pick two of', so P-BCOM-01 remains an approximation.",
        ],
    }
    (HERE / "results_programme_recommendation.json").write_text(json.dumps(payload, indent=2))

    print(f"verdict accuracy: {summary['verdict_accuracy']:.2%} over {total_cells} rule cells")
    print(f"mismatches: {len(mismatches)}")
    for m in mismatches:
        print("  ", m)
    print()
    print(f"{'profile':32}{'elig':>6}{'unk':>5}{'inel':>6}{'inelig_in_top5':>16}{'baseline_viol':>15}")
    for r in rows:
        print(
            f"{r['profile']:32}{r['counts']['eligible']:6}{r['counts']['unknown']:5}"
            f"{r['counts']['ineligible']:6}{r['proposed_ineligible_in_top5']:16}"
            f"{r['baseline_ineligible_in_top5']:15}"
        )
    print()
    print(f"baseline (eligibility-blind) constraint violations: "
          f"{summary['baseline_ineligible_in_top5_total']}/{summary['baseline_top5_slots']} slots "
          f"({summary['baseline_constraint_violation_rate']:.1%})")
    print(f"profiles with complete explanations: "
          f"{summary['profiles_with_complete_explanations']}/{summary['profiles']}")


if __name__ == "__main__":
    main()
