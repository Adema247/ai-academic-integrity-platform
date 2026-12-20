# Literature review and existing system comparison

Team: Irsymova Alina (SE-2408), Darkhan Ademi (SE-2407). Supervisor: Tutkyshbayeva Shyryn Sarybayevna.
Source: PA1 report "Problem Definition and Related Work", December 2026 (repository tag `pa1`).

Alina's extended review of contribution-assessment literature (15 sources): [literature-contribution.md](literature-contribution.md).

## 1. Literature review

### 1.1 Search and selection

Sources were searched in Google Scholar, arXiv, IEEE Xplore, the ACL/NeurIPS/ICLR proceedings and the ASEE PEER library with the terms "AI-generated text detection", "paraphrase attack", "humanizer", "detector bias non-native", "individual contribution software engineering team project" and "GitHub logs student teams". A source was included if it (1) proposes or evaluates a detection method, (2) shows how detectors fail, (3) studies detectors or contribution assessment in education, or (4) is a foundational method that the project uses. Because the topic moves quickly, the core sources are from 2021–2026; five foundational works are older (2012–2020). Recent arXiv preprints are not peer-reviewed and their numbers are treated as indicative. Every reference was checked to resolve at its DOI or URL in December 2026.

Result: 23 scholarly sources are used (22 in Table 1.1 plus the SUS method), of which 17 are peer-reviewed journal articles, conference papers or book chapters and 6 are arXiv preprints. One further preprint (CheckIfExist) and vendor documentation are used only for the system comparison in Section 2.

### 1.2 Structured analysis

Table 1.1. Structured analysis of publications

| Ref. | Focus and method | Key finding | Limitation | Use in the project |
|---|---|---|---|---|
| [12] | Survey of threat models and detection methods | Organises misuse threats and detector families | No experiments; predates humanizers | Threat model, taxonomy |
| [13] | Zero-shot detection via probability curvature (DetectGPT) | Strong zero-shot detection on GPT-era models | Needs model log-probabilities; many forward passes | Historical baseline; broken by paraphrasing [1] |
| [14] | Zero-shot detection contrasting two LLMs (Binoculars) | High detection at very low FPR without training | Two LLMs needed; not tested on student text | Zero-shot baseline (H1) |
| [15] | Fast-DetectGPT: conditional probability curvature | Faster and more accurate than DetectGPT | Collapses under adversarial paraphrasing [3] | Second zero-shot baseline |
| [1] | DIPPER paraphrase attack; retrieval defence | Paraphrasing drops DetectGPT from 70.3% to 4.6% TPR at 1% FPR | Retrieval defence needs provider-side storage | Motivates the humanized class |
| [2] | SICO: prompts that guide an LLM to evade detectors | Lowers detector AUC by about 0.5 on average | Preprint; specific tasks | Prompt-based humanizer for corpus |
| [3] | Detector-guided adversarial paraphrasing | TPR at 1% FPR reduced by 64.49% (RADAR) and 98.96% (Fast-DetectGPT) | Attack paper; English | Transferable attacks; adversarial training data |
| [9] | RL paraphraser against an ensemble of detectors | Mean AUROC 0.79 → 0.43; near-zero detection for 3 of 4 detectors | Preprint; MAGE data, not essays | Open humanizer simulator for tests |
| [16] | Benchmark of 11 detectors against paraphrase | Paraphrased AI text forms a separate case; paraphrased human text is mostly missed | Preprint; sentence-level | Justifies three classes instead of two |
| [10] | Benchmark across architectures, domains, humanization levels | Fine-tuned encoders drop under domain shift; stylometric XGBoost is competitive and interpretable | Preprint; general-domain data | Hybrid encoder + stylometry; evaluation scheme |
| [6] | GPT detectors on TOEFL essays by non-native writers | Majority of non-native essays falsely flagged as AI | Older detectors; English only | FPR per writer group (H2b) |
| [4] | Test of 14 detection tools on prepared texts | Tools are neither accurate nor reliable; obfuscation lowers accuracy | Small, hand-made test set | Evidence that existing tools are insufficient |
| [5] | Turnitin and Originality.ai on 192 texts incl. EFL students | Accuracy 0.61 and 0.69; weak on hybrid and scientific text | Small sample | Independent data on existing systems |
| [17] | Detectors for ChatGPT essays in a large writing assessment | Near-perfect accuracy in that setting; non-native group examined separately | English; one assessment context | Report errors per group, not only overall |
| [18] | SHAP: additive feature attributions | Consistent local explanations for model outputs | Explains the model, not the truth | Explanations for the stylometric branch (R1) |
| [7] | GitHub measures vs CATME peer ratings, 25 teams, 3 institutions | Weak–moderate correlations (r ≈ 0.19–0.46); line and story-point shares predict peer ratings | Instructors were the authors; non-code work invisible | Components of contribution indicators |
| [8] | Lines-of-code work ratio from git logs, 45 student pairs | Weak correlation with self-reported time (r from −0.12 to 0.33) | Lines added only; one course | Argument against raw line counts |
| [19] | Commit logs of student teams, tagged commit messages | Commit behaviour reveals work styles and roles | One course; manual tagging | Interpret meaning of commits, not volume |
| [20] | Semi-automated assessment of collaborative CS projects | Reports high alignment with instructor assessment | Preprint; no numbers in abstract | Closest competitor; motivates numeric validation (H3) |
| [21] | SPACE framework of developer productivity | Activity counts alone are misleading; use several dimensions | Industry, not education | Several components plus limitation notice |
| [22] | CATME behaviourally anchored peer evaluation | Validated peer rating of team-member contribution | Relies on student honesty | Human reference for contribution |
| [23] | DocuViz: Google Docs revision histories of student groups | Revision history reveals collaborative writing patterns | Revision-level data only | Basis of the Google Docs collector |

