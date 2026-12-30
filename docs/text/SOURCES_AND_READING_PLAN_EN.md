# Sources and Reading Plan

## English Thesis Working Draft: Candidate and Cited Sources

Prepared on 30 December 2026. This is a targeted, annotated source list, not a systematic review. The references are selected for the theoretical and methodological chapters. Inclusion does not mean that every numerical experiment or all implementation details in the paper have been independently audited.

The first 13 records retain the numbering and qualifications of the earlier Introduction and Chapter 1. The next 12 extend the literature framework. A source may be suitable background or a possible methodological extension without being an implemented component of the thesis.

## Priority Reading Sequence

Begin with retrieval and ranking foundations [1-5,14,20,21]. Then compare the intervention points and action spaces of adaptive approaches [6,7,11-13,15,16,24]. Finally, use [17-19,22,23,25] to frame confidence, fallback, model selection, resampling, multiplicity, and possible risk-control work. Context/answer evaluation sources [8-10] support a separate future study when claims extend beyond retrieval.

No numerical gain or speedup from an external paper is adopted as a thesis result. In particular, layer-level early-exit methods and candidate-depth control are different interventions. Existing project sources [11-13] retain their recorded reproduction limitations.

## [1] RAG foundations

Full record: Lewis, P., et al. Retrieval-Augmented Generation for Knowledge-Intensive NLP Tasks. NeurIPS, 2020. https://proceedings.neurips.cc/paper/2020/hash/6b493230205f780e1bc26945df7481e5-Abstract.html

Proposed use: RAG architecture and the distinction between retrieval and generation.

Evidence status: Inherited from thesis/references.bib and research/bibliography_verification.md; not freshly fully audited in this writing task.

Scope: background or proposed-method motivation; no external performance figure is adopted.

