# Adaptive Retrieval Strategy Selection for Technical Documentation RAG

**Master's thesis working repository — English-language research materials**

**Working title:** *Development of a Method for Adaptive Retrieval Strategy Selection in RAG Systems for Technical Documentation*

**Document version:** 22 December 2026. **Status:** Research drafts only; no project-specific evaluation has been conducted or claimed.

## Files

```text
adaprive_rag_research/
├── README.md
├── CODEX_TASK.md
├── introduction.md
├── chapter_1.md
├── references.bib
├── research_plan.md
├── literature_matrix.md
├── research_gaps.md
├── bibliography_verification.md
├── review_report.md
├── docs/                         # Original topic justification and approved plan
└── adaptive_rag_thesis_md_bundle.zip  # Original import archive
```

| File | Purpose |
|---|---|
| `introduction.md` | Draft introduction: relevance, problem, objectives, object/subject, hypothesis, methods, expected contribution. |
| `chapter_1.md` | Literature-based Chapter 1 (sections 1.1–1.3), including formal retrieval and oracle definitions. |
| `references.bib` | Bibliographic records matching Markdown citation keys. |
| `literature_matrix.md` | Comparison of 15 references and targeted full-text evidence notes. |
| `research_gaps.md` | Narrow candidate gap, falsifiable questions, and novelty caveats. |
| `bibliography_verification.md` | Primary-source checks, publication status, and unresolved verification issues. |
| `research_plan.md` | January–May 2027 calendar and risk controls. |
| `review_report.md` | Editorial changes, word counts, validation, limitations, and supervisor questions. |
| `CODEX_TASK.md` | Instructions for a Codex agent to review and extend these drafts without fabricating evidence. |

## Scope

Four initial retrieval strategies: **BM25**, **Dense**, **Hybrid**, **Hybrid + Reranking**. A common structure-aware chunking baseline is fixed. The early **oracle experiment** is a research prerequisite, not a result that has already been obtained.

The proposed primary target is an absolute **Recall@5 gain of 0.03** relative to the validation-selected best fixed strategy with no more than a **20%** increase in mean retrieval-stage latency including routing overhead. These are **provisional** thresholds.

## Citations

The working Markdown files are at the repository root. The subdirectory paths in `CODEX_TASK.md` describe the original archive layout; they resolve to the root files listed above. The archive is preserved as the original input snapshot.

The thesis uses Pandoc-style Markdown citations such as `[@jeong2024adaptive]` and the matching `references.bib`. A bibliography can be rendered with Pandoc after a suitable CSL citation style is chosen. Markdown files remain readable without Pandoc.

Example, if Pandoc and a compatible PDF/Word engine are already available:

```bash
pandoc chapter_1.md --citeproc --bibliography=references.bib -o /tmp/chapter_1.html
```

HTML output is an optional local check, not an accepted thesis formatting standard.

## Scientific integrity

- Targeted primary-source checks and close-paper full-text inspection are logged, with unresolved metadata, table-audit, and reproduction issues. This is **not a completed systematic review**.
- Chapter content does not claim results from unperformed thesis experiments.
- The 2026 studies on adaptive hybrid retrieval, retriever–generator routing, and technical-document structure must be addressed before any novelty claim.
- Check references against institution-specific requirements before submission.

## Immediate next work

Review [the review report](review_report.md) and the revised manuscripts with the supervisor. Resolve the remaining source/protocol questions, then begin implementation with a small validated dataset and the development-only oracle feasibility experiment.
