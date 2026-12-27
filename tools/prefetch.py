"""Explicit one-time network step. Inference only reads the local E5 cache."""
from huggingface_hub import snapshot_download
from app.core import MODEL,REVISION

if __name__=='__main__':
    snapshot_download(repo_id=MODEL,revision=REVISION,allow_patterns=[
        'config.json','model.safetensors','tokenizer.json','tokenizer_config.json',
        'special_tokens_map.json','sentencepiece.bpe.model'])