Primary or canonical record: [Source record](https://proceedings.neurips.cc/paper/2020/hash/6b493230205f780e1bc26945df7481e5-Abstract.html)

## [2] BM25

Full record: Robertson, S., and Zaragoza, H. The Probabilistic Relevance Framework: BM25 and Beyond. Foundations and Trends in Information Retrieval, 3(4), 333-389, 2009. https://doi.org/10.1561/1500000019

Proposed use: Lexical retrieval and the BM25 baseline.

Evidence status: Inherited from thesis/references.bib and research/bibliography_verification.md; not freshly fully audited in this writing task.

Scope: background or proposed-method motivation; no external performance figure is adopted.

Primary or canonical record: [Source record](https://doi.org/10.1561/1500000019)

## [3] Dense retrieval

Full record: Karpukhin, V., et al. Dense Passage Retrieval for Open-Domain Question Answering. EMNLP, 6769-6781, 2020. https://aclanthology.org/2020.emnlp-main.550/

Proposed use: Dense passage representations and query-encoding costs.

Evidence status: Inherited from thesis/references.bib and research/bibliography_verification.md; not freshly fully audited in this writing task.

Scope: background or proposed-method motivation; no external performance figure is adopted.

Primary or canonical record: [Source record](https://aclanthology.org/2020.emnlp-main.550/)

## [4] Rank fusion

Full record: Cormack, G. V., Clarke, C. L. A., and Buettcher, S. Reciprocal Rank Fusion Outperforms Condorcet and Individual Rank Learning Methods. SIGIR, 758-759, 2009. https://doi.org/10.1145/1571941.1572114

Proposed use: Rank fusion and the RRF candidate contract.

Evidence status: Inherited from thesis/references.bib and research/bibliography_verification.md; not freshly fully audited in this writing task.

Scope: background or proposed-method motivation; no external performance figure is adopted.

Primary or canonical record: [Source record](https://doi.org/10.1145/1571941.1572114)

## [5] RAG survey

Full record: Gao, Y., et al. Retrieval-Augmented Generation for Large Language Models: A Survey. arXiv:2312.10997v5, 2024 revision. https://arxiv.org/abs/2312.10997v5

Proposed use: RAG taxonomy and the broader system design space.

Evidence status: Inherited from thesis/references.bib and research/bibliography_verification.md; not freshly fully audited in this writing task.

Scope: background or proposed-method motivation; no external performance figure is adopted.

Primary or canonical record: [Source record](https://arxiv.org/abs/2312.10997v5)

## [6] Complexity-based adaptation

Full record: Jeong, S., et al. Adaptive-RAG: Learning to Adapt Retrieval-Augmented Large Language Models through Question Complexity. NAACL-HLT, 7036-7050, 2024. https://aclanthology.org/2024.naacl-long.389/

Proposed use: Complexity-based adaptation; compare action spaces explicitly.

Evidence status: Inherited from thesis/references.bib and research/bibliography_verification.md; not freshly fully audited in this writing task.

Scope: background or proposed-method motivation; no external performance figure is adopted.

Primary or canonical record: [Source record](https://aclanthology.org/2024.naacl-long.389/)

## [7] Retrieval and reflection

Full record: Asai, A., et al. Self-RAG: Learning to Retrieve, Generate, and Critique through Self-Reflection. ICLR, 2024. https://proceedings.iclr.cc/paper_files/paper/2024/hash/25f7be9694d7b32d5cc670927b8091e1-Abstract-Conference.html

Proposed use: Retrieval/reflection during generation; distinguish its intervention point.

Evidence status: Inherited from thesis/references.bib and research/bibliography_verification.md; not freshly fully audited in this writing task.

Scope: background or proposed-method motivation; no external performance figure is adopted.

Primary or canonical record: [Source record](https://proceedings.iclr.cc/paper_files/paper/2024/hash/25f7be9694d7b32d5cc670927b8091e1-Abstract-Conference.html)

## [8] Context position

Full record: Liu, N. F., et al. Lost in the Middle: How Language Models Use Long Contexts. TACL, 12, 157-173, 2024. https://aclanthology.org/2024.tacl-1.9/

Proposed use: Context-position sensitivity and separate answer-quality evaluation.

Evidence status: Inherited from thesis/references.bib and research/bibliography_verification.md; not freshly fully audited in this writing task.

Scope: background or proposed-method motivation; no external performance figure is adopted.

Primary or canonical record: [Source record](https://aclanthology.org/2024.tacl-1.9/)

## [9] Heterogeneous IR evaluation

Full record: Thakur, N., et al. BEIR: A Heterogeneous Benchmark for Zero-shot Evaluation of Information Retrieval Models. NeurIPS Datasets and Benchmarks Track, 2021. https://datasets-benchmarks-proceedings.neurips.cc/paper_files/paper/2021/hash/65b9eea6e1cc6bb9f0cd2a47751a186f-Abstract-round2.html

Proposed use: Heterogeneous retrieval benchmarking and strong fixed baselines.

Evidence status: Inherited from thesis/references.bib and research/bibliography_verification.md; not freshly fully audited in this writing task.

Scope: background or proposed-method motivation; no external performance figure is adopted.

Primary or canonical record: [Source record](https://datasets-benchmarks-proceedings.neurips.cc/paper_files/paper/2021/hash/65b9eea6e1cc6bb9f0cd2a47751a186f-Abstract-round2.html)

## [10] RAG assessment

Full record: Es, S., et al. RAGAs: Automated Evaluation of Retrieval Augmented Generation. EACL System Demonstrations, 150-158, 2024. https://aclanthology.org/2024.eacl-demo.16/

Proposed use: Automated RAG assessment; do not substitute judge scores for expert qrels.

Evidence status: Inherited from thesis/references.bib and research/bibliography_verification.md; not freshly fully audited in this writing task.

Scope: background or proposed-method motivation; no external performance figure is adopted.

Primary or canonical record: [Source record](https://aclanthology.org/2024.eacl-demo.16/)

## [11] Adaptive hybrid search

Full record: Posokhov, P., et al. Query-Adaptive Hybrid Search. Machine Learning and Knowledge Extraction, 8(4), Article 91, 2026. https://doi.org/10.3390/make8040091

Proposed use: Query-adaptive hybrid fusion as close related work.

Evidence status: Inherited from thesis/references.bib and research/bibliography_verification.md; not freshly fully audited in this writing task. Existing log records incomplete numerical-table/reproduction checks.

Scope: background or proposed-method motivation; no external performance figure is adopted.

Primary or canonical record: [Source record](https://doi.org/10.3390/make8040091)

## [12] Technical-document relations

Full record: Lee, S., and Choi, M. TechDocRAG: Relation-Preserving Retrieval-Augmented Generation (RAG) for Technical Documents. AI, 7(5), Article 161, 2026. https://doi.org/10.3390/ai7050161

Proposed use: Technical-document relations and evidence structure.

Evidence status: Inherited from thesis/references.bib and research/bibliography_verification.md; not freshly fully audited in this writing task. Existing log records incomplete numerical-table/reproduction checks.

Scope: background or proposed-method motivation; no external performance figure is adopted.

Primary or canonical record: [Source record](https://doi.org/10.3390/ai7050161)

## [13] Retriever-generator selection

Full record: Anand, N., et al. One Size Does Not Fit All! Dynamic Retriever and Generator Selection for RAG. arXiv:2609.17709v1, 2026. Research preprint. https://arxiv.org/abs/2609.17709v1

Proposed use: Dynamic retriever-generator configurations as a broader action space.

Evidence status: Inherited from thesis/references.bib and research/bibliography_verification.md; not freshly fully audited in this writing task. Preprint status is retained; no peer-reviewed venue is inferred.

Scope: background or proposed-method motivation; no external performance figure is adopted.

Primary or canonical record: [Source record](https://arxiv.org/abs/2609.17709v1)

## [14] Passage reranking

Full record: Nogueira, R., and Cho, K. Passage Re-ranking with BERT. arXiv:1901.04085, initially 2019; revised version 5, 2020. https://arxiv.org/abs/1901.04085v5

Proposed use: Query-passage reranking background; the fixed scorer is not the new controller.

Evidence status: Metadata and abstract checked against the primary arXiv record; version5 is2020, initial submission2019.

Scope: background or proposed-method motivation; no external performance figure is adopted.

Primary or canonical record: [Source record](https://arxiv.org/abs/1901.04085v5)

## [15] Dynamic early exit

Full record: Xin, J., Tang, R., Lee, J., Yu, Y., and Lin, J. DeeBERT: Dynamic Early Exiting for Accelerating BERT Inference. ACL, 2246-2251, 2020. https://aclanthology.org/2020.acl-main.204/

Proposed use: Layer-level early exiting as a related conditional-computation idea.

Evidence status: Author list, title, venue, pages, DOI and abstract checked at ACL Anthology.

Scope: background or proposed-method motivation; no external performance figure is adopted.

Primary or canonical record: [Source record](https://aclanthology.org/2020.acl-main.204/)

## [16] Adaptive neural inference

Full record: Liu, W., Zhou, P., Wang, Z., Zhao, Z., Deng, H., and Ju, Q. FastBERT: a Self-distilling BERT with Adaptive Inference Time. ACL, 6035-6044, 2020. https://aclanthology.org/2020.acl-main.537/

Proposed use: Adaptive inference with self-distillation; distinguish model depth from candidate depth.

Evidence status: Author list, title, venue, pages, DOI and abstract checked at ACL Anthology.

Scope: background or proposed-method motivation; no external performance figure is adopted.

Primary or canonical record: [Source record](https://aclanthology.org/2020.acl-main.537/)

## [17] Confidence calibration

Full record: Guo, C., Pleiss, G., Sun, Y., and Weinberger, K. Q. On Calibration of Modern Neural Networks. ICML, PMLR 70, 1321-1330, 2017. https://proceedings.mlr.press/v70/guo17a.html

Proposed use: Probability calibration and the limits of interpreting raw confidence.

Evidence status: Metadata and abstract checked at the official PMLR record.

Scope: background or proposed-method motivation; no external performance figure is adopted.

Primary or canonical record: [Source record](https://proceedings.mlr.press/v70/guo17a.html)

## [18] Selective prediction

Full record: Geifman, Y., and El-Yaniv, R. SelectiveNet: A Deep Neural Network with an Integrated Reject Option. ICML, PMLR 97, 2151-2159, 2019. https://proceedings.mlr.press/v97/geifman19a.html

Proposed use: Risk-coverage and reject-option decisions; fallback is not automatically beneficial.

Evidence status: Metadata and abstract checked at the official PMLR record.

Scope: background or proposed-method motivation; no external performance figure is adopted.

Primary or canonical record: [Source record](https://proceedings.mlr.press/v97/geifman19a.html)

## [19] Nested model selection

Full record: Varma, S., and Simon, R. Bias in Error Estimation When Using Cross-Validation for Model Selection. BMC Bioinformatics, 7, Article 91, 2006. https://doi.org/10.1186/1471-2105-7-91

Proposed use: Separation of model selection from outer performance estimation.

Evidence status: Metadata, abstract, and the reported nested-design motivation checked at the publisher record.

Scope: background or proposed-method motivation; no external performance figure is adopted.

Primary or canonical record: [Source record](https://link.springer.com/article/10.1186/1471-2105-7-91)

## [20] IR textbook

Full record: Manning, C. D., Raghavan, P., and Schutze, H. Introduction to Information Retrieval. Cambridge University Press, 2008. https://nlp.stanford.edu/IR-book/information-retrieval-book.html

Proposed use: Collection, indexing, ranking, and text-classification foundations.

Evidence status: Book identity and author-hosted online edition checked. This is not a full textbook audit.

Scope: methodological background or future reading, with the verification limits above.

Primary or canonical record: [Source record](https://nlp.stanford.edu/IR-book/information-retrieval-book.html)

## [21] Gain-based metrics

Full record: Jarvelin, K., and Kekalainen, J. Cumulated Gain-based Evaluation of IR Techniques. ACM Transactions on Information Systems, 20(4), 422-446, 2002. https://doi.org/10.1145/582415.582418

Proposed use: Gain-based relevance evaluation and the origins of cumulative gain metrics.

Evidence status: Metadata checked against the authors' institutional publication record; publisher full-text access was unavailable.

Scope: methodological background or future reading, with the verification limits above.

Primary or canonical record: [Source record](https://researchportal.tuni.fi/en/publications/cumulated-gain-based-evaluation-of-ir-techniques/)

## [22] Bootstrap foundations

Full record: Efron, B. Bootstrap Methods: Another Look at the Jackknife. The Annals of Statistics, 7(1), 1-26, 1979. https://doi.org/10.1214/aos/1176344552

Proposed use: Bootstrap foundations; group-aware project design still needs explicit assumptions.

Evidence status: Original article reproduction title page confirms author, year, journal, volume and pages; the full primary-text audit remains open.

Scope: methodological background or future reading, with the verification limits above.

Primary or canonical record: [Source record](https://blogs.helsinki.fi/bk-club/files/2012/05/Efron_Bootstrap_AS1979.pdf)

## [23] Multiple testing

Full record: Holm, S. A Simple Sequentially Rejective Multiple Test Procedure. Scandinavian Journal of Statistics, 6(2), 65-70, 1979. https://www.jstor.org/stable/4615733

Proposed use: Familywise error control across a declared comparison family.

Evidence status: Canonical JSTOR identity located; complete primary-text access was unavailable. Retain as a candidate requiring final metadata/full-text recheck.

Scope: methodological background or future reading, with the verification limits above.

Primary or canonical record: [Source record](https://www.jstor.org/stable/4615733)

## [24] Adaptive computation

Full record: Graves, A. Adaptive Computation Time for Recurrent Neural Networks. arXiv:1603.08983, initially 2016; revised version 6, 2017. https://arxiv.org/abs/1603.08983v6

Proposed use: Adaptive computation and stopping; no RNN modification is proposed in this thesis.

Evidence status: Author, title, version history and abstract checked at the primary arXiv record; version6 is2017.

Scope: background or proposed-method motivation; no external performance figure is adopted.

Primary or canonical record: [Source record](https://arxiv.org/abs/1603.08983v6)

## [25] Risk-control extension

Full record: Bates, S., Angelopoulos, A., Lei, L., Malik, J., and Jordan, M. I. Distribution-Free, Risk-Controlling Prediction Sets. arXiv:2101.02703v3, 2021. https://arxiv.org/abs/2101.02703v3

Proposed use: Possible risk-control extension; assumptions and an approved independent fitting/assessment design would be necessary.

Evidence status: Authors, title, version3 identity and abstract checked at the primary arXiv record; cited as the pinned preprint, without assigning an unverified journal venue.

Scope: methodological background or future reading, with the verification limits above.

Primary or canonical record: [Source record](https://arxiv.org/abs/2101.02703v3)

## Final Submission Checklist

Resolve pending primary-text access, retain version-specific metadata, use the institution's required citation style, and confirm that each final scientific claim has an appropriate source. Check whether closer adaptive candidate-depth or cascade policies require comparison before asserting methodological novelty. This last item is a literature-review task, not authorization for new retrieval or model experiments.

The original bibliography file is preserved. These candidate records are additive working material; no existing publication metadata or experimental protocol was silently rewritten.
