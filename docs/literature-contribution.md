# Literature review and system comparison: individual contribution and teacher reporting (AIP-1, Alina's sections)

Owner: Irsymova Alina. Complements section 3 of the pre-defense 1 document (17 sources on AI-text detection) with the topics of Alina's modules: individual contribution in team projects, collaborative writing traces, peer assessment, and usability evaluation. 15 sources: 11 journal articles, conference papers or book chapters and 4 preprints or technical reports.

## 1. Structured analysis

| # | Source | Focus and method | Key finding | Limitation | Use in the project |
|---|---|---|---|---|---|
| 1 | Mitra & Kirsh, 2024, ASEE | 45 student pairs; lines-of-code work ratio from git logs vs self-reported time | Most pairs split work unequally; git-log ratio correlated only weakly with self-reported time (r from −0.12 to 0.33) | lines added only; one course; self-reports | Motivation for H3 and for not relying on raw lines |
| 2 | Hundhausen et al., 2022, Computer Science Education | Replication, ~118 students in 25 teams, 3 institutions; GitHub commit, line, issue and story-point shares vs CATME ratings and grades | 10 of 16 objective–subjective pairs correlated weakly to moderately (r ≈ .19–.46); line-change and story-point shares predicted peer contribution ratings | authors were the instructors; non-code work invisible; Campbell's law | Choice of components (code, tasks) and of combining objective and human evidence |
| 3 | Gitinabard et al., 2020, EDM | Commit logs of student teams; 400 commit messages tagged by project part | Commit behaviour can describe work styles and contributions within a team | single course; tagging by hand | Idea of interpreting commit meaning, not only volume |
| 4 | Berrezueta-Guzman et al., 2025, IEEE EDUCON | Mixed method: GitLab commit logs plus surveys in student projects | Logs and surveys together describe teamwork dynamics and workload balance | course-specific; descriptive | Combining logs with human input; survey items |
| 5 | Ferrão, de Miranda & Soler, 2025, arXiv | LLM summarises each student's repository contributions (PyDriller), 65 students | Instructors found summaries useful, but the tool sometimes missed contributions | preprint; qualitative evaluation | Evidence lists per student; risk of misses → human review |
| 6 | Yu & Zagula, 2025, arXiv (TRACE) | Semi-automated framework: repository mining, communication analytics, AI-assisted analysis | Pilot reported high alignment with instructor assessment | preprint; no numbers in abstract | Closest competitor; shows the need for numeric validation (H3) |
| 7 | Ohland et al., 2012, Academy of Management Learning & Education | Behaviourally anchored self/peer evaluation instrument (CATME), three validation studies | Valid five-dimension peer rating of team-member contribution | relies on student honesty; no activity data | Human reference and complementary signal; dimension "contributing to the team's work" |
| 8 | Wang et al., 2015, iConference | DocuViz: visualises full Google Docs revision history; reports of 99 students | Revision history reveals patterns of how students write together | revision data only; small course sample | Basis of the Google Docs collector (revision-level attribution) |
| 9 | Sun et al., 2023, IEEE/ACM ASE (CValue) | Developer contribution from modification amount, understandability and intra/inter-function impact | Outperformed other approaches by 19.59% on 10 labelled projects; flagged 2,282 developers with inflated commits | heavy analysis (83 s per commit); open-source projects | Argument for filtering non-meaningful changes |
| 10 | Ren et al., 2018, UC Berkeley EECS-2018-174 (DevRank) | Value of code contributions from code impact and commit messages; 10 student group projects, developer survey | Commit count and lines measure amount, not value | early work; technical report | "Meaning of changes" instead of volume |
| 11 | Scholtes, Mavrodiev & Schweitzer, 2016, Empirical Software Engineering | Productivity in 58 OSS projects measured by edit distance of code changes | Commits are an unreliable measure of production | OSS, not education | Reason to use content of diffs, not commit counts |
| 12 | Forsgren et al., 2021, ACM Queue (SPACE) | Framework of developer productivity dimensions | Activity counts alone are misleading; use several dimensions | not about students | Several components and a limitation notice |
| 13 | Kendall, 1938, Biometrika | Rank correlation coefficient τ | Measure of agreement between two rankings | — | Main H3 statistic (τ_b with ties) |
| 14 | Brooke, 1996, in Usability Evaluation in Industry | System Usability Scale, 10 items | Quick, reliable post-test usability score | global score, not diagnostic | Usability measure in AIP-8 |
| 15 | Bangor, Kortum & Miller, 2009, Journal of Usability Studies | Interpretation of SUS scores from many studies | Adjective scale and benchmarks for SUS scores | general-purpose benchmarks | Interpreting SUS results |

## 2. Synthesis

**Raw activity counts are weak proxies.** Studies in education (1, 2) and in industry or open source (9–12) agree that commit counts and lines of code measure amount, depend on personal habits and miss non-coding work. Where GitHub measures do relate to human judgement, the relation is weak to moderate (2). The platform therefore filters what is counted (formatting, moves, generated files, merges, self-reviews), weights changes by kind, and adds reviews, tasks and document writing.

**Human judgement stays the reference.** Peer instruments such as CATME (7) and instructor ratings are the usual reference, and recent AI-assisted tools (5, 6) still rely on instructors to check the output. The platform does not grade: it shows shares with evidence and a limitation notice, and H3 tests the indicators against blind instructor rankings.

**Writing traces need a different collector.** Revision histories of shared documents show who wrote what over time (8), but the Docs API exposes revisions, not character authorship. The collector compares consecutive revisions and reports the known merge limitation.

