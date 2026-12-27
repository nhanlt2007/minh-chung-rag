"""Offline integrity checks for the recorded rankings and paired Qwen runs."""

import json
import math
from statistics import mean, median

from app.core import DOCS, REVISION, ROOT
from tools.lab import BGE, XQUAD, metrics, uncertainty


def read(name):
    return json.loads((ROOT / "docs" / (name + ".json")).read_text(encoding="utf8"))


def audit():
    report = read("lab")
    assert (report["e5"], report["bge"], report["source"]) == (REVISION, BGE, XQUAD)
    dev = read("results")["rows"]
    inner, outer = report["local"], report["external"]
    assert len(inner["xyz"]) == len(dev) + len(DOCS)
    assert all(len(v) == 3 and all(map(math.isfinite, v)) for v in inner["xyz"])
    for part, ids, n in [
        (inner, {d["id"] for d in DOCS}, 64),
        (outer, set(range(240)), 240),
    ]:
        rows = part["rows"]
        assert len(rows) == len({r["qid"] for r in rows}) == n
        for i, r in enumerate(rows):
            if part is inner:
                assert r["qid"] == i and r["gold"] == dev[i]["refs"]
            else:
                assert r["gold"] == [i]
            assert len(r["rank"]) == len(r["top"]) == 4
            for top, ranks in zip(r["top"], r["rank"], strict=True):
                assert set(top) <= ids and len(set(top)) == len(top) <= 8
                for g, rank in zip(r["gold"], ranks, strict=True):
                    assert 0 <= rank <= len(ids)
                    assert (rank if rank <= 8 else 0) == (
                        top.index(g) + 1 if g in top else 0
                    )
            assert set(r["top"][2]) == set(r["top"][3])
            assert all(v <= 8 for v in r["rank"][3])
        assert part["metrics"] == [
            metrics([r["rank"][j] for r in rows if r["gold"]]) for j in range(4)
        ]
    assert outer["ci"] == uncertainty(outer["rows"])
    seen = {}
    for r in outer["rows"]:
        seen.setdefault(r["article"], r)
    assert len(seen) == 48
    gate=read("gated")
    calibration=gate["calibration"]
    assert set(calibration)=={r["qid"] for r in outer["rows"]}-{r["qid"] for r in seen.values()}
    assert len(calibration)==192
    pairs=list(calibration.values())
    best=max({x for a in pairs for x in a},key=lambda t:(sum((a>=t)+(b<t) for a,b in pairs),t))
    assert gate["threshold"]==best
    runs = [read("probe"), read("strict"),read("verified"),gate["rows"]]
    for v,g in zip(*runs[2:],strict=True):
        assert (v["reason"]=="verified")==(v["status"]!="declined")
        assert 0<=v["initial_f1"]<=1 and (v["initial"]=="exact")==(v["initial_f1"]==1)
        assert len(g["logits"])==4 and all(map(math.isfinite,g["logits"]))
        assert (max(g["logits"])<best)==(g["reason"]=="low_score")
        assert (g["reason"]=="quoted")==(g["status"]!="declined")
    assert all(len(run) == 96 for run in runs)
    for i, r in enumerate(seen.values()):
        g = r["gold"][0]
        for on in [True, False]:
            at = 2 * i + int(not on)
            context = [c for c in r["top"][3] if c != g][:4]
            if on:
                context[r["article"] % 4] = g
            for run in runs:
                row = run[at]
                assert (
                    row["qid"] == r["qid"]
                    and row["present"] == on
                    and row["context"] == context
                )
                assert row["ms"] > 0 and 0 <= row["f1"] <= 1
                assert row["contains_reference"] == runs[0][at]["contains_reference"]
                assert (row["status"] == "exact") == (row["f1"] == 1)
                if not on:
                    assert row["f1"] == 0 and row["status"] in {
                        "other_quote",
                        "untraced",
                        "declined",
                        "malformed",
                    }
    for run in runs:
        t = sorted(r["ms"] for r in run)
        neg = [r for r in run[1::2] if not r["contains_reference"]]
        print(
            "EM",
            sum(r["status"] == "exact" for r in run),
            "F1",
            round(mean(r["f1"] for r in run[::2]), 4),
            "abstentions",
            sum(r["status"] == "declined" for r in neg),
            "/",
            len(neg),
            "p50/p95 ms",
            median(t),
            t[91],
        )
    print("304 ranking traces and 384 reader observations checked.")


if __name__ == "__main__":
    audit()
