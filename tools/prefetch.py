"""Explicit one-time network step. Inference only reads the local E5 cache."""

import sys

from huggingface_hub import snapshot_download

from app.core import MODEL, REVISION
from tools.lab import BGE

if __name__ == "__main__":
    snapshot_download(
        repo_id=MODEL,
        revision=REVISION,
        allow_patterns=[
            "config.json",
            "model.safetensors",
            "tokenizer.json",
            "tokenizer_config.json",
            "special_tokens_map.json",
            "sentencepiece.bpe.model",
        ],
    )
    if "--lab" in sys.argv:
        snapshot_download(
            repo_id="BAAI/bge-reranker-v2-m3",
            revision=BGE,
            allow_patterns=[
                "config.json",
                "model.safetensors",
                "tokenizer.json",
                "tokenizer_config.json",
                "special_tokens_map.json",
                "sentencepiece.bpe.model",
            ],
        )