Foundational works also used: Kendall's rank correlation for H3 and the System Usability Scale [24] for the usability study.

### 1.3 Critical synthesis

Theme 1. Detection is fragile outside the training distribution. In-distribution results are excellent, and zero-shot detectors such as DetectGPT, Binoculars and Fast-DetectGPT need no training [13], [14], [15]. However, paraphrasing reduced DetectGPT to 4.6% TPR at 1% FPR [1], prompt-guided evasion lowered AUC by about 0.5 [2], and detector-guided or RL-trained paraphrasers almost eliminated detection for several detectors, including Binoculars and Fast-DetectGPT [3], [9]. Benchmarks show that fine-tuned encoders also lose accuracy under domain shift [10]. Consequence for the project: zero-shot detectors are kept only as baselines; evaluation uses a held-out generator and a held-out humanizer and reports TPR at a fixed low FPR instead of accuracy alone.

Theme 2. Binary labels are not enough. Paraphrase creates a case that detectors treat inconsistently [16]. Since students submit text produced by unknown tools after unknown editing, the project trains an explicit third class (AI after humanizer), generated with open attack tools [2], [9] as humanizer simulators, and combines a multilingual encoder with an interpretable stylometric branch, which benchmarks find competitive [10] and which can be explained with SHAP [18].

Theme 3. Fairness and trust are first-order requirements in education. Independent tests found commercial tools inaccurate [4], [5], and detectors flagged non-native writers far more often [6]; even a near-perfect detector must be checked per writer group [17]. The project therefore fixes the threshold on human texts at 1% FPR, reports FPR for native and non-native writers, shows probabilities with evidence instead of verdicts, and lets reports reach students only after instructor review. This also answers the users' concerns in [evidence/survey.md](evidence/survey.md).

Theme 4. Raw activity counts are weak evidence of contribution. In student teams, GitHub measures correlate only weakly to moderately with peer ratings [7] and line ratios barely with reported effort [8]; industry work warns that activity counts alone mislead [21]. Commit histories and document revisions do carry information about roles [19], [23], and recent tools combine them with AI analysis [20], but we found no published pre-registered comparison of automatic indicators with blind instructor rankings against a commit-count baseline. The project filters non-meaningful changes, combines code, reviews, tasks and document writing, uses a human instrument as reference [22], and tests the result in H3.

