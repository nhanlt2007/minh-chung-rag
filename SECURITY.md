# Security boundary

Use the local service on a trusted single-user machine. It is unsuitable for hosting on a LAN, proxy, tunnel or public server.

- GitHub Pages serves static files only. The demo searches bundled public data and displays saved evaluations. It has no API keys, analytics or remote model endpoint. Following a source link opens GitHub.
- The local app binds to 127.0.0.1:8765. The model endpoint is fixed at 127.0.0.1:1234. Keep LM Studio bound to loopback with cross-origin access disabled. Do not forward either port.
- The launcher reads a fresh owner-only control key from `.runtime/control` (directory 0700, file 0600). The HTML contains no key. A single-use browser ticket expires after 45 seconds and is exchanged only from the local origin. JavaScript clears the URL fragment before exchange and holds the resulting bearer in memory until the tab reloads. A new exchange invalidates the previous browser key. Browser sessions expire after 15 minutes of inactivity or one hour total and require the local Origin. Browser credentials cannot issue new tickets. Use one server worker.
- Host and Origin validation, Fetch Metadata checks, restrictive response headers, no CORS grants and text rendering reduce exposure to other sites. Local software running as the same user, browser extensions and software with access to the LM Studio port are outside this boundary. The LM Studio service is separate and may accept direct local calls without a token. Keep it closed when unused.
- Requests allow one JSON question of 2–360 characters, at most 2,048 bytes, with a declared length. One inference runs at a time. The single worker limits authenticated submissions to 12 per minute. A local HTTP timeout limits waiting on the model. These controls do not provide general denial-of-service protection.
- The app reads a fixed corpus. No shell execution, file upload, dynamic URL fetching or model tools are offered. Prompts are untrusted. Validation can still accept an incorrect answer. Review the citations before acting.
- The launch command disables Uvicorn access logs and the model request sets store to false. LM Studio, the browser and the operating system can retain diagnostics or history. Avoid entering secrets. The evaluation script writes only the specified benchmark inputs and their outputs.
- Model weights and the Python environment stay outside the repository. E5 uses a pinned revision, offline loading, safetensors and no remote code. Check dependencies and model sources before installation. Do not put credentials in the web directory, Git history or public issues.

See the [OWASP REST security guidance](https://cheatsheetseries.owasp.org/cheatsheets/REST_Security_Cheat_Sheet.html) and [LM Studio documentation](https://lmstudio.ai/docs/developer) when adapting this setup.

## Release checks

The review included 32 offline tests, Bandit at medium severity and above, a dependency consistency check and an OSV lookup for the pinned packages. The operating system showed both listeners on IPv4 loopback. No matching advisory was returned for the 54 pinned packages during this check. Repeat checks as advisories change. This is a limited review.

The tokenizer and weight loaders now pass the exact revision explicitly. Loading uses local cache files and disables remote code. The static site contains only public evidence and evaluation data. The additional evaluation paths read the same fixed dataset and contact only the local inference endpoint. The selector rejects duplicate fields and unknown IDs. Only text from local evidence cards reaches the answer renderer.

[Session guidance](https://cheatsheetseries.owasp.org/cheatsheets/Session_Management_Cheat_Sheet.html) · [LLM input and output controls](https://cheatsheetseries.owasp.org/cheatsheets/LLM_Prompt_Injection_Prevention_Cheat_Sheet.html)
