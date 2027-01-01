"""Lightweight ONNX Runtime inference engine using tokenizers and NumPy (no PyTorch/Transformers)."""

import threading
from typing import Tuple

import numpy as np

from app.ml.preprocessing import preprocess_for_transformer


def _numpy_softmax(logits: np.ndarray) -> np.ndarray:
    shifted = logits - np.max(logits, axis=-1, keepdims=True)
    exp = np.exp(shifted)
    return exp / np.sum(exp, axis=-1, keepdims=True)


class OnnxClassifierSession:
    """Sequential, memory-bounded CPU ONNX Runtime session + Hugging Face tokenizers.Tokenizer."""

    def __init__(
        self,
        onnx_path: str,
        tokenizer_json_path: str,
        max_length: int = 512,
        intra_op_threads: int = 1,
        inter_op_threads: int = 1,
        enable_cpu_mem_arena: bool = False,
        enable_mem_pattern: bool = False,
        max_concurrency: int = 1,
        queue_timeout_seconds: float = 10.0,
    ) -> None:
        import onnxruntime as ort
        from tokenizers import Tokenizer

        self.max_length = max_length
        self._semaphore = threading.Semaphore(max_concurrency)
        self._queue_timeout = queue_timeout_seconds

        self.tokenizer = Tokenizer.from_file(tokenizer_json_path)
        if hasattr(self.tokenizer, "enable_truncation"):
            self.tokenizer.enable_truncation(max_length=max_length)
        else:
            from tokenizers import Truncation

            self.tokenizer.truncation = Truncation(max_length=max_length)

        sess_opts = ort.SessionOptions()
        sess_opts.intra_op_num_threads = intra_op_threads
        sess_opts.inter_op_num_threads = inter_op_threads
        sess_opts.execution_mode = ort.ExecutionMode.ORT_SEQUENTIAL
        sess_opts.enable_cpu_mem_arena = enable_cpu_mem_arena
        sess_opts.enable_mem_pattern = enable_mem_pattern
        sess_opts.graph_optimization_level = ort.GraphOptimizationLevel.ORT_ENABLE_ALL

        self.session = ort.InferenceSession(
            onnx_path,
            sess_options=sess_opts,
            providers=["CPUExecutionProvider"],
        )
        self._input_names = {inp.name for inp in self.session.get_inputs()}

    def encode(self, text: str) -> Tuple[np.ndarray, np.ndarray]:
        cleaned = preprocess_for_transformer(text)
        enc = self.tokenizer.encode(cleaned)
        input_ids = np.array([enc.ids], dtype=np.int64)
        attention_mask = np.array([enc.attention_mask], dtype=np.int64)
        return input_ids, attention_mask

    def predict_logits_and_probs(self, text: str) -> Tuple[np.ndarray, np.ndarray]:
        input_ids, attention_mask = self.encode(text)
        feeds = {"input_ids": input_ids}
        if "attention_mask" in self._input_names:
            feeds["attention_mask"] = attention_mask

        acquired = self._semaphore.acquire(timeout=self._queue_timeout)
        if not acquired:
            raise RuntimeError("Inference queue is busy; please retry shortly.")
        try:
            outputs = self.session.run(None, feeds)
        finally:
            self._semaphore.release()

        logits = np.asarray(outputs[0][0], dtype=np.float64)
        probs = _numpy_softmax(logits)
        return logits, probs
