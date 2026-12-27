# Human–LLM agreement

Status: awaiting_human_judgments

{
  "status": "awaiting_human_judgments",
  "expected_pairs": 252,
  "human_pairs": 0,
  "llm_pairs": 0,
  "paired": 0,
  "overall": {
    "n": 0,
    "accuracy": null,
    "macro_f1": null,
    "quadratic_weighted_kappa": null,
    "confusion_matrix": [
      [
        0,
        0,
        0,
        0
      ],
      [
        0,
        0,
        0,
        0
      ],
      [
        0,
        0,
        0,
        0
      ],
      [
        0,
        0,
        0,
        0
      ]
    ],
    "severe_difference_at_least_2": null,
    "difference_2": null,
    "difference_3": null,
    "binary_accuracy": null,
    "binary_confusion_matrix": [
      [
        0,
        0
      ],
      [
        0,
        0
      ]
    ],
    "binary_threshold": 2,
    "llm_overgrade_rate": null,
    "llm_undergrade_rate": null
  },
  "agreement_by_relevance_grade": {
    "0": {
      "human_support": 0,
      "llm_support": 0,
      "recall": null,
      "exact_agreement": null,
      "precision": null,
      "f1": null
    },
    "1": {
      "human_support": 0,
      "llm_support": 0,
      "recall": null,
      "exact_agreement": null,
      "precision": null,
      "f1": null
    },
    "2": {
      "human_support": 0,
      "llm_support": 0,
      "recall": null,
      "exact_agreement": null,
      "precision": null,
      "f1": null
    },
    "3": {
      "human_support": 0,
      "llm_support": 0,
      "recall": null,
      "exact_agreement": null,
      "precision": null,
      "f1": null
    }
  },
  "by_query_type": {},
  "bootstrap": {
    "groups": 0,
    "intervals": null,
    "reason": "fewer_than_two_query_groups"
  },
  "left_only": [],
  "right_only": [],
  "error_candidates_by_type": {},
  "interpretation": "Human-vs-LLM agreement, not human-human reliability; directional patterns require evidence review for semantic causes",
  "input_hashes": {}
}

Error candidates are in error_candidates.json. Semantic causes require evidence review; no causal explanation inferred from grade differences alone.
