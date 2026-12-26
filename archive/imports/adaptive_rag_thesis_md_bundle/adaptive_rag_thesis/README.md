# Adaptive Retrieval Strategy Selection for Technical Documentation RAG

**Master's thesis working repository — English-language research materials**

**Working title:** *Development of a Method for Adaptive Retrieval Strategy Selection in RAG Systems for Technical Documentation*

**Document version:** 22 December 2026. **Status:** Research drafts only; no project-specific evaluation has been conducted or claimed.

## Files

```text
adaptive_rag_thesis/
├── README.md
├── CODEX_TASK.md
├── thesis/
│   ├── introduction.md
│   ├── chapter_1.md
│   └── references.bib
└── research/
    ├── research_plan.md
    ├── literature_matrix.md
    ├── research_gaps.md
    └── bibliography_verification.md
```

| File | Purpose |
|---|---|
| `thesis/introduction.md` | Draft introduction: relevance, problem, objectives, object/subject, hypothesis, methods, expected contribution. |
| `thesis/chapter_1.md` | Literature-based Chapter 1 (sections 1.1–1.3), including formal retrieval and oracle definitions. |
| `thesis/references.bib` | Bibliographic records matching Markdown citation keys. |
| `research/literature_matrix.md` | Structured comparison of 15 foundational and closely related references. |
| `research/research_gaps.md` | Narrow, defensible candidate research gap, falsifiable questions, and novelty caveats. |
| `research/bibliography_verification.md` | Links, publication status, and verification TODOs. |
| `research/research_plan.md` | January–May 2027 calendar and risk controls. |
| `CODEX_TASK.md` | Instructions for a Codex agent to review and extend these drafts without fabricating evidence. |

## Scope

Four initial retrieval strategies: **BM25**, **Dense**, **Hybrid**, **Hybrid + Reranking**. A common structure-aware chunking baseline is fixed. The early **oracle experiment** is a research prerequisite, not a result that has already been obtained.

The proposed primary target is an absolute **Recall@5 gain of 0.03** relative to the validation-selected best fixed strategy with no more than a **20%** increase in mean retrieval-stage latency including routing overhead. These are **provisional** thresholds.

## Citations

The thesis uses Pandoc-style Markdown citations such as `[@jeong2024adaptive]` and the matching `thesis/references.bib`. A bibliography can be rendered with Pandoc after a suitable CSL citation style is chosen. Markdown files remain readable without Pandoc.

Example, if Pandoc and a compatible PDF/Word engine are already available:

```bash
pandoc thesis/chapter_1.md --citeproc --bibliography=thesis/references.bib -o chapter_1.html
```

HTML output is an optional local check, not an accepted thesis formatting standard.

## Scientific integrity

- Literature metadata has been cross-checked from official or scholarly records, but this is **not a completed systematic full-text review**.
- Chapter content does not claim results from unperformed thesis experiments.
- The 2026 studies on adaptive hybrid retrieval, retriever–generator routing, and technical-document structure must be addressed before any novelty claim.
- Check references against institution-specific requirements before submission.

## Immediate next work

Read `CODEX_TASK.md`, verify the closest prior work in full text, and review the draft introduction and Chapter 1 with the academic supervisor. Implementation should begin with a small validated dataset and the oracle feasibility experiment.
