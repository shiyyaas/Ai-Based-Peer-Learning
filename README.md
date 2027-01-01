# AI-Based Peer Learning and Higher Education Recommendation Platform

A research phase for a web application that (a) connects students for peer learning
and (b) recommends higher-education programmes and institutions a student is
eligible for. The project is scoped to Kerala, with Mahatma Gandhi University
programmes and the KEAM professional-course route as the verified data sources.

The [CampusBridge frontend](frontend/README.md) implements the 22-screen
browser demo with synthetic data. The research studies and reproducible
experiments document the proposed production scope and recommendation methods.

## Documents

| Document | What it is |
|---|---|
| [CORE.md](CORE.md) | Approved project abstract and scope |
| [Frontend](frontend/README.md) | Local setup, routes, test commands and design handoff |
| [Backend](backend/README.md) | FastAPI service, database setup, migrations, seeds and test commands |
| [DESIGN.md](DESIGN.md) | Project visual system (palette, type, spacing and components) |
| [R18 — website UI research](docs/research/R18-website-ui-and-screen-inventory.md) | Competitor interface evidence, sitemap, screen inventory, actions and responsive layouts |
| [AGENTS.md](AGENTS.md) | Research, evidence, privacy and development rules |
| [RESEARCH_PLAN.md](RESEARCH_PLAN.md) | Revised plan: work packages, evidence scale, decision rubric |
| [docs/research/](docs/research/README.md) | Research index, source registry, decision log, MVP and roadmap |
| [docs/research/MVP-AND-ROADMAP.md](docs/research/MVP-AND-ROADMAP.md) | What to build, user stories, phases, uncertainties |
| [docs/research/DECISION-LOG.md](docs/research/DECISION-LOG.md) | Every technical decision and what was rejected |
| [R17: technology stack review](docs/research/R17-tech-stack-stitch-supabase.md) | Stitch-first React/Vite/Tailwind + FastAPI + Supabase proposal |

## Experiments

```bash
# peer matching: 8 strategies on a seeded synthetic cohort
cd experiments/peer_matching
python3 -m unittest test_scorers
python3 evaluate.py --n 300
python3 scaling.py

# programme eligibility: three-valued rule engine on a 96-cell golden set
cd ../programme_recommendation
python3 -m unittest test_eligibility
python3 evaluate.py
```

The peer experiment needs `numpy` and `scikit-learn`; the programme experiment needs
nothing beyond the standard library.

## What the research concluded, briefly

- **No novelty claim.** Peer tutoring, study-community matching, college discovery
  and a Kerala government career portal all exist. The defensible position is depth
  in Kerala eligibility rules plus peer connection, with explanations and no
  admission-chance prediction.
- **Soft reciprocity, not strict exchange.** A reciprocal score with a one-way
  helper mode produced 0.269 mutual acceptance at 5 against a 0.086 base rate in
  simulation; a strict mutual-exchange filter lost coverage and accuracy.
- **Eligibility is a rule engine, not a filter.** 96 of 96 hand-derived verdicts
  matched; an eligibility-blind baseline put an ineligible programme in 28.3% of
  top-5 slots.
- **Small and verified beats large and unverified.** 100–150 programme records,
  each with a source, academic year and validity window, is what the team can
  actually maintain.

## Honesty note

Results in the experiments are **simulated or illustrative**, not real student
outcomes. The programme catalogue uses real eligibility rules but illustrative
institutions and fees. See the honesty note in
[docs/research/README.md](docs/research/README.md).

## Status

Research phase complete (R00–R14), with R15 and R16 defined. The browser demo
implements the R17 frontend stack and the 22 core screens from R18.
