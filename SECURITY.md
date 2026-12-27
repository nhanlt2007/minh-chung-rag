# Security boundary

Use the local service on a trusted single-user machine. It is unsuitable for hosting on a LAN, proxy, tunnel or public server.

- GitHub Pages serves static files only. The demo searches bundled public data and displays saved evaluations. It has no API keys, analytics or remote model endpoint. Following a source link opens GitHub.
- The local app binds to 127.0.0.1:8765. The model endpoint is fixed at 127.0.0.1:1234. Keep LM Studio bound to loopback with cross-origin access disabled. Do not forward either port.
- The launcher reads a fresh owner-only control key from `.runtime/control` (directory 0700, file 0600). The HTML contains no key. A single-use browser ticket expires after 45 seconds and is exchanged only from the local origin. JavaScript clears the URL fragment before exchange and holds the resulting bearer in memory until the tab reloads. Browser credentials cannot issue new tickets. Use one server worker.
- Host and Origin validation, Fetch Metadata checks, restrictive response headers, no CORS grants and text rendering reduce exposure to other sites. Local software running as the same user, browser extensions and software with access to the LM Studio port are outside this boundary. The LM Studio service is separate and may accept direct local calls without a token. Keep it closed when unused.
- Requests allow one JSON question of 2–360 characters, at most 2,048 bytes, with a declared length. One inference runs at a time. The single worker limits authenticated submissions to 12 per minute. A local HTTP timeout limits waiting on the model. These controls do not provide general denial-of-service protection.
- The app reads a fixed corpus. No shell execution, file upload, dynamic URL fetching or model tools are offered. Prompts are untrusted. Validation can still accept an incorrect answer. Review the citations before acting.
- The launch command disables Uvicorn access logs and the model request sets store to false. LM Studio, the browser and the operating system can retain diagnostics or history. Avoid entering secrets. The evaluation script writes only the specified benchmark inputs and their outputs.
- Model weights and the Python environment stay outside the repository. E5 uses a pinned revision, offline loading, safetensors and no remote code. Check dependencies and model sources before installation. Do not put credentials in the web directory, Git history or public issues.

See the [OWASP REST security guidance](https://cheatsheetseries.owasp.org/cheatsheets/REST_Security_Cheat_Sheet.html) and [LM Studio documentation](https://lmstudio.ai/docs/developer) when adapting this setup.

## Release checks

The local audit checked the 54 pinned packages against OSV, ran 16 tests and verified the two IPv4 listener addresses. A static Bandit scan raised two B615 notices for the E5 loader. The calls receive the pinned revision through a shared settings dictionary with local-only loading and remote code disabled. No unpinned download occurs in those calls. Recheck dependencies over time as advisories can change. This review is not a penetration test or a guarantee.

### Offline research snapshots

The public lab reads static files from the same origin. The paired probe sends passages to the local LM Studio loopback endpoint only. The static container includes just the browser files. Do not forward local model ports or serve the repository root.

Bandit B615 flags the two E5 calls that unpack a settings dictionary in `app/core.py`. The shared options contain the exact model revision, enforce local cache use and disable remote code. The model also requires safetensors. The test `test_e5_loader_pins_both_calls` checks the arguments received by each loader. The evaluation source files retain the hashes from the original runs. Downloads are a separate explicit step. Review pinned revisions before updating them.
