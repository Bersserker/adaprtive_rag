"""Local-only pinned Transformers adapters and explicitly synthetic test doubles."""

import os

import numpy as np

from adaptive_rag.retrieval.core import normalized, tokenize


class FixtureEncoder:
    """Engineering test double, not BGE, not a learned semantic model."""

    words = ("port", "lease", "missing", "alpha", "enabled", "beta", "ownership")

    def encode(self, texts: list[str]) -> np.ndarray:
        return normalized(
            [[1.0, *[float(word in text.casefold()) for word in self.words]] for text in texts]
        )


class FixtureReranker:
    """Transparent deterministic score fixture, never permitted on scientific data."""

    def score(self, query: str, passages: list[str]) -> list[float]:
        terms = set(tokenize(query))
        return [float(len(terms & set(tokenize(text)))) for text in passages]


class TorchRuntime:
    def __init__(self, config: dict):
        os.environ.setdefault("CUBLAS_WORKSPACE_CONFIG", ":4096:8")
        try:
            import torch
        except ImportError as exc:
            raise ValueError(
                "Neural runtime absent; install the reviewed models extra first"
            ) from exc
        self.torch = torch
        requested = config["device"]
        if requested not in {"auto", "cpu", "cuda"}:
            raise ValueError("Device must be auto, cpu or cuda")
        available = torch.cuda.is_available()
        if requested == "cuda" and not available:
            raise ValueError("CUDA requested but unavailable; no silent runtime change")
        self.device = "cuda" if requested != "cpu" and available else "cpu"
        self.dtype_name = config["cuda_dtype"] if self.device == "cuda" else config["cpu_dtype"]
        self.dtype = getattr(torch, self.dtype_name)
        torch.manual_seed(config["seed"])
        if self.device == "cuda":
            torch.cuda.manual_seed_all(config["seed"])
        torch.use_deterministic_algorithms(True)
        torch.backends.cuda.matmul.allow_tf32 = False
        torch.backends.cudnn.benchmark = False
        torch.set_num_threads(4)
        self.info = {
            "device": self.device,
            "dtype": self.dtype_name,
            "cpu_fallback": requested == "auto" and not available,
            "cuda_build": torch.version.cuda,
            "gpu_name": torch.cuda.get_device_name(0) if self.device == "cuda" else None,
        }

    def synchronize(self) -> None:
        if self.device == "cuda":
            self.torch.cuda.synchronize()


class TransformerEncoder:
    def __init__(self, directory, config: dict, runtime: TorchRuntime):
        try:
            from transformers import AutoModel, AutoTokenizer
        except ImportError as exc:
            raise ValueError(
                "Transformers dependency absent; neural execution unavailable"
            ) from exc
        self.runtime, self.config, self.truncated_inputs = runtime, config, 0
        self.tokenizer = AutoTokenizer.from_pretrained(
            str(directory),
            local_files_only=True,
            trust_remote_code=False,
        )
        self.model = (
            AutoModel.from_pretrained(
                str(directory),
                local_files_only=True,
                trust_remote_code=False,
                torch_dtype=runtime.dtype,
                use_safetensors=False,
            )
            .to(runtime.device)
            .eval()
        )

    def encode(self, texts: list[str]) -> np.ndarray:
        torch = self.runtime.torch
        values = []
        for start in range(0, len(texts), self.config["batch_size"]):
            batch = texts[start : start + self.config["batch_size"]]
            full = self.tokenizer(batch, truncation=False, padding=False)["input_ids"]
            self.truncated_inputs += sum(len(ids) > self.config["max_length"] for ids in full)
            tokens = self.tokenizer(
                batch,
                truncation=True,
                padding=True,
                max_length=self.config["max_length"],
                return_tensors="pt",
            )
            tokens = {name: tensor.to(self.runtime.device) for name, tensor in tokens.items()}
            with torch.inference_mode():
                cls = self.model(**tokens).last_hidden_state[:, 0]
                values.append(cls.float().cpu().numpy())
        return normalized(np.concatenate(values, axis=0))


class TransformerReranker:
    def __init__(self, directory, config: dict, runtime: TorchRuntime):
        from transformers import AutoModelForSequenceClassification, AutoTokenizer

        self.runtime, self.config, self.truncated_pairs = runtime, config, 0
        self.tokenizer = AutoTokenizer.from_pretrained(
            str(directory),
            local_files_only=True,
            trust_remote_code=False,
        )
        self.model = (
            AutoModelForSequenceClassification.from_pretrained(
                str(directory),
                local_files_only=True,
                trust_remote_code=False,
                torch_dtype=runtime.dtype,
                use_safetensors=True,
            )
            .to(runtime.device)
            .eval()
        )

    def score(self, query: str, passages: list[str]) -> list[float]:
        torch = self.runtime.torch
        scores = []
        for start in range(0, len(passages), self.config["batch_size"]):
            batch = passages[start : start + self.config["batch_size"]]
            queries = [query] * len(batch)
            full = self.tokenizer(queries, batch, truncation=False, padding=False)["input_ids"]
            self.truncated_pairs += sum(len(ids) > self.config["max_length"] for ids in full)
            tokens = self.tokenizer(
                queries,
                batch,
                truncation=True,
                padding=True,
                max_length=self.config["max_length"],
                return_tensors="pt",
            )
            tokens = {name: tensor.to(self.runtime.device) for name, tensor in tokens.items()}
            with torch.inference_mode():
                logits = self.model(**tokens).logits
                if logits.shape != (len(batch), 1):
                    raise ValueError("Reranker must return one logit per query-passage pair")
                scores.extend(logits[:, 0].float().cpu().tolist())
        return scores
