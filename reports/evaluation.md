# How often does a correct source lead to a correct answer?

[Development labels](../eval/cases.tsv) · [Development outputs](../docs/results.json) · [Challenge labels](../eval/challenge.tsv) · [Challenge outputs](challenge.json) · [Scoring code](../tools/evaluate.py)

The system answers questions about **two small ML studies**. The corpus has 43 Vietnamese cards linked to six source files, all pinned to the same Git revision. Labels refer to evidence cards, not entire files. For example, K03 and A03 share a file but describe different classifiers.

## Protocol

The development set contains 31 direct questions, eight paraphrases, seven unaccented queries, four comparisons and 14 unsupported prompts. It informed prompt and validation changes, including the check for model names. The second set was written after the initial development changes and later inspected for this revision. Both sets now measure regression behavior. It contains 16 answerable and eight unsupported questions. It uses the same corpus and core code. Neither set is an independent user study. No question appears verbatim in both sets, but several facts recur.

For each question, rank the 43 cards, take five from reciprocal rank fusion, apply field and condition filters, then make one call to Qwen3.5 9B (MLX 4-bit, context 4,096, maximum output 80 tokens, reasoning off, temperature 0). Qwen returns IDs only. The application copies whole cards in that order. This limits invented numbers but makes anchor matching easier than with free generation. The model sees no labels. All runs are sequential. JSON files include the questions, reference labels, top five per retriever, returned text, accepted citation IDs, status and duration. Rejected raw text is discarded.

## Retrieval

Hit@k counts questions with at least one required card by rank k. All@5 requires every reference, including both cards on comparisons. MRR@5 averages the reciprocal rank of the first reference and counts a miss as zero. Only answerable questions enter these metrics.

| Set | Retriever | Hit@1 | Hit@5 | All@5 | MRR@5 |
|---|---|---:|---:|---:|---:|
| Development | BM25 | 44/50 | 50/50 | 48/50 | 0.9350 |
| Development | E5 | 41/50 | 47/50 | 47/50 | 0.8683 |
| Development | Fusion | 40/50 | 50/50 | 50/50 | 0.8917 |
| Challenge | BM25 | 13/16 | 16/16 | 15/16 | 0.8958 |
| Challenge | E5 | 13/16 | 16/16 | 16/16 | 0.9062 |
| Challenge | Fusion | 15/16 | 16/16 | 16/16 | 0.9688 |

BM25 uses k₁ = 1.5, b = 0.75 and skips zero scores. Fusion sums 1/(10 + rank) over available lists, with ranks starting at one. Document order breaks ties. Fusion improved coverage of multi-source questions over BM25 in this sample. BM25 put a relevant document first more often on development. The generation stage was evaluated only with fusion, so this experiment cannot attribute changes in answer quality to a particular retriever.

## Generation and abstention

A positive case passes if the API answers, cites **exactly** the reference set and includes every required string at word boundaries after case, space, Unicode NFC and minus-sign normalization. No judge model is involved. This test can miss synonyms and accept a sentence that reverses two values. It measures a proxy for factual correctness.

| Measure | Development | Challenge |
|---|---:|---:|
| Answers returned on supported questions | 50/50 | 16/16 |
| Text anchors and exact citations | 50/50 | 16/16 |
| Explicit empty citations on unsupported prompts | 14/14 | 8/8 |
| Additional outputs blocked by validation | 0/14 | 0/8 |
| Unsupported answers shown | 0/14 | 0/8 |
| Median / p95, milliseconds | 433 / 552 | 426.5 / 603 |

A blocked output counts as a failed model abstention, even though the user sees a refusal. Times include retrieval, local inference and validation on one Apple silicon machine. They exclude index startup, the outer web server and rendering. The p95 is the nearest-rank observation. With 24 samples it is the second slowest query.

## Challenge errors

[Original run](https://github.com/nhanlt2007/minh-chung-rag/blob/7d852021d2793b1695ef154b6b1870c556fa7db0/reports/challenge.json) · [Current run](challenge.json)

The original 14/16 motivated changes to inference. Neither the labels, the retrieval corpus, nor the scoring rule changed. The same questions were rerun after the E5 runtime upgrade, so this comparison does not isolate the effect of any single change.

- **02 · terminology.** The original model cited D05 and described dimensions instead of the random seed. A Vietnamese synonym hint now identifies the requested parameter. The response cites D06 and reports 42.
- **06 · formatting.** The first response stated 286 out of 696 in prose. A ratio hint and source-checked formatting preserve the written fraction 286/696. The literal scorer is unchanged.
- **17 and 24 · validation.** Previously, two unsupported answers had to be blocked. Both return empty selections in this run.
- **Development.** The earlier run passed 46 of 50 supported prompts. The selector separates accuracy, counts, class recall and changes in percentage points. It preserves exact source text and drops unrelated comparison sources. One additional issue involved the phrase “học thêm từ các bản dịch ảnh”. The selector now recognizes it as augmentation.
- **Limits.** All 88 questions were used during development. The same generator can fail on unseen paraphrases. The selector can withhold relevant cards before Qwen sees them. Check [the external paired experiment](lab.md) for a different task with remaining errors.
