# Introduction and Chapter 1 Review Report

**Date:** 22 December 2026. **Outcome:** Revised English research drafts prepared for supervisor review. No thesis experiments were run and no experimental results are claimed. Institutional approval and final formatting are outstanding.

## Repository inspection and preserved inputs

Read `CODEX_TASK.md`, `README.md`, all seven specified manuscript/research files, and both Word documents in `docs/`. Inspected the ZIP inventory and confirmed that its nine Markdown/BibTeX members matched the root-level working files before editing. The repository has empty `src/` and `notebooks/` directories and no experimental dataset or implementation to assess.

The approved Word plan supplies the three-chapter outline and January–May 2027 calendar. Both are preserved. The plan Word document already had a local Git modification at the start; neither Word document was edited. The original import ZIP and `CODEX_TASK.md` were preserved. Root-level Markdown files remain in place, and README paths now reflect that layout. The academic files were already untracked when work began; ordinary `git diff` therefore does not display their edits against HEAD. The original ZIP remains a comparison snapshot.

The historical topic justification conflates Es et al. with RAGBench in one source list; the manuscript correctly distinguishes Es et al./RAGAs from Friel et al./RAGBench. Historical sources appearing only in that Word document have not been added as unverified manuscript references.

## Changed files

| File | Main revision |
|---|---|
| `introduction.md` | Retained six objectives; clarified falsifiable targets, scored population, development-only pilot, annotation validity, and conditional contributions. |
| `chapter_1.md` | Preserved sections 1.1–1.3; strengthened close-work comparison, operational strategy specifications, evidence mapping, feature availability, controls, statistics, and constrained objective. |
| `references.bib` | Pinned preprint revisions, aligned survey citation year with its selected revision, restored author spelling/initials, and qualified CRAG version differences. All 15 keys retained. |
| `literature_matrix.md` | Added primary-source section/table locations, experimental details, overlap findings, and unresolved reproduction issues. |
| `research_gaps.md` | Narrowed contribution; acknowledged existing oracle analyses and intent-based technical retrieval; distinguished feasibility from predictability and cost feasibility. |
| `bibliography_verification.md` | Replaced blanket verification labels with evidence depth and a source-by-source audit; recorded access limitations and source inconsistencies. |
| `research_plan.md` | Aligned pilot isolation, adaptive controls, relevance protocol, feature safeguards, and uncertainty criterion with the manuscript. Approved outline/calendar preserved. |
| `README.md` | Corrected working paths and citation command; linked the review deliverable and clarified review status. |
| `review_report.md` | Added this report. |

## Word counts

Counts use whitespace-delimited tokens, equivalent to `wc -w`, including headings, table cells, citations, and mathematical markup. They are source-file counts, not institution-formatted prose counts.

| Academic Markdown file | Before | After |
|---|---:|---:|
| Introduction | 1,493 | 1,519 |
| Chapter 1 | 4,562 | 5,312 |
| Literature matrix | 879 | 1,376 |
| Research gaps | 794 | 882 |
| Bibliography verification | 619 | 1,013 |
| Research plan | 624 | 878 |

Manuscript total: **6,831** source words. The additional Chapter 1 material specifies unresolved methodological choices rather than adding unsupported results.

## Source verification outcome

All 15 bibliography records were checked at the depth listed in `bibliography_verification.md`. Primary records were consulted for RAG, DPR, Adaptive-RAG, Self-RAG, BEIR, RAGAs, CRAG, Lost in the Middle, and the three selected arXiv preprints. The RRF author-hosted paper supports its formula and pilot-fixed constant. BM25's original publisher front matter confirms the existing citation fields despite a contradictory current DOI landing page.

The accessible methods/results of [Query-Adaptive Hybrid Search](https://www.mdpi.com/2504-4990/8/4/91), [DRAG v1](https://arxiv.org/html/2609.17709v1), and [TechDocRAG](https://www.mdpi.com/2673-2688/7/5/161) were inspected. Their overlap is substantive: oracle analysis, pipeline selection, and intent-conditioned technical retrieval already exist. The revised gap is conditional incremental evidence about the controlled S1–S4 problem. Exact extraction locations are in `literature_matrix.md`.

This review does not certify every numerical table or reproduce any reported result. Publisher PDF access failed for the two MDPI papers, and some tables were absent from text extraction. Their numerical gains have not been imported into the manuscript. CRAG's 2024 and 2026 versions differ materially; the published version is cited for its general mechanism.

## Validation performed

- All manuscript citation keys resolve to exactly one of 15 BibTeX entries; all entries are cited in Chapter 1.
- Checked BibTeX brace balance, display/inline mathematics delimiters, and Markdown table column consistency. This is a structural check, not a citation-renderer certification.
- Verified Introduction objectives 1–6, Chapter 1 sections 1.1–1.3, and consecutive subsection numbering.
- Checked English-language academic files and consistency of S1–S4, Recall@5, router-inclusive latency, 0.03/1.20 targets, and development/test separation.
- Reviewed the plan against the approved Word outline. No chapter or primary strategy was added.
- Pandoc is unavailable in the environment; no citation-rendered institutional document or PDF was produced.

## Remaining risks and supervisor decisions

1. **Confirm the primary claim and precision requirement.** Approve the 0.03 absolute Recall@5 and 1.20 mean-latency targets, the proposed joint confidence-bound criterion, and a fallback to exploratory reporting if the final test sample is too small. The proposed 200–300 questions are the total dataset, not the test size.
2. **Approve relevance units and annotation resources.** Decide whether canonical evidence units mapped from source spans are feasible, how alternative support is grouped, and how much independent annotation is available. Pooling cannot prove exhaustive relevance.
3. **Choose corpus and deployment scope.** Confirm domains, licenses, text-only/visual exclusions, authentic questions, version handling, and whether the intended transfer claim concerns new queries or new document families.
4. **Approve observable routing features and controls.** Accept the Avg-IDF adaptation and query-only learned router as minimum adaptive controls; decide whether reproducing adaptive fusion is feasible. Gold evidence types remain offline supervision/analysis only. The always-all ensemble's correlated lists and possible output equivalence require disclosure.
5. **Resolve reproduction and formatting issues.** Obtain original numerical tables and clarify related-work splits, thresholds, derived artifacts, and timing boundaries before detailed reproductions. Select the institutional citation style and render the final document. The original source mechanisms are not independently validated by this editorial review.

The next research milestone is a validated development-only oracle pilot, following agreement on these protocol decisions. It is not a request to begin confirmatory testing on an unfrozen design.
