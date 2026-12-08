# Contribution indicators and hypothesis H3 (AIP-6)

Owner: Irsymova Alina. Code: `backend/app/services/contribution.py`, analysis: `evaluation/h3_kendall.py`.

> **Scope note.** Section 1.7 of the pre-defense 1 document lists "contribution assessment from Git or document history" as out of scope, while the task plan for pre-defense 2 (AIP-5, AIP-6, H3) includes it. The module is self-contained and can be kept or dropped after the supervisor confirms the scope.

## 1. Hypothesis

**H3.** A ranking of team members by the platform's contribution indicators agrees with a blind ranking by at least two instructors (pooled within-project Kendall's τ_b ≥ 0.5, with the 95% bootstrap interval above 0), and agrees better than the naive baseline of commit counts (paired difference above 0).

The thresholds are a proposal and must be fixed with the supervisor **before** the data are collected.

## 2. Indicators

Indicators are computed per student inside one project and converted to **shares** of the team total, so teams of different sizes and activity levels are comparable.

| Component | What is counted ("meaning of changes, reviews, tasks") | What is excluded or reduced |
|---|---|---|
| **code** | meaningful changed lines in a commit, weighted by file category: code 1.0, tests 0.8, docs 0.6, config 0.3; real deletions count half | blank and bracket-only lines; lines moved or re-formatted (same content after removing whitespace); lock files, generated, minified and binary files; merge and revert commits; `style:`/`format:` commits ×0.3, `chore:` ×0.5; very large commits softly capped (above 300 points only the square root counts) |
| **review** | reviews of *other members'* pull requests: 1 point, +1 when substantive (changes requested or ≥ 30 characters); review comments ≥ 20 characters: 0.5 | self-reviews; "lgtm", "+1", "ok" |
| **tasks** | closed issues (state reason "completed") assigned to the student, split among assignees, weighted by size labels (`size:S/M/L/XL`, `points:N`) | issues closed as "not planned" |
| **docs** | words inserted into the project's Google Docs, credited to the author of the revision (word-level diff of consecutive revisions) | re-flowed text |

**Combined share** = weighted mean of component shares: code 0.35, docs 0.25, review 0.20, tasks 0.20. Components without any data in a project are dropped and the weights renormalised. The weights are a starting point; section 4 describes how to check them.

Each student's entry also shows counts (commits, reviews, closed tasks, revisions, moved or formatting lines, ignored generated lines) and up to five pieces of evidence, for example the largest commits and closed tasks, so that an instructor can verify the number.

## 3. Why not commit counts or lines of code

Raw counts are what Git tools show by default, and the literature warns against them: commit counts depend on personal committing style; lines of code reward generated files, formatting and copy-paste; non-coding work is invisible. In Mitra & Kirsh (2024) the lines-of-code work ratio of 45 student pairs correlated only weakly with self-reported time (r between −0.12 and 0.33). Hundhausen et al. (2022) found weak to moderate correlations (r ≈ 0.19 to 0.46) between GitHub measures and CATME peer ratings, with line-change and story-point shares, not commit share, predicting peer contribution ratings. Both are reasons to (a) filter what is counted, (b) combine several kinds of evidence and (c) validate against human judgement, which is what H3 does.

## 4. Evaluation protocol (blind assessment)

**Sample.** 10 to 20 completed group projects from AITU courses with a GitHub repository and, where used, a Google Doc. Teams of 3+ members are preferred: in a 2-person team a ranking has only one pair (τ = ±1). All members must have given consent for the purpose "contribution".

**Raters.** At least 2 instructors who did not grade the project (or graded it before the study). Raters do **not** see the platform's output.

**Material for raters.** Read access to the repository and documents with members renamed "Member A/B/C" where possible, the project description, and optionally the final demo. Raters may look at anything they normally would; they record what they used.

**Task.** For each project, split 100% of the contribution among the members, and give a confidence from 1 to 5. Form: `templates/h3_blind_rating_form.csv`. Expected time: 15–25 minutes per project.

**Procedure.**

1. Fix weights, thresholds and the list of projects in YouTrack before collection (pre-registration).
2. Collect activity with the collectors, compute indicators and both baselines (commit count, raw lines). Do not show them to raters.
3. Collect ratings independently (raters do not discuss).
4. Run `python evaluation/h3_kendall.py system.csv ratings.csv --out results.json`.
5. Report: inter-rater agreement (pooled τ_b between raters, Kendall's W for teams of 3+); system vs consensus of raters (pooled τ_b, 95% bootstrap CI over projects); the same for the baselines; the paired difference system − baseline with CI; per-project τ for teams of 3+.

**Interpretation.** The agreement between raters is the ceiling: the system cannot be expected to agree with raters better than raters agree with each other. If the raters disagree strongly, report that as a finding about how hard the task is.

**Power.** With 12 projects of 2–4 members (about 40 within-project pairs), the synthetic check in `evaluation/examples/` gives a 95% CI of roughly ±0.2 around τ_b, and the CI of the difference from a baseline can include 0 even when the system is better. Aim for 20 projects or teams of 3–4 if possible.

**Sensitivity analysis.** Recompute τ_b with each component alone and with equal weights. If a single component explains the agreement, say so.

## 5. Limitations

- Visible activity is not the whole contribution: design, meetings, research, pair programming and helping others leave few traces. The report states this on every page.
- Commit authorship can be wrong (shared machines, co-authored commits, squash merges by one person).
- Google Drive merges old revisions, so text can be credited to the last editor of a merged revision.
- Students can game counted activity once they know the rules (Campbell's law); indicators are for discussion, not grading formulas.
- Instructor judgement is itself an imperfect reference.

## References

See `docs/literature-contribution.md`.
