# Research plan — AI-Based Peer Learning and Higher Education Recommendation Platform

**Status:** Initial software landscape completed; deep investigations proposed, not completed.  
**Date:** 29 December 2026  
**Authority:** [CORE.md](CORE.md) and [AGENTS.md](AGENTS.md).

## 1. What we are investigating

The project has two distinct recommendation problems: finding compatible peers (people-to-people) and finding appropriate colleges and courses (people-to-item). A shared student profile may connect them, but the usefulness of the combined experience must be tested rather than assumed.

Start broadly with existing products, implementations, datasets and academic approaches. Narrow only after identifying what already works, what is missing, what can legally be reused and what can realistically be evaluated in a BCA final-year project.

## 2. Rapid software-first landscape (completed initial scan)

Sources below were identified through web searches and, for selected GitHub projects, repository metadata, root directory and README inspection. Product descriptions are reported capabilities, not independent validation. No competitor applications were installed, no algorithms benchmarked and no dataset downloaded during this scan.

### 2.1 Peer learning, study partnerships and collaboration

| Software | Observed functionality | What to investigate deeply |
|---|---|---|
| [Knack](https://www.joinknack.com/students) | Course-specific peer tutoring; campus peers, messaging and online/in-person sessions | Tutor eligibility, course-level matching, verification and request/session lifecycle |
| [Schoolhouse.world](https://schoolhouse.world/faq/en/article/what-is-peer-tutoring-on-schoolhouseworld-1chutdl) | Peer-led small-group tutoring sessions | Group learning, tutor quality and safety; decide whether group sessions belong in MVP |
| [StudyTogether / StudyStream](https://www.studytogether.com/) | Virtual study rooms and a student study community | Engagement and session experience; distinguish focus rooms from academic matching |
| [StudyBuddy prototype](https://devpost.com/software/studybuddy-nmlria) | Reported matching by courses, study habits and availability, mutual connection and session coordination | Profile fields, matching signals, consent and scheduling; validate implementation if available |
| [StudyPair](https://apps.apple.com/in/app/studypair-study-together/id6814570837) | Student-profile discovery, mutual matching, messaging, block/report | Discovery controls and safety; product listing is not algorithm evidence |
| [SkillSwap](https://github.com/sahilppatel1807/skill_swap) | Flask campus skill exchange with skill posts, search, filters, requests, accepted connections and chat | Inspect models/routes/tests; compare its teach/learn workflow to reciprocal matching; license not established in initial metadata |
| [ComPAIR](https://github.com/ubc/compair) | Peer comparison/review of student work; GPL-3.0 | Adjacent peer-learning workflow, not a study-partner recommender; evaluate only if peer review is useful |

### 2.2 College and course discovery

| Software | Observed functionality | What to investigate deeply |
|---|---|---|
| [Shiksha](https://www.shiksha.com/college-admission-counselling) | Personalized college shortlist, eligibility and admission guidance | Inputs, explainability, filters, comparison and source freshness |
| [Careers360 College Predictor](https://university.careers360.com/college-predictor) | Exam/rank-based admission-chance guidance, specialization filtering and college comparisons | Differentiate historical cutoff predictions from qualification-based eligibility and preference ranking |
| [Collegedunia](https://play.google.com/store/apps/details?gl=in&hl=en&id=com.collegedunia) | College and course discovery with examination information | Course details, search and comparison UX; do not assume access to proprietary datasets |
| [Career Prayanam — Kerala Government](https://careerprayanam.education.kerala.gov.in/about) | Courses, institutions, fees, eligibility, scholarships, pathways and career guidance | Strong Kerala reference: information schema, coverage, update mechanism and data reuse permission |
| [Avanti College Predictor](https://github.com/avantifellows/college-predictor) | Indian exam and cutoff-based college lists, scholarship search; GPL-3.0 | Inspect data-sources, examConfig, ranking/filtering logic and data freshness; review GPL obligations before reuse |
| [Dronacharya](https://github.com/Harsh19012003/Dronacharya) | Flask/SQLite engineering-college shortlisting by marks, branches and location | Inspect database provenance, eligibility logic and security; no license established in initial metadata |

### 2.3 Overlap between both domains

| Software | Observed functionality | Implication |
|---|---|---|
| [Unibuddy Discover](https://unibuddy.com/discover/) | Prospective students discover institutions and connect with student ambassadors via institution/course/location filters | A direct challenge to a broad claim that college discovery and peer connection have never been combined |
| [Unibuddy social matching](https://help.unibuddy.co/en/articles/16354442-meet-your-future-uni-friends-with-social-matching-in-community) | Personalized matching within university communities | Study the distinction between social/ambassador matching and reciprocal academic teach/learn matching |
| [UCAS / Unibuddy](https://www.ucas.com/providers/our-products-and-services/student-recruitment-and-marketing/unibuddy) | Prospective students reach current students to understand university life | Investigate whether optional consent-based contact with students on a recommended course makes sense; do not add it automatically to approved scope |

**Initial conclusion:** Neither individual module is novel by itself. Even the overlap between education discovery and connecting students already exists. A possible research contribution is an evaluated, explainable academic teach/learn matching system paired with qualification-aware recommendations for further studies, potentially sharing a profile. This is a hypothesis requiring comparison, not a uniqueness claim.

### 2.4 Implementation and evidence leads

| Source | Relevance and caveat |
|---|---|
| [Recommenders](https://github.com/recommenders-team/recommenders) | MIT-licensed recommendation research/tooling examples; evaluate usefulness for baselines and ranking metrics rather than adopting a large framework automatically |
| [Educational peer helper recommendation](https://library.apsce.net/index.php/ICCE/article/view/4888) | 2024 graph-based recommendation study using learner/knowledge context; inspect full method, evaluation and data availability |
| [Palomares et al., reciprocal recommender review](https://doi.org/10.1016/j.inffus.2020.12.001) | People-to-people matching requires both sides' preferences; compare unilateral and reciprocal scoring approaches |
| [Recommender systems supporting learner agency](https://link.springer.com/article/10.1186/s41239-020-00219-w) | Educational recommendation review; inspect transparency, learner control and evaluation approaches |
| [AISHE institutional directory](https://dashboard.aishe.gov.in/hedirectory) / [AISHE OGD catalog](https://data.gov.in/dataset-group-name/AISHE) | Official Indian institution information and higher education statistics, not proof of current admission eligibility or comprehensive course-level coverage |
| [AIKosh AISHE universities dataset](https://aikosh.indiaai.gov.in/home/datasets/details/all_universities_as_per_aishe_dashboard.html) | Listed under Open Government License, India; investigate dataset currency, exact terms and fields before use |
| [MG University admissions](https://www.mgu.ac.in/admission/) | Official source for MGU admission routes; investigate programme/prospectus data and applicable academic year |
| [CEE Kerala](https://cee.kerala.gov.in/cee/index.php) | Official professional-course admission portal; identify relevant prospectuses and cutoff data only if those courses fall into project coverage |

## 3. Research methodology

Use a practical software landscape review followed by a focused evidence map inspired by [PRISMA-ScR](https://www.prisma-statement.org/scoping), which is a reporting checklist, not itself a complete research methodology. This quick scan is not a completed systematic or scoping review.

1. **Define questions:** Population (students), concept (peer matching or institution/course recommendation), context (higher education; geographic scope to be justified).
2. **Check existing repository research:** Review CORE, AGENTS, research index, existing studies, code and history. Avoid duplicating adequate prior work.
3. **Software first:** Search GitHub, deployed products, official help centers and demos. Record queries, dates, inclusion/exclusion reasons and whether evidence comes from documentation, source inspection or actual testing. For relevant code record commit, license, dependencies, data and runnable status. Prefer implementation evidence over marketing.
4. **Academic evidence:** Search Google Scholar, Semantic Scholar, arXiv, ACM/IEEE, Springer and other relevant venues; follow citations from promising studies. Prioritize relevant recent work with reproducible methods, retaining foundational papers regardless of date.
5. **Data discovery:** Prefer official institutions/portals and openly licensed datasets. Record geographic scope, year, fields, missingness, access method, license, refresh requirements and limitations. Never assume a public page authorizes scraping or redistribution.
6. **Screen and extract:** Deduplicate; include directly relevant peer matching, educational recommender, admission eligibility, data-source or architecture evidence. Exclude irrelevant social matching/course-content systems unless transferable, unsupported claims and unlicensed code/data from reuse. Record exclusions and unresolved questions.
7. **Synthesize:** Build comparison matrices, a gap map and decision log. Use primary sources and citations; separate verified facts, reported features, assumptions and experimental findings.
8. **Experiment:** Benchmark small, reproducible prototypes against simple baselines, using consented/anonymized or synthetic data as appropriate; distinguish simulated evaluation from actual user outcomes.
9. **Decision gate:** Choose the least complex option that provides measurable value and fits the available data, time and infrastructure. Record rejected alternatives and rationale.
10. **Document:** Commit focused studies with linked evidence, concise summaries, methods, results, limitations, decisions and next steps.

Search themes: "student study partner matching", "campus skill exchange", "peer tutor recommendation", "reciprocal recommender systems", "educational recommendation cold start", "college recommendation India", "programme eligibility Kerala admission prospectus", "higher education open data India", and variations using GitHub, academic databases, relevant institution names and regional terminology.

## 4. Deep research work packages

P0 = resolve before architecture or MVP commitment; P1 = resolve before developing the related feature; P2 = optional only if evidence and time justify it.

| ID / priority | Deep research questions | Methods and required deliverables |
|---|---|---|
| R01 / P0 | What existing software covers the two modules, including Kerala/India and combined platforms? | Expand §2 with more relevant projects rather than arbitrary counts. Inspect closest repos, license, release/commit, stack, actual workflows and algorithm evidence; feature matrix, competitor gaps, reuse/build decision. |
| R02 / P0 | Who are the users, what do they need, and when would they use both modules? | Map student, peer learner/teacher and higher-study applicant journeys. Conduct small voluntary adult-student interviews/surveys if approved; no unnecessary personal data. Document pain points, profile fields, role assumptions, core/non-core features and product integration hypothesis. |
| R03 / P0 | What constitutes useful peer compatibility? | Distinguish help-seeking, teaching, reciprocal exchange and study partnership; decide which are in scope. Compare exact tags, subject/course overlap, teach/learn direction, skill level, availability, language, preferences and opt-in constraints. Design normalized profile/skill taxonomy and test cases for missing, ambiguous and conflicting signals. |
| R04 / P0 | Which algorithm finds useful peers with little initial data? | Benchmark exact-filter and weighted scoring baselines, Jaccard/cosine or TF-IDF, reciprocal scoring (consider both parties), and optional semantic embeddings or graph methods. Compare quality, latency, cost, explainability and cold-start. Use mutual acceptance labels only when available; avoid training a model on invented labels and calling it real accuracy. Deliver algorithm selection and reproducible notebook/script. |
| R05 / P0 | Can we obtain trustworthy college/course/eligibility data? | Compare Career Prayanam, AISHE, UGC, AICTE where applicable, Kerala university CAP/prospectuses, CEE and institution websites. Check NIRF only as possible ranking metadata. Determine allowed access/reuse, organization/programme IDs, qualification prerequisites, subject/marks requirements, entry year, location, fees/uncertainty, provenance and refresh. Produce sample verified records, source registry, schema, coverage/missingness analysis and manual-curation fallback. |
| R06 / P0 | Which higher-study recommendation makes valid, personalized results? | Compare hard eligibility rules + preference ranking, content-based methods, constraint-aware multi-criteria scoring, optional learned ranking. Keep eligibility (eligible/ineligible/unknown) separate from preference score and historical cutoffs; no admission predictions unless appropriate historical data/evaluation exists. Test with profiles covering UG-to-PG/further-study pathways, ambiguous marks, missing fields and changed rules. Deliver explainable algorithm and validation sheet. |
| R07 / P0 | How do we measure actual effectiveness without misleading claims? | Design blinded or independent relevance judgments and held-out profiles; compare baseline vs candidates. Peer metrics: Precision@K, Recall@K, NDCG@K where labels permit, coverage, mutual fit/acceptance if observed, latency and no-match rate. Course metrics: verified eligibility errors, relevance/coverage, NDCG@K, unknown eligibility rate, provenance freshness. Record sample sizes, splits, seeds, uncertainty, error analysis and leakage checks. Evaluate usability separately. |
| R08 / P1 | What collaboration features are necessary after matching? | Inspect request/accept/decline, messaging, session scheduling and moderation workflows in comparable software. Decide smallest complete flow; compare REST polling vs WebSockets only if real-time chat is justified. Document state diagrams, failure cases and acceptance tests. |
| R09 / P1 | How do we make recommendations understandable and student-friendly? | Examine onboarding, editable preferences, why-this-match explanations, no-result and incomplete-data states, college detail/compare/save, mobile accessibility and navigation. Prototype original UI; test task completion with consenting users. Explain confidence and source dates; allow feedback and controls. |
| R10 / P1 | What architecture is simplest for the web application? | Compare relevant existing implementations; assess frontend framework, backend/API, relational vs document DB, auth, recommendation service, indexing/search, data import and moderation interfaces. Compare local development, deployment costs and integration complexity. Produce architecture diagram, schema/ERD, APIs, module boundaries and decision records; no mandatory remote builds. |
| R11 / P1 | How can student safety, privacy, integrity and bias be addressed? | Research applicable Indian privacy/education requirements with authoritative sources, verify whether minors are in scope, safe interaction design, minimal profile exposure, consent, block/report, retention/deletion, authentication and authorization, abuse controls, secure data handling, fairness by appropriate non-sensitive cohorts and audit logs. Draft threat model, permissions matrix and safeguards; do not treat legal research as legal advice. |
| R12 / P1 | How is the education catalog maintained and verified? | Compare official-source refresh, approved manual entry/import and validation pipeline; define deduplication, course/institution association, effective academic years, source conflicts, stale/unknown states and responsible update role. Test sample ingestion, updates and error handling. |
| R13 / P2 | Is the combination genuinely better than separate tools? | Compare shared onboarding vs separate workflows and optional connection to relevant peers; test with a small sample and avoid adding admission mentoring, live video, AI tutoring or additional roles unless evidence supports them and owner approves. Deliver measured usability insights and a realistic differentiation statement. |
| R14 / P2 | Is more advanced ML justified? | Only after real, sufficient, permitted interaction labels exist: compare collaborative filtering, hybrid models, learning-to-rank, semantic models or graph recommenders against the chosen baselines. Do not require LLMs, paid APIs or GPU training by default. Deliver go/no-go based on evidence and reproducibility. |

## 5. Sequence and decision gates

| Stage | Work | Must be true before moving on |
|---|---|---|
| A — Widen the evidence | R01, R02, begin R05 | We understand existing implementations, target users, possible overlap and initial data access; assumptions and exclusions recorded. |
| B — Establish feasibility | R03, R04, R05, R06, R07 | Verified sample college/course records with provenance; feasible peer profile schema; baseline prototypes and an evaluation protocol; no unsupported eligibility claims. |
| C — Define the product | R08, R09, R10, R11, R12 | MVP workflow, schema, API boundaries, privacy considerations, operating/maintenance plan and stack decisions justified by evidence. |
| D — Validate and narrow | Execute R07 experiments; R13/R14 only as justified | Report actual results, failures and limits; finalize research-backed implementation plan, not unconditional feature expansion. |

R05 should start early because the availability and refreshability of trustworthy programme data may determine the entire college recommendation scope. R04 and R06 are separate experiments: people-to-people compatibility is not equivalent to college ranking.

## 6. Proposed MVP boundary (subject to research and owner approval)

- Student profile with editable teach/learn subjects, skills and preferences; peer discovery with explanations and mutual connection workflow.
- Verified, deliberately bounded catalog of higher-education institutions and programmes; qualification-aware filtering and personalized, explainable ranking.
- A usable web interface; shared profile where fields genuinely overlap, with explicit consent/visibility settings.
- Any messaging, scheduling, group learning, mentor feature, admission prediction, broad nationwide catalog or advanced ML is conditional on evidence and feasibility.

A Kerala/MGU-oriented pilot is a **candidate**, not an approved geographic restriction. The research must determine the best population, course levels and data coverage. No tech stack or final algorithm is selected yet.

## 7. Reporting and repository structure

Keep this plan as the root index. Create focused Markdown studies under `docs/research/`, e.g. `R01-software-landscape.md`, `R04-peer-matching.md`, `R05-education-data.md` and `R06-college-recommendation.md`. Link each completed study here. Keep original evidence assets under `docs/research/assets/<study>/` only when useful and permitted.

Each report should contain:

- Executive summary, research questions and decision implications.
- Existing repository work and search protocol, dated sources and screening notes.
- Findings grouped by theme, comparison tables, source links, licenses and evidence quality.
- Practical example, test dataset/method and measured results if applicable; clearly label illustrations and pending tests.
- Limitations, gaps, recommended option, alternatives, implementation implications and next action.
- Evidence ledger: source URL/identifier, source type, date accessed, exact claim supported, applicability, reuse terms and verification level.

## 8. Completion criteria

The research phase is complete when the team can justify the target users and scope, distinguish this project from its closest alternatives without unsupported novelty claims, demonstrate an appropriate peer-matching baseline and a separate eligibility-aware programme ranking baseline, identify maintainable verified data, document evaluation and safety considerations, and explain the resulting architecture and implementation priorities.

This plan is intentionally broad first and deep second. All proposals, metrics and acceptance gates above are research targets; no performance, availability, compliance or novelty claims have been established by this preliminary scan.
