"""Deterministic query-only pilot stratification; labels are provisional heuristics."""

import random
import re
from collections import Counter, defaultdict

from adaptive_rag.data.validate import QUERY_TYPES


def query_type_hint(text: str) -> str:
    lower = text.casefold()
    if re.search(r"\b(error|fail(?:s|ed|ure)?|crash|troubleshoot|debug|pending|stuck)\b", lower):
        return "troubleshooting"
    if re.search(r"\b(difference|compare|comparison|versus|vs)\b|instead of|between .+ and", lower):
        return "comparison_or_multi_section"
    if re.search(
        r"\bhow (do|does|can|to|should)|\b(configure|install|enable|disable|steps)\b", lower
    ):
        return "procedure_or_configuration"
    if re.search(r"`|\bkubectl\b|--[a-z]|\b[A-Z][a-z]+[A-Z]\w*\b|\b[A-Z_]{3,}\b", text):
        return "exact_technical_identifier"
    return "conceptual"


def select_pilot(queries: list[dict], size: int = 200, seed: int = 42) -> tuple[list[dict], dict]:
    if type(size) is not int or size < 1:
        raise ValueError("Pilot size must be a positive integer")
    if any(row["split"] != "train" for row in queries):
        raise ValueError("Pilot sampling may only consume training queries")
    if len({row["source_group"] for row in queries}) < size:
        raise ValueError("Not enough distinct source groups for the requested pilot")
    rng = random.Random(seed)
    buckets = defaultdict(list)
    for row in sorted(queries, key=lambda row: row["query_id"]):
        category = row["query_type"]
        if category not in QUERY_TYPES:
            raise ValueError("Pilot sampling requires an explicit provisional query category")
        buckets[category].append(row)
    categories = sorted(QUERY_TYPES)
    quota = {
        key: size // len(categories) + (i < size % len(categories))
        for i, key in enumerate(categories)
    }
    for rows in buckets.values():
        rng.shuffle(rows)
    selected, used_groups = [], set()
    # Scarce strata first, deterministic tie order. One question per source page.
    for category in sorted(categories, key=lambda key: (len(buckets[key]), key)):
        accepted = 0
        for row in buckets[category]:
            if accepted >= quota[category]:
                break
            if row["source_group"] not in used_groups:
                selected.append(row)
                used_groups.add(row["source_group"])
                accepted += 1
    remainder = sorted(queries, key=lambda row: row["query_id"])
    rng.shuffle(remainder)
    for row in remainder:
        if len(selected) == size:
            break
        if row["source_group"] not in used_groups:
            selected.append(row)
            used_groups.add(row["source_group"])
    if len(selected) != size:
        raise ValueError("Pilot size could not be satisfied without repeating source groups")
    selected.sort(key=lambda row: row["query_id"])
    return selected, {
        "seed": seed,
        "size": size,
        "source_split": "train",
        "algorithm": "sorted IDs, seeded category shuffle, scarce strata first, unique pages",
        "query_type_source": "query_text_only_rules_v1_not_expert_annotation",
        "requested_type_quotas": quota,
        "available_query_type_counts": dict(
            sorted(Counter(q["query_type"] for q in queries).items())
        ),
        "selected_query_type_counts": dict(
            sorted(Counter(q["query_type"] for q in selected).items())
        ),
        "distinct_source_groups": len(used_groups),
        "query_ids": [q["query_id"] for q in selected],
    }
