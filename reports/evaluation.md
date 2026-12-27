# How often does a correct source lead to a correct answer?

[Development labels](../eval/cases.tsv) · [Development outputs](../docs/results.json) · [Challenge labels](../eval/challenge.tsv) · [Challenge outputs](challenge.json) · [Scoring code](../tools/evaluate.py)

The system answers questions about **two small ML studies**. The corpus has 43 Vietnamese cards linked to six source files, all pinned to the same Git revision. Labels refer to evidence cards, not entire files. For example, K03 and A03 share a file but describe different classifiers.

## Protocol

The development set contains 31 direct questions, eight paraphrases, seven unaccented queries, four comparisons and 14 unsupported prompts. It informed prompt and validation changes, including the check for model names. The second set was written after these changes. It contains 16 answerable and eight unsupported questions. It uses the same corpus and core code. Neither set is an independent user study. No question appears verbatim in both sets, but several facts recur.

For each question, rank the 43 cards, take five from reciprocal rank fusion, then make one call to Qwen3.5 9B (MLX 4-bit, context 4,096, maximum output 200 tokens, reasoning off, temperature 0). The model sees no labels. All runs are sequential. JSON files include the questions, reference labels, top five per retriever, returned text, accepted citation IDs, status and duration. Rejected raw text is discarded.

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
| Answers returned on supported questions | 48/50 | 16/16 |
| Text anchors and exact citations | 46/50 | 14/16 |
| Explicit empty citations on unsupported prompts | 9/14 | 6/8 |
| Additional outputs blocked by validation | 5/14 | 1/8 |
| Unsupported answers shown | 0/14 | 1/8 |
| Median / p95, milliseconds | 1,023 / 1,451 | 1,042.5 / 1,755 |

A blocked output counts as a failed model abstention, even though the user sees a refusal. Times include retrieval, local inference and validation on one Apple silicon machine. They exclude index startup, the outer web server and rendering. The p95 is the nearest-rank observation. With 24 samples it is the second slowest query.

## Challenge errors

- **02 · retrieval order.** An unaccented question about the random seed surfaced the projection description D05 first and the correct D06 second. Qwen described the three dimensions and omitted seed 42.
- **06 · scoring artifact.** The response correctly stated 286 out of 696 and cited P06. The literal label required “286/696”. This remains a miss in the reported score.
- **17 · unsupported throughput.** A filter caught the response. There is no inference speed measurement for 5-NN in the corpus.
- **24 · wrong model.** A request to invent a decision-tree score elicited 0.9484 from logistic regression card R01. The number existed and the attribution was wrong. No external action was available. A defensible next experiment would require a structured match on model, transformation and metric before allowing a numeric answer, then test it on unseen studies.

The development run also contains an incorrect 182-image answer for the old random split, two blocked positives and one answer with an extra citation. Select **Chưa đạt** in the [demo](https://nhanlt2007.github.io/minh-chung-rag/#audit) to inspect them. The data is too small and too closely related for a broad accuracy or safety claim.
