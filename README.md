# Minh Chứng

**Vietnamese retrieval, source attribution and local Qwen evaluation.**

[![Open the interactive 3D retrieval lab](reports/preview.jpg)](https://nhanlt2007.github.io/minh-chung-rag/)

[**Explore the 3D lab**](https://nhanlt2007.github.io/minh-chung-rag/) · [Compare four rankers](https://nhanlt2007.github.io/minh-chung-rag/#bench) · [Remove evidence](https://nhanlt2007.github.io/minh-chung-rag/#probe) · [Methods and reproduction](reports/lab.md)

### What happens when evidence disappears?

| Question | Result |
|---|---|
| Can BGE find the annotated passage in the first five results? | **239/240** on a deterministic sample of Vietnamese XQuAD. MRR@5 rose from .9465 to .9835 after reranking. |
| Does Qwen quote the exact answer from the correct source? | **21/48** with the shorter extraction prompt. The second check retained 18/48. |
| When the reference string is absent, will it decline? | **39/40** after verification, up from 19/40. Verification also withheld 10 of 48 answers with the source present. |

These are separate retrieval and controlled generation experiments. The 3D explorer follows 43 local cards. The public app works in your browser. For an offline preview, run `docker build -t minh-lab .` and `docker run --rm --read-only -p 127.0.0.1:8080:8080 minh-lab` from this directory.

## Ask about the digit experiment

[Try the Qwen replay](https://nhanlt2007.github.io/minh-chung-rag/qa.html) · [Evaluation](reports/evaluation.md) · [Challenge traces](reports/challenge.json) · [Local security model](SECURITY.md)

> So sánh độ chính xác của 5-NN gốc và tăng cường khi dịch chéo.

The baseline got **39.43%** and the augmented classifier got **76.29%**. Open the Qwen replay, choose **Dịch chéo**, then follow K03 and A03 to the [original measurements](https://github.com/nhanlt2007/nhanlt2007/blob/264960407a6d45981d532af213f4d73a8b04108f/study/results/metrics.json). Select **Thiếu dữ liệu** to review the refusal cases.

## What runs where

| GitHub Pages | Local API |
|---|---|
| Search 43 Vietnamese evidence cards with BM25 in the browser. Replay 64 recorded examples with their sources and reference labels. | Ask new questions using multilingual E5, BM25 and Qwen3.5 9B in LM Studio. |
| No inference server or access to the author's computer. | Loopback only. No paid API key. Requires model files, memory and local compute. |

## Can the answer still be wrong when retrieval succeeds?

Yes. On 16 answerable challenge questions, the combined retriever brought back **all required passages in the first five for 16/16**. After inspecting the first run, I added terminology hints, fraction formatting and checks for unsupported conditions. **16/16** now pass the same joint text and citation check (previously [14/16](https://github.com/nhanlt2007/minh-chung-rag/blob/7d852021d2793b1695ef154b6b1870c556fa7db0/reports/challenge.json)). This is a regression result on known questions. The new selector returned empty IDs on 22/22 unsupported prompts and the exact required sources on 66/66 supported prompts across both internal sets. These numbers include application-side filtering. [Read the error analysis](reports/evaluation.md#challenge-errors).

## Pipeline

1. Read Vietnamese evidence cards linked to a fixed revision of [Digit Atlas and Gradient Lab](https://github.com/nhanlt2007/nhanlt2007/tree/264960407a6d45981d532af213f4d73a8b04108f/study). Numerical results are derived from the experiment JSON and explanatory cards are curated by hand.
2. Retrieve with accent-folded BM25 and [multilingual E5 base](https://huggingface.co/intfloat/multilingual-e5-base). The neural path uses the original Vietnamese text, query/passage prefixes, masked mean pooling and L2 normalization.
3. Add reciprocal ranks with constant 10. Filter the top five cards by requested metric, model, class and conditions. Ask local Qwen for source IDs at temperature zero. No tools or retrieval from arbitrary URLs.
4. Parse JSON, restrict citation IDs to retrieved evidence and check numeric strings and selected terms. Return the matched cards verbatim. These checks cannot establish semantic correctness.

## Run locally

Tested on Apple silicon with Python 3.12, a local E5 cache and the 4-bit MLX Qwen3.5 9B model in LM Studio. The environment snapshot is platform-specific. Model downloads need a network connection once. Use a private computer and check [security notes](SECURITY.md) first.

```bash
python3.12 -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements.lock
python -m tools.prefetch
lms get qwen/qwen3.5-9b@4bit
lms server start --bind 127.0.0.1 --port 1234
lms load qwen/qwen3.5-9b --identifier minh-chung-qwen -c 4096 --parallel 1 --ttl 3600 -y
HF_HUB_OFFLINE=1 python -m uvicorn app.server:app --host 127.0.0.1 --port 8765 --no-proxy-headers --no-access-log --limit-concurrency 12 --ws none
```

Skip download or startup steps for resources already present. In a second terminal, activate the environment and run `python -m tools.open_ui`. This opens the local page using a one-use ticket. Repeat after reloading the page. Opening the address directly gives read-only access to recorded examples. Reload the model with the same alias after an hour of inactivity if needed. Stop Uvicorn with Ctrl+C. To release the model run `lms unload minh-chung-qwen`. Stop a dedicated LM Studio server with `lms server stop` only when other projects are not using it.

From another terminal in the same environment, run the [example client](tools/ask.py).

```bash
python -m tools.ask "Gradient Descent hội tụ với tốc độ học nào trong Gradient Lab?"
```

`GET /health` reports index readiness only. `POST /v1/ask` accepts JSON with a single string field `question` and a local bearer read from the owner-only control file by the CLI or acquired with a browser ticket. Output includes `answer`, `status`, `sources` and `retrieved`. An empty citation list yields `insufficient`. Rejected model output yields `unverified`. Invalid bodies, excess traffic and unavailable inference produce HTTP errors. A session key is a browser boundary, not a user login.

## Reproduce

```bash
python -m tools.check
python -m pytest -q
# The next two commands require local models and replace the tracked result files.
python -m tools.evaluate
python -m tools.evaluate --challenge
```

The first command uses only Python's standard library. It checks the two recorded runs, input digests, BM25 rankings, labels, citations and aggregate metrics. CI runs this audit and JavaScript syntax checks. The test suite additionally exercises API boundaries without loading a model. Model output and latency can vary across runs.

To rebuild the cards, download the [pinned metrics file](https://raw.githubusercontent.com/nhanlt2007/nhanlt2007/264960407a6d45981d532af213f4d73a8b04108f/study/results/metrics.json) and run `python -m tools.build_corpus metrics.json`. Its digest is checked before use.

### Tiếng Việt

Minh Chứng là công cụ hỏi đáp về hai thí nghiệm học máy của Nhân. Trên web, xoay bản đồ 3D để xem cách xếp hạng nguồn. Mở [bản hỏi đáp](https://nhanlt2007.github.io/minh-chung-rag/qa.html), chọn câu mẫu để xem bản ghi của Qwen hoặc gõ từ khóa để tìm đoạn liên quan. Khi chạy trên Mac, bấm **Hỏi Qwen** để tạo câu trả lời mới. Luôn đối chiếu tên mô hình, điều kiện và số liệu với nguồn.

### Data credit

The original digit study uses E. Alpaydin and C. Kaynak (1998), [Optical Recognition of Handwritten Digits](https://doi.org/10.24432/C50P49), UCI Machine Learning Repository, [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/). The cards summarize classification scores on original and translated images. Model weights are distributed separately by their publishers.
