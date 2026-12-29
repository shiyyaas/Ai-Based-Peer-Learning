# AI-Based Peer Learning and Higher Education Recommendation Platform — Agent Instructions

## Project scope

Read [CORE.md](CORE.md) before working on the project. Preserve the approved scope: a web application that connects students for peer learning and recommends suitable higher-education colleges and courses. Do not assume that proposed features, algorithms, datasets, or technologies have already been selected or implemented.

## Research policy (required)

Before starting any research task, search the repository for related terms and read relevant studies, linked sources, documentation, code, and Git history. Check any research and evidence indexes that exist. If repository access is unavailable, disclose the limitation.

- If current work fully answers the question, summarize the findings and link the relevant files. Explain why further research was unnecessary.
- If evidence is missing, outdated, or disputed, or the owner requests deeper investigation, identify the gap and focus on it. Check existing open-source GitHub implementations, relevant research papers, datasets, and official documentation before proposing a new approach. Update the existing study when practical. Create a separate study for a distinct question and link it from relevant indexes.
- Distinguish prior findings, newly verified evidence, proposed features, and measured project results. Cite sources and describe experiment conditions.
- For peer-learning research, investigate student profile representation, teach/learn compatibility, matching algorithms, cold-start behavior, explainability, and evaluation methods.
- For higher-education recommendation research, investigate reliable college and course data, eligibility criteria, student preferences, ranking methods, coverage, and data freshness. Distinguish verified eligibility from predicted suitability. Do not present a recommendation as an admission guarantee.
- For machine learning and recommendation research, document dataset provenance, licensing, features, preprocessing, evaluation splits, baselines, relevant metrics, limitations, and potential bias. Do not present published benchmarks as the project's own results.
- After completing each research task, commit useful findings and supporting notes to the repository alongside the study. Only when they add genuine clarity or analytical value, also generate and commit supporting visuals and data such as graphs, diagrams, tables, or datasets. Store these assets in `docs/research/assets/<study>/` and embed or link them in the study with explanatory captions.
- Cite each source and record reuse terms. If redistribution is restricted or unclear, link to the original and summarize the relevant information. For original graphs, include shareable data or calculations and clearly label illustrative examples.
- Remove credentials, identifiable student information, confidential academic records, and other private data from files and embedded metadata before committing. Use synthetic or appropriately anonymized data for public examples and tests.

Apply this policy across peer discovery, student matching, collaborative learning, higher-education recommendations, datasets, AI/ML methods, frontend design, backend architecture, testing, and deployment.

## Documentation and GitHub delivery (required)

- Format all research reports, design specifications, plans, and decision documents for comfortable reading in GitHub's rendered Markdown. Use descriptive headings, short paragraphs, clear lists, compact comparison tables, and a linked contents or section index when a document is long.
- Give complex screens, workflows, experiments, and findings their own subsections instead of cramming essential details into very wide tables. Include sources, limitations, and clear distinctions between verified findings and proposals.
- Keep the central research index current and link related documents. Check Markdown structure, internal links, and source references before reporting completion.
- Commit and push every completed, relevant project artifact, including research notes, plans, design documentation, supporting evidence, and code, to GitHub. Do not leave requested deliverables only in chat or local files. Do not commit credentials, private student information, unlicensed assets, or unrelated files.

## Development, testing, and deployment

- Development, builds, and testing may run locally. GitHub Actions may be used for automated validation or deployment when useful; remote-only builds are not required.
- Preserve existing work and follow the project's documented architecture and conventions. Do not introduce major dependencies, paid services, or architectural changes without justification.
- Validate relevant changes with appropriate tests and report actual results, including failures or limitations. Distinguish functional website tests from recommendation quality and model evaluation.
- Keep credentials, API keys, private student data, and confidential datasets out of Git, logs, and public artifacts.
- Commit and push completed, relevant work to the repository. Deploy or publish a release only when the owner requests it.