Theme 5. References in student reports. None of the peer-reviewed sources we found evaluates automatic reference checking in student reports; the evidence comes from vendor tools and a recent open tool [11], [25]. The checker is therefore designed conservatively from requirements: a reference that is not found is reported as "not verified", never as "fabricated", and is evaluated on a seeded test set (SC5 in [charter.md](charter.md)).

### 1.4 Research gap

In the reviewed set we found no work that (a) evaluates a three-class detector with an explicit humanizer class on student academic writing with FPR reported separately for non-native writers, (b) delivers the result together with reference verification in one instructor-reviewed report per student, and (c) validates contribution indicators for student teams against blind instructor rankings with a commit-count baseline. The statement is limited to the reviewed sources.

## 2. Existing system comparison

Four systems were compared for the text and report checks on eight criteria, and five tools for contribution assessment on seven criteria. Two tables are used because no existing product covers both functions, so a single table would compare unrelated products. Legend: Yes — documented by the vendor or study; Partial — limited; No — not offered; Not found — no evidence in the sources reviewed (absence is not asserted).

Table 2.1. AI-text detection and report checking systems

| Criterion | Turnitin | GPTZero | Copyleaks | CheckIfExist (open) | Proposed |
|---|---|---|---|---|---|
| C1. AI-text detection with fragment highlighting | Yes [26] | Yes, sentence-level [27] | Yes [28] | n/a | Yes |
| C2. Humanizer-processed text | Yes, English model only [29] | Vendor claim [30] | Claimed for paraphrased AI text [28] | n/a | Yes, dedicated class |
| C3. Explanation why text is flagged | Partial: percentage and highlights | Partial: sentence confidence | Yes, optional AI Logic [31] | n/a | Yes: SHAP features and fragments |
| C4. Independent evidence on academic / non-native writing | Accuracy 0.61 [5] | Not found | Not found | n/a | Own evaluation (H1, H2) |
| C5. Reference verification | No automated check [32] | Yes, Hallucination Check [11] | Not found | Yes [25] | Yes, with status and evidence |
| C6. Contribution in team projects | No | No | No | No | Yes |
| C7. Human review before results reach students | Instructor-side tool; no release workflow found | Not found | Not found | n/a | Yes, release and contest |
| C8. Data control (self-hosted) | No (SaaS) | No (SaaS) | No (SaaS / API) | Open code | Yes (Docker, server in Kazakhstan) |

Table 2.2. Contribution assessment tools

| Criterion | GitHub Insights | git-fame / gitinspector | CATME | DocuViz | TRACE (research) | Proposed |
|---|---|---|---|---|---|---|
| Code activity per student | Yes (commits, lines) | Yes | No | No | Yes | Yes |
| Filters formatting, moved and generated code | No | Partial (file filters) | n/a | n/a | Not found | Yes |
| Code reviews and tasks counted | No | No | No | No | Not found | Yes |
| Shared documents | No | No | No | Yes [23] | Not found | Yes |
| Human assessment | No | No | Yes [22] | No | Partial [20] | Instructor review; blind rating in H3 |
| Evidence and limitation shown | Partial (graphs) | Partial (tables) | Yes | Yes (visual) | Not found | Yes |
| Published validation vs human judgement | No | No | Yes (instrument) | No | Partial, no numbers | Planned (H3) |

### 2.1 Conclusion: why the proposed solution is needed

- Humanizer robustness of commercial tools is claimed by vendors but not independently shown on student text, while attack papers show large drops for other detectors [1], [3], [9].
- Independent tests report much lower accuracy than vendor claims [4], [5], and bias against non-native writers is documented [6].
- AI-text detection, reference checking and contribution assessment are separate products; no compared tool produces one instructor-reviewed report per student.
- All compared commercial products are closed SaaS (no control over storage in Kazakhstan, Law No. 94-V); contribution tools either count raw activity or collect only human ratings, without validation against blind instructor judgement.

Limitation: the comparison relies on public documentation accessed in October 2026; features may exist that are not documented.

## References

[1] K. Krishna, Y. Song, M. Karpinska, J. Wieting, and M. Iyyer, "Paraphrasing evades detectors of AI-generated text, but retrieval is an effective defense," in Advances in Neural Information Processing Systems, vol. 36, 2023, pp. 27469–27500. [Online]. Available: https://proceedings.neurips.cc/paper_files/paper/2023/hash/575c450013d0e99e4b0ecf82bd1afaa4-Abstract-Conference.html

