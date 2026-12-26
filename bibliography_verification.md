# Bibliography Verification Log

**Review date:** 22 December 2026. **Status:** Targeted primary-source verification; not a systematic review or experimental replication.

## Verification scope

Metadata checks establish a record's identity and publication status. A full-text check establishes that a specified passage supports a claim; it does not independently validate the reported experiments. Accessible methods and results prose of the three closest 2026 papers was inspected, including their oracle and comparison protocols. Several publisher tables were not exposed in text extraction, and publisher PDF downloads returned HTTP 403. No numerical performance claim from those tables has been added to the manuscript. A complete table-by-table audit remains open.

The repository's original blanket “Verified” labels have been replaced with explicit verification depth. All links below were consulted during this review; access failures and disagreements are retained rather than resolved by assumption.

| Citation key | Primary source and status | Check performed / remaining qualification |
|---|---|---|
| `lewis2020rag` | [NeurIPS 2020 proceedings](https://proceedings.neurips.cc/paper/2020/hash/6b493230205f780e1bc26945df7481e5-Abstract.html) | Title, author list, venue, year, and architectural description checked. Restored Küttler's diacritic. Full experimental audit not performed. |
| `robertson2009bm25` | [Publisher DOI](https://doi.org/10.1561/1500000019) | Title/authors/year/DOI confirmed. Original publisher front matter in a [mirrored excerpt](https://scispace.com/pdf/the-probabilistic-relevance-framework-290mics7xy.pdf), PDF pp. 3 and 6, confirms 3(4):333–389. Current landing page conflicts; see B1. |
| `cormack2009rrf` | [Authors' two-page paper](https://cormack.uwaterloo.ca/cormacksigir09-rrf.pdf) | Title/authors, SIGIR 2009, §1 formula and pilot-fixed constant 60 checked. ACM DOI landing access failed; DOI and proceedings pagination retained, not newly certified from ACM. |
| `karpukhin2020dpr` | [EMNLP 2020](https://aclanthology.org/2020.emnlp-main.550/) | Official authors, title, pages 6769–6781, DOI, and dual-encoder description checked. No transfer of benchmark gains to the thesis corpus claimed. |
| `gao2023survey` | [arXiv v5](https://arxiv.org/abs/2312.10997v5) | Record and architecture taxonomy checked. Pin v5, 27 March 2024; bibliography year now 2024, initial submission 2023 noted. Stable key retained. |
| `jeong2024adaptive` | [NAACL 2024 PDF](https://aclanthology.org/2024.naacl-long.389.pdf) | Metadata and §§3.2, 4.2–4.4 checked: label construction, actions, oracle, metrics, fixed BM25. PDF spells Jong C. Park, unlike abbreviated landing-page metadata; bibliography follows PDF. |
| `asai2024selfrag` | [ICLR 2024 proceedings](https://proceedings.iclr.cc/paper_files/paper/2024/hash/25f7be9694d7b32d5cc670927b8091e1-Abstract-Conference.html) | Authors/title/status and retrieval/reflection mechanism checked. Full training and overhead audit remains open. |
| `yan2026crag` | [Findings IJCNLP-AACL 2026](https://aclanthology.org/2026.findings-aacl.151/) and [official PDF](https://aclanthology.org/2026.findings-aacl.151.pdf) | Author list, pages 2991–3003, DOI, and agent/tool orchestration description checked. Earlier [2024 v3](https://arxiv.org/abs/2401.15884v3) describes a different evaluator/refinement setup. Versions must not be treated as methodologically identical. |
| `thakur2021beir` | [NeurIPS Datasets and Benchmarks 2021](https://datasets-benchmarks-proceedings.neurips.cc/paper_files/paper/2021/hash/65b9eea6e1cc6bb9f0cd2a47751a186f-Abstract-round2.html) | Authors/title/status and heterogeneous evaluation scope checked. Dataset-specific relevance completeness not audited. |
| `es2024ragas` | [EACL 2024 demonstrations](https://aclanthology.org/2024.eacl-demo.16/) | Authors/title/pages/DOI and reference-free evaluation scope checked. Paper definitions do not certify a future software version; implementation metrics must be frozen separately. |
| `friel2024ragbench` | [arXiv v1](https://arxiv.org/abs/2407.11005v1) | Authors/title/2024 record and manual-domain examples checked. Pin v1, 25 June 2024; v2 exists from January 2025. No peer-reviewed venue assigned. License and evidence-label reuse remain open. |
| `liu2024lost` | [TACL 2024](https://aclanthology.org/2024.tacl-1.9/) | Authors/title/volume/pages/DOI and context-position finding checked. No universal claim about every current generator made. |
| `posokhov2026hybrid` | [MAKE 8(4), article 91](https://www.mdpi.com/2504-4990/8/4/91) | Metadata and accessible full-text §§3–6, Algorithms A1–A2 checked. Table-level numeric audit incomplete; split/cost ambiguities remain (B2). |
| `lee2026techdocrag` | [AI 7(5), article 161](https://www.mdpi.com/2673-2688/7/5/161) | Metadata and accessible full-text §§3–8 checked. Includes intent-conditioned retrieval, not representation alone. Table-level numeric audit and reproduction details remain open (B3). |
| `anand2026drag` | [arXiv v1 record](https://arxiv.org/abs/2609.17709v1), [HTML](https://arxiv.org/html/2609.17709v1), [PDF](https://arxiv.org/pdf/2609.17709) | Authors/title/date checked against record; methods and experiments inspected. Pin v1, 15 September 2026. Preprint only; PDF's placeholder ACM venue/year/DOI are not publication evidence (B4). |

## Unresolved issues and disposition

**B1 — BM25 landing-page conflict, citation resolved.** The current DOI redirect displays 4(1–2):1–174 and inconsistent copyright years. The original publisher front matter, inspected in the mirrored excerpt linked above (PDF p. 3 preferred citation and p. 6 article heading), specifies 3(4):333–389 (2009) with the matching DOI. Retain these original citation fields. The mirror supplies a primary-document excerpt, not an independent full-text or publisher-site audit; the landing-page discrepancy should remain documented.

**B2 — Adaptive hybrid reproduction.** §3.1 describes MLDR train/validation/test use, but Table 2 is captioned as development-set results. §3.3 efficiency assertions do not establish the thesis's router-inclusive timing boundary. §4 reports ten-run means without sufficient extracted dispersion for a numerical uncertainty comparison. Verify original tables, code, and split manifests before reproducing scores or quoting speedups. The thesis uses only supported mechanism-level claims.

**B3 — TechDocRAG reproduction.** Inspect exact curated-subset membership, annotation instructions, intent-label provenance, statistical uncertainty, and full resource-timing boundaries before reuse. Data Availability offers derived annotations/prompts/details upon request. Public parent benchmarks alone do not reproduce the controlled subset. Full table inspection is still required. Intent-specific expansion already overlaps with the proposed structure-aware routing rationale.

**B4 — DRAG reproduction.** §4.1.2's threshold prose reverses the equation's direction. §5.5 names checkpoint selection but does not sufficiently identify the supervised validation partition. Confirm corpus/index construction and treatment of queries for which no oracle configuration succeeds. A thesis Avg-IDF control must declare its own frozen rule and be called an adaptation. No thesis claim relies on the preprint's numerical gains.

**B5 — CRAG versions.** The official 2026 publication adds autonomous tool orchestration and evaluates five datasets; the 2024 preprint describes a lightweight evaluator and four datasets. The manuscript cites the 2026 mechanism at a general level. Detailed claims from the preprint require a separate version-specific citation rather than silently attributing them to the published version.

## Acceptance checks

- [x] Each manuscript citation key has one matching BibTeX entry; no uncited bibliography entries in the two manuscript files.
- [x] Closest 2026 work is explicitly compared; established oracle use and intent-based control are acknowledged.
- [x] Preprint URLs/revisions are pinned; published records are distinguished from preprints.
- [x] Accessible close-paper methods/results inspected and evidence locations recorded in `literature_matrix.md`.
- [ ] Original publisher numerical tables independently audited and all reproduction ambiguities resolved.
- [x] BM25 citation fields confirmed against original publisher front matter; conflicting current landing page documented.
- [ ] Corpus licenses, authentic queries, annotation resources, and benchmark reuse validated.
- [ ] Institutional CSL/bibliography style chosen and final document rendered.
- [ ] Publication status and source links rechecked before submission in 2027.
