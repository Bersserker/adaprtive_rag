# English Introduction and Chapter 1

This folder contains a new English-language manuscript and presentation based on the completed Stage 4.6A/B Adaptive Depth Reranking Oracle experiment and the earlier research synthesis. The existing thesis files, protocols, labels, and scientific results are preserved.

## Main deliverables

- [INTRODUCTION_AND_CHAPTER_1.docx](INTRODUCTION_AND_CHAPTER_1.docx): editable Word manuscript, covering all eight requested introduction topics and all three Chapter 1 sections, with references, figures, tables, and experimental source notes.
- [ADAPTIVE_DEPTH_RESEARCH.pptx](ADAPTIVE_DEPTH_RESEARCH.pptx): editable 26-slide widescreen PowerPoint deck with English speaker notes.
- [ADAPTIVE_DEPTH_RESEARCH.ppt](ADAPTIVE_DEPTH_RESEARCH.ppt): legacy PowerPoint version, provided in the explicitly requested PPT format.
- [INTRODUCTION_AND_CHAPTER_1.pdf](INTRODUCTION_AND_CHAPTER_1.pdf): rendered manuscript preview.
- [ADAPTIVE_DEPTH_RESEARCH.pdf](ADAPTIVE_DEPTH_RESEARCH.pdf): rendered slide preview.
- [INTRODUCTION_AND_CHAPTER_1.md](INTRODUCTION_AND_CHAPTER_1.md): readable English text with the same tables and figures.
- [PACKAGE_VERIFICATION.json](PACKAGE_VERIFICATION.json): checks, source preservation, English-only validation, and output hashes.

## Content coverage

The introduction covers relevance; the state of research; aim and objectives; object and subject; the hypothesis; methods; scientific novelty; and theoretical and practical significance.

Chapter 1 covers RAG architecture and technical documentation; lexical, dense, hybrid and reranked retrieval with adaptive routing; and evaluation metrics/protocols, limitations, and the formal research problem. The completed depth study supplies a concise empirical motivation rather than replacing the full experimental chapter.

The original H1 is preserved as unconfirmed by the completed development studies. H2 and the controller architecture remain proposed. Fixed-depth runtime, reconstructed quality, and hindsight Oracle allocations are clearly distinguished. Quality Train3061 is separated from measured latency Train300; matched300 quality is stated separately. No independent quality non-inferiority or trained adaptive-controller result is claimed.

## Supporting assets and reproduction

The four figures in [assets/](assets/) have English labels and PNG300dpi/SVG versions. Their numerical inputs come exclusively from existing saved artifacts. Architecture diagrams are conceptual proposals, not new measurements.

The source template, editable ODP source, slide text/notes, and creation script are retained in [build/](build/). The creation script uses the existing annotation Python runtime and locally cached python-docx/lxml; no dependency lock or project environment was modified and no package/model was downloaded. LibreOffice performs local office-format conversion with an isolated temporary profile. The exports contain editable text; diagrams and plots are embedded images.

The package was rendered and visually inspected. English-only checks cover document/presentation XML, speaker notes, rendered PDF text, and SVG labels. Existing bibliography records and their recorded verification qualifications were reused; a new systematic literature search was not performed.

No new model training, retrieval, LLM calls, annotation, Test/Audit/Calibration evaluation, next-stage experiment, or git push was performed. Production HOLD remains unchanged.