[2] N. Lu, S. Liu, R. He, Q. Wang, Y.-S. Ong, and K. Tang, "Large language models can be guided to evade AI-generated text detection," arXiv:2305.10847, 2023. [Online]. Available: https://arxiv.org/abs/2305.10847

[3] Y. Cheng, V. S. Sadasivan, M. Saberi, S. Saha, and S. Feizi, "Adversarial paraphrasing: A universal attack for humanizing AI-generated text," in Advances in Neural Information Processing Systems, vol. 38, 2025, pp. 47591–47622. [Online]. Available: https://proceedings.neurips.cc/paper_files/paper/2025/hash/443f314cd420ce621b6e748fd1194ed8-Abstract-Conference.html

[4] D. Weber-Wulff et al., "Testing of detection tools for AI-generated text," Int. J. Educational Integrity, vol. 19, Art. no. 26, 2023, doi: 10.1007/s40979-023-00146-z.

[5] M. Hadra, K. Cambridge, and M. Mesbah, "Evaluating the accuracy and reliability of AI content detectors in academic contexts," Int. J. Educational Integrity, vol. 22, Art. no. 4, 2026, doi: 10.1007/s40979-026-00213-1.

[6] W. Liang, M. Yuksekgonul, Y. Mao, E. Wu, and J. Zou, "GPT detectors are biased against non-native English writers," Patterns, vol. 4, no. 7, Art. no. 100779, 2023, doi: 10.1016/j.patter.2023.100779.

[7] C. D. Hundhausen, P. T. Conrad, A. S. Carter, and O. Adesope, "Assessing individual contributions to software engineering projects: A replication study," Computer Science Education, vol. 32, no. 3, pp. 335–354, 2022, doi: 10.1080/08993408.2022.2071543.

[8] J. Mitra and A. Kirsh, "Analyzing individual contribution in team-based software engineering projects," in Proc. ASEE Annual Conf. & Exposition, Portland, OR, USA, 2024. [Online]. Available: https://peer.asee.org/46576

[9] S. Ranganath and A. Ramesh, "StealthRL: Reinforcement learning paraphrase attacks for multi-detector evasion of AI-text detectors," arXiv:2602.08934, 2026, doi: 10.48550/arXiv.2602.08934.

[10] M. S. Baidya, S. S. Baidya, and C. Chawla, "Detecting the machine: A comprehensive benchmark of AI-generated text detectors across architectures, domains, and adversarial conditions," arXiv:2603.17522, 2026. [Online]. Available: https://arxiv.org/abs/2603.17522

[11] GPTZero, "What counts as a hallucinated citation?" Accessed: Oct. 24, 2026. [Online]. Available: https://gptzero.me/news/what-counts-as-a-hallucinated-citation/

[12] E. N. Crothers, N. Japkowicz, and H. L. Viktor, "Machine-generated text: A comprehensive survey of threat models and detection methods," IEEE Access, vol. 11, pp. 70977–71002, 2023. [Online]. Available: https://ieeexplore.ieee.org/document/10177704

[13] E. Mitchell, Y. Lee, A. Khazatsky, C. D. Manning, and C. Finn, "DetectGPT: Zero-shot machine-generated text detection using probability curvature," in Proc. 40th Int. Conf. Machine Learning (ICML), PMLR, vol. 202, 2023. [Online]. Available: https://proceedings.mlr.press/v202/mitchell23a.html

[14] A. Hans et al., "Spotting LLMs with Binoculars: Zero-shot detection of machine-generated text," arXiv:2401.12070, 2024. [Online]. Available: https://arxiv.org/abs/2401.12070

[15] G. Bao, Y. Zhao, Z. Teng, L. Yang, and Y. Zhang, "Fast-DetectGPT: Efficient zero-shot detection of machine-generated text via conditional probability curvature," in Proc. Int. Conf. Learning Representations (ICLR), 2024. [Online]. Available: https://proceedings.iclr.cc/paper_files/paper/2024/hash/6b8c6f846c3575e1d1ad496abea28826-Abstract-Conference.html

