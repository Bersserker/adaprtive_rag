"""Text-only features and train-fitted vocabularies; no metadata feature interface."""

import re

import numpy as np
from scipy import sparse
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.preprocessing import StandardScaler

WORDS = (
    "how",
    "what",
    "why",
    "where",
    "when",
    "which",
    "difference",
    "compare",
    "configure",
    "create",
    "delete",
    "troubleshoot",
    "error",
    "failed",
)
PATTERNS = {
    "kubectl": r"\bkubectl\b",
    "cli": r"\b(kubectl|kubeadm|helm|docker|curl|crictl|kustomize)\b",
    "flag": r"--[\w-]+",
    "yaml": r"\byaml\b|\b\w+\s*:\s",
    "json": r"\bjson\b|\{.+\}",
    "api_identifier": r"\b[a-z]+\.[a-z]+(?:\.[a-z]+)?/v\d|\b[A-Z][a-z]+(?:[A-Z][a-z]+)+\b",
    "camel_case": r"\b[a-zA-Z]+[A-Z][a-z]+\b",
    "snake_case": r"\b\w+_\w+\b",
    "filename": r"\b[\w.-]+\.(?:yaml|yml|json|conf|log|sh|crt|key)\b",
    "path": r"(?:/[\w.-]+){2,}",
    "url": r"https?://\S+",
    "ip": r"\b(?:\d{1,3}\.){3}\d{1,3}\b",
    "version": r"\bv?\d+\.\d+(?:\.\d+)?\b",
    "error_code": r"\b(?:[45]\d\d|E\d+|CrashLoopBackOff|OOMKilled|ErrImagePull)\b",
    "acronym": r"\b[A-Z]{2,}\b",
}
STRUCTURAL = (
    "chars",
    "words",
    "mean_word_length",
    "numbers",
    "numeric_fraction",
    "special",
    "uppercase",
    "hyphens",
    "dots",
    "slashes",
    "bge_tokens",
)


def technical(text, token_count):
    if not isinstance(text, str):
        raise TypeError("Only query text is accepted")
    words = re.findall(r"\w+", text)
    n = len(text)
    lower = text.casefold()
    return [
        n,
        len(words),
        np.mean([len(w) for w in words]) if words else 0,
        len(re.findall(r"\d+", text)),
        sum(c.isdigit() for c in text) / max(n, 1),
        sum(not c.isalnum() and not c.isspace() for c in text),
        sum(c.isupper() for c in text),
        text.count("-"),
        text.count("."),
        text.count("/"),
        token_count,
        *[
            int(bool(re.search(p, text, 0 if k in ("camel_case", "acronym") else re.I)))
            for k, p in PATTERNS.items()
        ],
        *[int(bool(re.search(r"\b" + w + r"\b", lower))) for w in WORDS],
        int(
            any(
                re.search(r"\b" + w + r"\b", lower)
                for w in ("who", "what", "how", "where", "why", "when", "which")
            )
        ),
    ]


def load_tokenizer():
    from transformers import AutoTokenizer

    return AutoTokenizer.from_pretrained(
        "artifacts/models/bge-m3", local_files_only=True, trust_remote_code=False
    )


class FeatureBank:
    def __init__(self):
        self.word = TfidfVectorizer(
            ngram_range=(1, 2), max_features=8000, min_df=2, sublinear_tf=True
        )
        self.char = TfidfVectorizer(
            analyzer="char", ngram_range=(3, 5), max_features=8000, min_df=2, sublinear_tf=True
        )
        self.scaler = StandardScaler()
        self.tokenizer = load_tokenizer()
        self.fitted = False

    def tech(self, texts):
        counts = [
            len(t) for t in self.tokenizer(texts, padding=False, truncation=False)["input_ids"]
        ]
        return np.asarray(
            [technical(t, n) for t, n in zip(texts, counts, strict=True)], dtype=float
        )

    def fit(self, train_texts):
        if any(not isinstance(t, str) for t in train_texts):
            raise TypeError("Train text only")
        self.word.fit(train_texts)
        self.char.fit(train_texts)
        self.scaler.fit(self.tech(train_texts))
        self.fitted = True
        return self

    def transform(self, texts, vectors, mode):
        if not self.fitted or any(not isinstance(t, str) for t in texts):
            raise ValueError("Fitted bank and query text strings required")
        pieces = []
        if mode in ("tfidf", "tfidf+technical", "all"):
            pieces += [self.word.transform(texts), self.char.transform(texts)]
        if mode in ("technical", "tfidf+technical", "embedding+technical", "all"):
            pieces += [sparse.csr_matrix(self.scaler.transform(self.tech(texts)))]
        if mode in ("embedding", "embedding+technical", "all"):
            if vectors is None or np.asarray(vectors).shape != (len(texts), 1024):
                raise ValueError("Query BGE embeddings required, not IDs/rankings")
            pieces += [sparse.csr_matrix(vectors)]
        if not pieces:
            raise ValueError("Unknown feature mode")
        return sparse.hstack(pieces, format="csr")

    def names(self, mode):
        values = []
        if mode in ("tfidf", "tfidf+technical", "all"):
            values += ["word:" + w for w in self.word.get_feature_names_out()]
            values += ["char:" + w for w in self.char.get_feature_names_out()]
        if mode in ("technical", "tfidf+technical", "embedding+technical", "all"):
            values += list(STRUCTURAL) + list(PATTERNS) + list(WORDS) + ["question_word"]
        if mode in ("embedding", "embedding+technical", "all"):
            values += [f"bge_cls_{i}" for i in range(1024)]
        return values
