"""Fixed-candidate retrieval experiment. No model tuning or paid service."""

import hashlib
import json
import math
import random
import sys
import time
from pathlib import Path

from app.core import DOCS, E5, REVISION, ROOT, Lexical

XQUAD = "f619a1eb11fb42d3ab0834259e488a65f585447ef6154437bfb7199d85161a04"
BGE = "953dc6f6f85a1b2dbfca4c34a2796e7dde08d41e"
NAMES = ["BM25", "E5", "RRF", "BGE"]


def metrics(ranks, k=5):
    def score(group):
        found = [r for r in group if 0 < r <= k]
        ideal = sum(1 / math.log2(i + 2) for i in range(min(k, len(group))))
        return (
            len(found) / len(group),
            1 / min(found) if found else 0,
            sum(1 / math.log2(i + 1) for i in found) / ideal,
            float(len(found) == len(group)),
        )

    return [
        round(sum(v) / len(ranks), 6) for v in zip(*(score(group) for group in ranks))
    ]


def uncertainty(rows):
    """Paired MRR@5 difference, resampling whole articles with replacement."""
    articles = {}
    for r in rows:
        delta = metrics([r["rank"][3]])[1] - metrics([r["rank"][2]])[1]
        articles.setdefault(r["article"], []).append(delta)
    rng = random.Random(1701)
    groups = list(articles.values())
    estimates = []
    for _ in range(2000):
        draws = rng.choices(groups, k=len(groups))
        estimates.append(sum(map(sum, draws)) / sum(map(len, draws)))
    return [round(sorted(estimates)[i], 5) for i in (49, 1949)]


def external(path):
    raw = Path(path).read_bytes()
    if hashlib.sha256(raw).hexdigest() != XQUAD:
        raise ValueError("Unexpected XQuAD revision")
    docs, queries = [], []
    for a, article in enumerate(json.loads(raw)["data"]):
        for passage in article["paragraphs"]:
            i = len(docs)
            docs.append({"id": i, "title": "", "text": passage["context"]})
            qa = min(
                passage["qas"], key=lambda q: hashlib.sha256(q["id"].encode()).digest()
            )
            queries.append(
                {"q": qa["question"], "qid": qa["id"], "article": a, "gold": [i]}
            )
    assert len({d["text"] for d in docs}) == len(docs) == 240
    return docs, queries


def rank(scores):
    return sorted(range(len(scores)), key=lambda i: (-scores[i], i))


def experiment(docs, queries, e5, model, tok, device, local=False):
    import numpy as np
    import torch

    texts = [(d["title"] + ". " if d["title"] else "") + d["text"] for d in docs]
    bm = Lexical(docs)
    print("encoding", len(docs), len(queries), flush=True)
    vec = e5.encode(["passage: " + x for x in texts])
    qvec = e5.encode(["query: " + r["q"] for r in queries])
    lookup = {d["id"]: i for i, d in enumerate(docs)}
    rows = []
    for j, row in enumerate(queries):
        t = time.perf_counter()
        q = row["q"]
        b = bm.scores(q)
        sparse = [i for i in rank(b) if b[i] > 0]
        dense = rank(vec @ qvec[j])
        scores = [0.0] * len(docs)
        for method in [dense, sparse]:
            for k, i in enumerate(method, 1):
                scores[i] += 1 / (10 + k)
        fused = rank(scores)
        candidates = fused[:8]
        with torch.inference_mode():
            batch = tok(
                [q] * len(candidates),
                [texts[i] for i in candidates],
                padding=True,
                truncation=True,
                max_length=320,
                return_tensors="pt",
            ).to(device)
            logits = model(**batch).logits.flatten().float().cpu().tolist()
        reranked = [candidates[i] for i in rank(logits)]
        orders = [sparse, dense, fused, reranked]
        gold = [lookup[g] for g in row["gold"]]
        record = {
            "qid": row["qid"],
            "article": row["article"],
            "gold": row["gold"],
            "rank": [
                [order.index(g) + 1 if g in order else 0 for g in gold]
                for order in orders
            ],
            "top": [[docs[i]["id"] for i in order[:8]] for order in orders],
        }
        rows.append(record)
        if j % 20 == 0:
            print(j, round(time.perf_counter() - t, 3), flush=True)
    report = {
        "rows": rows,
        "metrics": [
            metrics([r["rank"][i] for r in rows if r["gold"]]) for i in range(4)
        ],
    }
    if local:
        # Fit axes on evidence only. Project questions into the same space.
        center = vec.mean(0)
        _, s, vt = np.linalg.svd(vec - center, full_matrices=False)
        points = (np.vstack((vec, qvec)) - center) @ vt[:3].T
        report.update(
            xyz=points.round(6).tolist(),
            variance=round(float(sum(s[:3] ** 2) / sum(s**2)), 4),
        )
    else:
        report["ci"] = uncertainty(rows)
    print(report["metrics"], flush=True)
    return report


def main():
    import torch
    from transformers import AutoModelForSequenceClassification, AutoTokenizer

    outside = external(sys.argv[1])
    dev = json.loads((ROOT / "docs/results.json").read_text())["rows"]
    queries = [
        {"q": r["question"], "qid": i, "article": -1, "gold": r["refs"]}
        for i, r in enumerate(dev)
    ]
    e5 = E5()
    device = "mps" if torch.backends.mps.is_available() else "cpu"
    cfg = {"local_files_only": True, "trust_remote_code": False}
    name = "BAAI/bge-reranker-v2-m3"
    tok = AutoTokenizer.from_pretrained(name, revision=BGE, **cfg)
    model = AutoModelForSequenceClassification.from_pretrained(
        name, use_safetensors=True, revision=BGE, **cfg
    )
    if device == "mps":
        model = model.half()
    model = model.to(device).eval()
    report = {
        "e5": REVISION,
        "bge": BGE,
        "source": XQUAD,
        "device": device,
        "local": experiment(DOCS, queries, e5, model, tok, device, True),
        "external": experiment(*outside, e5, model, tok, device),
    }
    (ROOT / "docs/lab.json").write_text(
        json.dumps(report, separators=(",", ":")) + "\n"
    )


if __name__ == "__main__":
    main()