[16] Y. Zha, R. Min, and S. Sushmita, "PADBen: A comprehensive benchmark for evaluating AI text detectors against paraphrase attacks," arXiv:2511.00416, 2025. [Online]. Available: https://arxiv.org/abs/2511.00416

[17] Y. Jiang, J. Hao, M. Fauss, and C. Li, "Detecting ChatGPT-generated essays in a large-scale writing assessment: Is there a bias against non-native English speakers?," Computers & Education, vol. 217, Art. no. 105070, 2024. [Online]. Available: https://www.sciencedirect.com/science/article/pii/S0360131524000848

[18] S. M. Lundberg and S.-I. Lee, "A unified approach to interpreting model predictions," in Advances in Neural Information Processing Systems, vol. 30, 2017, pp. 4765–4774. [Online]. Available: https://proceedings.neurips.cc/paper/2017/hash/8a20a8621978632d76c43dfd28b67767-Abstract.html

[19] N. Gitinabard, R. Okoilu, Y. Xu, S. Heckman, T. Barnes, and C. Lynch, "Student teamwork on programming projects: What can GitHub logs show us?," in Proc. 13th Int. Conf. Educational Data Mining (EDM), 2020, pp. 409–416. [Online]. Available: https://arxiv.org/abs/2008.11262

[20] S. Yu and A. Zagula, "TRACE: AI-assisted assessment of collaborative projects in computer science education," arXiv:2510.03998, 2025. [Online]. Available: https://arxiv.org/abs/2510.03998

[21] N. Forsgren, M.-A. Storey, C. Maddila, T. Zimmermann, B. Houck, and J. Butler, "The SPACE of developer productivity," ACM Queue, vol. 19, no. 1, pp. 20–48, 2021.

[22] M. W. Ohland et al., "The comprehensive assessment of team member effectiveness: Development of a behaviorally anchored rating scale for self- and peer evaluation," Academy of Management Learning & Education, vol. 11, no. 4, pp. 609–630, 2012, doi: 10.5465/amle.2010.0177.

[23] D. Wang, J. S. Olson, J. Zhang, T. Nguyen, and G. M. Olson, "How students collaboratively write using Google Docs," in iConference 2015 Proc., 2015. [Online]. Available: https://hdl.handle.net/2142/73736

[24] J. Brooke, "SUS: A 'quick and dirty' usability scale," in Usability Evaluation in Industry, P. W. Jordan et al., Eds. London, U.K.: Taylor & Francis, 1996, pp. 189–194.

[25] "CheckIfExist: Detecting citation hallucinations in the era of AI-generated content," arXiv:2602.15871, 2026. [Online]. Available: https://arxiv.org/html/2602.15871v1

[26] Turnitin, "AI writing detection in the classic report view," Turnitin Guides. Accessed: Oct. 22, 2026. [Online]. Available: https://guides.turnitin.com/hc/en-us/articles/28457596598925-AI-writing-detection-in-the-classic-report-view

[27] GPTZero, "AI detection technology." Accessed: Oct. 22, 2026. [Online]. Available: https://gptzero.me/technology

[28] Copyleaks, "AI Detector." Accessed: Oct. 22, 2026. [Online]. Available: https://copyleaks.com/ai-detector

[29] Turnitin, "AI writing detection" (AI paraphrase and bypasser detection, English model), Turnitin Guides. Accessed: Oct. 22, 2026. [Online]. Available: https://guides.turnitin.com/hc/jp/articles/22774058814093

[30] GPTZero, "Detecting AI paraphrasers, bypassers and humanizers." Accessed: Oct. 22, 2026. [Online]. Available: https://gptzero.me/news/ai-paraphrasing-detection/

[31] Copyleaks, "AI Logic," Copyleaks API Documentation. Accessed: Oct. 22, 2026. [Online]. Available: https://docs.copyleaks.com/concepts/features/ai-logic

[32] Turnitin Community, "Automated reference checks" (thread with Turnitin reply). Accessed: Oct. 24, 2026. [Online]. Available: https://turnitin.forumbee.com/t/x2yp2ca?r=83yp29z
