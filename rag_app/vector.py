"""Local semantic embeddings for the Northline classroom demo.

Uses the Apache-2.0 all-MiniLM-L6-v2 ONNX model, pinned to a revision.
Vector model and tokenizer files live in the ignored runtime directory.
"""
from functools import lru_cache
from pathlib import Path
import numpy as np
import onnxruntime as ort
from tokenizers import Tokenizer

MODEL_ID = 'sentence-transformers/all-MiniLM-L6-v2'
MODEL_REVISION = '1110a243fdf4706b3f48f1d95db1a4f5529b4d41'
DIMENSION = 384


@lru_cache(maxsize=1)
def _model(model_directory):
    path = Path(model_directory)
    tokenizer = Tokenizer.from_file(str(path / 'tokenizer.json'))
    tokenizer.enable_truncation(max_length=256)
    tokenizer.enable_padding()
    options = ort.SessionOptions()
    options.intra_op_num_threads = 1
    session = ort.InferenceSession(str(path / 'model.onnx'), sess_options=options,
                                   providers=['CPUExecutionProvider'])
    return tokenizer, session


def embed(texts, model_directory):
    """Return normalized vectors using attention-masked mean pooling."""
    if not texts:
        return np.empty((0, DIMENSION), dtype=np.float32)
    tokenizer, session = _model(str(model_directory))
    encoded = tokenizer.encode_batch(texts)
    ids = np.asarray([entry.ids for entry in encoded], dtype=np.int64)
    mask = np.asarray([entry.attention_mask for entry in encoded], dtype=np.int64)
    types = np.asarray([entry.type_ids for entry in encoded], dtype=np.int64)
    hidden = session.run(None, {'input_ids': ids, 'attention_mask': mask,
                                'token_type_ids': types})[0]
    weights = mask[..., None].astype(np.float32)
    pooled = (hidden * weights).sum(axis=1) / np.maximum(weights.sum(axis=1), 1e-9)
    norms = np.linalg.norm(pooled, axis=1, keepdims=True)
    return np.asarray(pooled / np.maximum(norms, 1e-9), dtype=np.float32)
