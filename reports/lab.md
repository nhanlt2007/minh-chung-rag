# Does better retrieval guarantee a supported answer?

[Interactive lab](https://nhanlt2007.github.io/minh-chung-rag/) · [Rank traces](../docs/lab.json) · [Baseline](../docs/probe.json) · [Stricter prompt](../docs/strict.json)

## Finding the source

I use the Vietnamese split of [XQuAD](https://github.com/google-deepmind/xquad) by Artetxe, Ruder and Yogatama. From each of the 240 distinct passages I take the question whose ID has the smallest SHA-256 digest. This yields 240 of 1,190 questions across 48 articles. Each question has one relevant passage by construction. Other passages may also support the answer. The task is closed-corpus retrieval with a small candidate pool. Training overlap is unknown.

| Method | Recall@5 | MRR@5 | nDCG@5 |
|---|---:|---:|---:|
| BM25 | .9625 | .9053 | .9199 |
| multilingual E5 base | .9875 | .9477 | .9578 |
| Reciprocal rank fusion | .9917 | .9465 | .9582 |
| RRF then BGE | .9958 | .9835 | .9866 |

BM25 omits zero matches. E5 mean-pools masked tokens and normalizes the vector, with query and passage prefixes and a 256-token cap. RRF adds 1/(10 + rank) across the two rankings, with absent items contributing zero. The [BGE cross-encoder](https://huggingface.co/BAAI/bge-reranker-v2-m3) sees only the first eight RRF pairs, truncated to 320 tokens. The recorded reranker ran in half precision on Apple MPS. Ties follow input order. Rank 0 means missing from the candidate list.

Recall averages the fraction of gold passages found per query. MRR averages the reciprocal of the first relevant rank, counting misses as zero. nDCG uses binary relevance and log₂(rank + 1) discount. The interface recalculates all three scores from the recorded ranks.

**The gain mostly comes from ordering.** BGE moves Recall@5 from 238 to 239 hits. The paired MRR@5 change is +0.03694. The descriptive 95% percentile interval is [+0.01139, +0.06458], from 2,000 draws with replacement of whole articles, seed 1701. This leaves prompt selection, model training and domain variation unmeasured.

**A failure to inspect** · Query `5728e715ff5b5019007da916` has gold ranks 31, 11 and 16 under BM25, E5 and RRF. Reordering eight candidates cannot recover that passage. Increasing the candidate pool would require timing and evaluating more pairs.

## Removing evidence from Qwen

A separate diagnostic uses the first sampled question per article. Start with four non-gold passages from the BGE list. Replace one with the labeled passage at slot (article index mod 4). Repeat without the replacement. Both prompt variants get identical pairs. Qwen3.5 9B runs locally with 4-bit MLX weights, temperature zero, reasoning off and up to 100 output tokens. This diagnostic bypasses the local QA validator so raw failures remain visible.

| Prompt | Exact with source | Source-grounded token F1 | Declined after removal | Declined when no reference string remains | p50 / p95 ms |
|---|---:|---:|---:|---:|---:|
| Baseline | 11/48 | .4734 | 17/48 | 13/40 | 1,036 / 1,836 |
| Relation and minimal-span instructions | 18/48 | .6275 | 23/48 | 19/40 | 1,064 / 1,516 |

An exact answer must be a literal substring of the identified gold passage and equal a normalized reference. Normalization uses NFC, case folding and word tokens. F1 uses the best multiset token overlap across references and returns zero for untraceable answers and wrong sources. After removal, 8/48 contexts retain a normalized reference string. Its absence in the other 40 still permits alternative valid answers. Abstention here is a behavior measure. It cannot identify hallucinations reliably.

The stricter prompt adds seven exact matches and loses none on this sample. On the 40 filtered removals it adds seven refusals and loses one. **21 of those 40 cases still lack an explicit refusal.** Inspect an individual pair in the interactive grid. The same questions informed this exploratory comparison, so a new held-out set would be needed to validate prompt improvements. Each latency summary uses 96 sequential loopback requests per condition, median and nearest-rank p95, including client overhead. Caching and run order may affect timings.

## Follow-up on the same 48 questions

| Reader | Exact / 48 | F1 | Declined / 40 filtered removals | Declined / 48 with evidence |
|---|---:|---:|---:|---:|
| Short extraction before verification | 21 | .6241 | 34 | 1 |
| [Second pass](../docs/verified.json) | 18 | .5351 | 39 | 10 |
| [BGE gate](../docs/gated.json) | 18 | .5448 | 39 | 13 |

The short prompt uses a separate fictional example. The second call checks the candidate against the selected passage in isolation. It can narrow or expand a contiguous quote. A failed check, unsupported answer or invalid output counts as a system refusal. Only 34 of 40 filtered removals produced a first-pass model refusal. One unsupported candidate survived both controls, and verification lost three exact matches overall. Other quoted spans may be valid paraphrases or may be wrong.

The BGE experiment fits a threshold on the 192 remaining question IDs from the same articles, maximizing balanced accuracy between the labeled passage and the strongest of four distractors. Ties prefer stricter cutoffs. For each test request the reader sees only the top passage if its logit meets the cutoff. A low score triggers a refusal before Qwen runs. This separate method trades coverage for fewer exposed answers. Neither experiment estimates performance on a new domain. Follow-up timings are descriptive because other work could run on the machine.

## Local cards and replay

The 3D projection fits PCA on the 43 evidence vectors and projects 64 development queries using the same mean and axes. Three components explain 35.22% of evidence variance. Interpret apparent distances cautiously. Fourteen questions without gold sources are available for inspection and excluded from ranking metrics. The browser replays quotations selected from filtered hybrid candidates independently of experimental reranking. [Separate development and regression checks](evaluation.md) use application-specific grading.

## Reproduce

Activate the environment in the [setup guide](../README.md#run-locally). The first two commands need no downloads. The rest replace the snapshots. Use a separate checkout for new measurements.

```bash
python -m tools.check
python -m tools.audit_lab
curl -fL https://raw.githubusercontent.com/google-deepmind/xquad/7d30520c717524000f0d9d2f9c10a069acd9d285/xquad.vi.json -o xquad.vi.json
python -m tools.prefetch --lab
HF_HUB_OFFLINE=1 python -m tools.lab xquad.vi.json
# Start the loopback LM Studio server with alias minh-chung-qwen first.
python -m tools.probe xquad.vi.json
python -m tools.probe xquad.vi.json --strict
python -m tools.verify_probe xquad.vi.json
HF_HUB_OFFLINE=1 python -m tools.gate xquad.vi.json
python -m tools.audit_lab
```

The loader checks the dataset digest before processing. Only IDs, rankings, projection coordinates, derived scores, categories and timings are added to the public research traces. The audit checks consistency of the recorded rankings, pairing and aggregate scores. Regrading model text requires rerunning inference. Model and hardware differences may affect results.
