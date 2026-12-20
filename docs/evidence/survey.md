# Evidence of relevance: user questionnaire and client feedback

Team: Irsymova Alina (SE-2408), Darkhan Ademi (SE-2407). Supervisor: Tutkyshbayeva Shyryn Sarybayevna.
Source: PA1 report "Problem Definition and Related Work", December 2026 (repository tag `pa1`).

> Numbers in square brackets refer to the reference list in [literature-review.md](../literature-review.md#references).


Three kinds of evidence are combined: a questionnaire of potential users collected for this project (primary), feedback from the supervisor and reviewers of the first project proposal (primary, from the client side), and published studies and vendor documentation (secondary). Every statement below is marked as verified or as an assumption.

## 1. User questionnaire: method and sample

A short online questionnaire (Google Forms, Russian) asked about AI use in academic texts, humanizers, trust in detectors, concerns about an automated check and what a report should contain. Eight people answered: 7 students and 1 instructor. The sample is small, self-selected and not representative, so the answers are used to shape requirements, not to estimate population shares.

Table 1. Questionnaire results

| Question | Result (n = 8) |
|---|---|
| How often AI is used for academic texts | Almost always 3; often 4; sometimes 1; almost never 0 |
| Do you know humanizers? | Saw or used one 5; heard of them 3; no 0 |
| Trust in AI detectors (1–5) | 1: 1; 2: 1; 3: 3; 4: 2; 5: 1 — mean 3.1 |
| Main concerns (multiple answers) | System becomes the only basis for a decision 6; wrongful accusation 5; unclear why a text is flagged 5; storage of works and data 2 |
| What matters in a report (multiple answers) | Explanation why a fragment is flagged 8; flagged fragments shown 4; probability, not a verdict 4; ability to contest 4 |
| Open answer (what would build trust) | "Justification, so that academic language is not mistaken for AI text" |

## 2. Feedback from the supervisor and reviewers (client side)

Review of the first proposal asked the team to (a) process reports as uploaded files rather than pasted text, (b) send each student an individual report, (c) check references and sources in addition to AI detection, and (d) take Russian and Kazakh into account. The pre-defence plan additionally asked for contribution assessment in team projects (tasks AIP-5, AIP-6). These requests are treated as agreements with the client and are traced to requirements R1–R8 in [charter.md](../charter.md#2-requirements-derived-from-the-evidence).

## 3. Verified findings vs assumptions

Table 2. Verified findings and assumptions

| ID | Statement | Status |
|---|---|---|
| E1 | Detectors degrade under paraphrasing, humanizers and unseen generators or domains | Verified in literature [1], [2], [3], [9], [10] |
| E2 | Commercial detectors are unreliable on academic and non-native writing | Verified [4], [5], [6] |
| E3 | Fabricated references are a detectable problem; one commercial tool already checks references | Verified (vendor documentation) [11] |
| E4 | Commit counts and lines of code correlate only weakly to moderately with human judgements of contribution | Verified [7], [8] |
| A1 | Instructors check references by hand and would use an automated first pass | Assumption — to confirm in instructor interviews (Section 4) |
| A2 | Instructors would accept contribution indicators as discussion material | Assumption — tested by H3 and interviews |
| A3 | Consent of students for corpus and contribution data can be obtained | Assumption — to agree with the supervisor and university |
| A4 | Crossref and OpenAlex cover most sources cited in AITU reports | Assumption — local Russian/Kazakh sources may be missing; miss rate measured in the pilot |

## 4. Limits of the evidence and next step

The questionnaire has only one instructor among eight respondents, while instructors are the primary users. To meet the PA1 minimum of 3–5 discussions with user representatives, the team will hold short structured interviews (15–20 minutes) with 3–5 AITU instructors in Week 2–3, (questions: current checking practice for AI text and references, time per report, how contribution is judged in teams, what would make a report trustworthy), and record verified findings in `docs/evidence/interviews.md`. Until then A1 and A2 remain assumptions.
