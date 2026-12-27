"""Versioned extraction refinement; relevance rubric and strict evidence remain unchanged."""

from adaptive_rag.annotation.llm import PROMPT as PREVIOUS_PROMPT

PROMPT_VERSION = "annotation_v2"
EVIDENCE_RULES = """Evidence extraction rules:
- Copy evidence verbatim from the target chunk.
- Evidence must be an exact contiguous substring of the original target chunk.
- Prefer the shortest sufficient quotation.
- Prefer quotations of 5–30 words when sufficient.
- Preserve original whitespace, spelling, punctuation, capitalization and technical identifiers.
- Do not correct grammar or formatting.
- Do not add punctuation to the quotation.
- Do not use ellipses to combine separate fragments.
- Do not paraphrase evidence.
- Do not extract evidence from neighboring chunks.
- Select an interior quotation without trailing punctuation when possible.
- Verify that the quotation occurs literally in the target chunk before returning JSON."""
PROMPT = PREVIOUS_PROMPT + "\n\n" + EVIDENCE_RULES


def feedback(diagnostic: str, attempt: int) -> str:
    prefix = f"Previous attempt {attempt} failed validation ({diagnostic}). "
    if diagnostic == "invalid_evidence":
        return prefix + (
            "The previous evidence was not an exact substring of the target chunk. "
            "Select a shorter verbatim quotation and preserve the original characters. "
            "Copy only from TARGET, keeping whitespace and punctuation exactly; "
            "verify literal occurrence before returning JSON."
        )
    return prefix + (
        "Return one complete UTF-8 JSON object satisfying the supplied schema and all "
        "validation requirements. Preserve exact TARGET evidence and do not infer missing text."
    )
