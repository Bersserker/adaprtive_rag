# Codex Task: Review and Finalize the Introduction and Chapter 1

## Role and mandatory language

Act as a scientific editor and ML/NLP research assistant. All manuscript text, research notes, tables, figure labels, and source comments must be **in English**. Preserve the user's approved thesis topic and supervisor's revised three-chapter structure.

## Input material

Read all of these files before editing:

1. `thesis/introduction.md`
2. `thesis/chapter_1.md`
3. `thesis/references.bib`
4. `research/literature_matrix.md`
5. `research/research_gaps.md`
6. `research/bibliography_verification.md`
7. `research/research_plan.md`

## Mission

Improve the manuscript to a coherent Master's-level Introduction and Chapter 1. Do not merely enlarge it. Preserve the clear division between retrieval, generation, and cost evaluation; a four-strategy pool; technical-document characteristics; and the methodological rationale for early oracle testing.

### Introduction requirements

- Research background and relevance.
- Research problem, aim, and six logically related tasks.
- Object and subject of research.
- Preliminary quantitative and falsifiable hypothesis.
- Planned methods, anticipated contributions, theoretical/practical significance.
- Brief overview of three chapters.

### Required Chapter 1 structure

**1.1 RAG Architecture and Technical Documentation as an Information Source** — RAG foundations; evidence structure, versions, tables, code, procedures, cross-references; chunking trade-offs; technical query taxonomy.

**1.2 Retrieval Strategies and Adaptive Query Routing Methods** — BM25; dense; hybrid/RRF; reranking; Adaptive-RAG; Self-RAG; CRAG; recent 2026 works, especially query-adaptive hybrid search, dynamic retriever–generator selection, and TechDocRAG; concrete fixed pool S1–S4.

**1.3 Evaluation Metrics, Limitations of Existing Approaches, and Problem Formulation** — separate retrieval, generation, and computational-cost metrics; annotation validity; early oracle experiment; best fixed and alternative controls; ablations; statistics; formal objective and limitations.

## Research integrity constraints

1. Do not invent references, peer-review statuses, or numerical results.
2. Do not describe the thesis's expected outcomes as accomplished.
3. Never claim that adaptive retrieval or technical-document-aware RAG is novel by itself; compare directly with the verified 2026 studies.
4. Distinguish the hindsight oracle from a deployable router.
5. Use **Recall@5** as the provisional primary retrieval metric, and measure router-inclusive mean retrieval latency as the provisional primary cost constraint.
6. Do not use the test set for selecting the best fixed strategy, training the router, or choosing hyperparameters.
7. Distinguish a generated source anchor from exhaustively annotated relevance evidence.
8. Check important paper claims against primary-source full texts and record unresolved verification issues.
9. Preserve scientific uncertainty and report methodological limitations.

## Execution order

1. Inspect the repository; do not overwrite unknown work.
2. Review `research/bibliography_verification.md` and fully inspect the closest 2026 related work.
3. Expand `research/literature_matrix.md` with experimental details and exact evidence locations.
4. Update `research/research_gaps.md` to reflect any newly discovered overlap.
5. Edit `thesis/introduction.md` and `thesis/chapter_1.md` for clarity, accuracy, and academic depth.
6. Check citation keys against `thesis/references.bib` and ensure bibliographic entries are correct.
7. Check terminology, section numbering, equations, and consistency with `research/research_plan.md`.
8. Produce a final report with changed files, word counts, verified sources, remaining risks, and supervisor questions.

## Acceptance criteria

- The two chapters are coherent and written fully in English.
- Chapter 1 contains sections 1.1, 1.2, and 1.3 and a narrow research-gap argument.
- The four retrieval strategies and oracle definition are explicit.
- No fabricated results or citations.
- Each cited reference has a matching BibTeX entry.
- The chapter text is suitable for academic review, though not represented as a final institution-approved thesis.

**Start by reading the repository files; then verify the most closely related literature before making substantial changes to the draft.**