**Validation is the gap.** None of the reviewed education tools reports a pre-registered rank agreement between automatic indicators and blind instructor assessment with a baseline comparison. TRACE (6) reports "high alignment" without numbers in its abstract. H3 is designed to fill this for the platform, using Kendall's τ_b (13) pooled within projects.

## 3. Existing system comparison

Legend: **Yes** documented; **Partial** limited; **No** not offered; **Not found** no evidence in the sources reviewed.

| Criterion | GitHub Insights (Contributors) | gitinspector / git-fame (CLI) | CATME | DocuViz / Docs version history | TRACE (research) | Proposed module |
|---|---|---|---|---|---|---|
| Code activity per student | Yes (commits, additions, deletions) | Yes (commits, surviving lines by author) | No | No | Yes | Yes |
| Filters formatting, moved and generated code | No | Partial (file filters) | n/a | n/a | Not found | Yes |
| Code reviews counted | No (separate pages) | No | No | No | Not found | Yes, self-reviews excluded |
| Tasks / issues counted | No | No | No | No | Not found | Yes, size labels |
| Shared documents | No | No | No | Yes (visual history) | Not found | Yes (revision diff) |
| Human assessment | No | No | Yes (peer ratings) | No | Partial (instructor in loop) | Blind instructor rating in H3; instructor review before release |
| Evidence and limitation shown to instructor | Partial (graphs) | Partial (tables) | Yes (rating report) | Yes (visual) | Not found | Yes (evidence list, notice, PDF) |
| Validation against human judgement published | No | No | Yes (instrument validity) | No | Partial (no numbers in abstract) | Planned (H3, τ_b with baselines) |
| Data control / consent per purpose | No (cloud) | Yes (local) | No (SaaS) | No (Google) | Not found | Yes (self-hosted in RK, consent per purpose) |

**Conclusion.** Existing tools either count raw activity (GitHub Insights, CLI tools), collect only human ratings (CATME), or visualise one source (DocuViz). The proposed module combines filtered code activity, reviews, tasks and document writing with evidence, keeps the instructor as the decision maker, and is validated against blind instructor rankings.

## 4. Diagrams for these sections

- `diagrams/erd.png` (database schema), `diagrams/collection_sequence.png` (collection with consent filter), `diagrams/consent_lifecycle.png` (consent states). Sources: `*.dot`.

## References

1. Mitra, J., & Kirsh, A. (2024). Measuring individual contribution in team-based software engineering projects. *ASEE Annual Conference*. https://peer.asee.org/46576
2. Hundhausen, C. D., Conrad, P. T., Carter, A. S., & Adesope, O. (2022). Assessing individual contributions to software engineering projects: A replication study. *Computer Science Education, 32*(3), 335–354. https://doi.org/10.1080/08993408.2022.2071543
3. Gitinabard, N., Okoilu, R., Xu, Y., Heckman, S., Barnes, T., & Lynch, C. (2020). Student teamwork on programming projects: What can GitHub logs show us? *Proceedings of EDM 2020*, 409–416. https://arxiv.org/abs/2008.11262
4. Berrezueta-Guzman, S., Parmacli, I., Habib, M. K., Krusche, S., & Wagner, S. (2025). Assessing teamwork dynamics in software development projects. *IEEE EDUCON 2025*. https://arxiv.org/abs/2501.11965
5. Ferrão, R. C., de Miranda, F. R., & Soler, D. P. (2025). LLM contribution summarization in software projects. *arXiv:2505.17710*. https://arxiv.org/abs/2505.17710
6. Yu, S., & Zagula, A. (2025). TRACE: AI-assisted assessment of collaborative projects in computer science education. *arXiv:2510.03998*. https://arxiv.org/abs/2510.03998
7. Ohland, M. W., Loughry, M. L., Woehr, D. J., et al. (2012). The comprehensive assessment of team member effectiveness: Development of a behaviorally anchored rating scale for self- and peer evaluation. *Academy of Management Learning & Education, 11*(4), 609–630. https://doi.org/10.5465/amle.2010.0177
8. Wang, D., Olson, J. S., Zhang, J., Nguyen, T., & Olson, G. M. (2015). How students collaboratively write using Google Docs. *iConference 2015 Proceedings*. https://hdl.handle.net/2142/73736
9. Sun, Y., Xu, Z., Liu, C., Zhang, Y., & Liu, Y. (2023). Who is the real hero? Measuring developer contribution via multi-dimensional data integration. *IEEE/ACM ASE 2023*. https://doi.org/10.1109/ASE56229.2023.00102
10. Ren, J., Yin, H., Hu, Q., Fox, A., & Koszek, W. (2018). Towards quantifying the development value of code contributions. *UC Berkeley, EECS-2018-174*. https://www2.eecs.berkeley.edu/Pubs/TechRpts/2018/EECS-2018-174.pdf
11. Scholtes, I., Mavrodiev, P., & Schweitzer, F. (2016). From Aristotle to Ringelmann: A large-scale analysis of team productivity and coordination in open source software projects. *Empirical Software Engineering, 21*(2), 642–683.
12. Forsgren, N., Storey, M.-A., Maddila, C., Zimmermann, T., Houck, B., & Butler, J. (2021). The SPACE of developer productivity. *ACM Queue, 19*(1), 20–48.
13. Kendall, M. G. (1938). A new measure of rank correlation. *Biometrika, 30*(1/2), 81–93.
14. Brooke, J. (1996). SUS: A "quick and dirty" usability scale. In *Usability Evaluation in Industry* (pp. 189–194). Taylor & Francis.
15. Bangor, A., Kortum, P., & Miller, J. (2009). Determining what individual SUS scores mean: Adding an adjective rating scale. *Journal of Usability Studies, 4*(3), 114–123.
