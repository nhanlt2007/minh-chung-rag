# Security boundary

Use the local service on a trusted single-user machine. It is unsuitable for hosting on a LAN, proxy, tunnel or public server.

- GitHub Pages serves static files only. The demo searches bundled public data and displays saved evaluations. It has no API keys, analytics or remote model endpoint. Following a source link opens GitHub.
- The local app binds to 127.0.0.1:8765. The model endpoint is fixed at 127.0.0.1:1234. Keep LM Studio bound to loopback with cross-origin access disabled. Do not forward either port.
- A fresh bearer is rendered into the local HTML each launch. Host, Origin and Fetch Metadata checks, no CORS grants, a same-origin content policy and plain text rendering are defenses against requests from other sites. **Other local programs can fetch the page, obtain the bearer or call LM Studio directly.** This is not authentication against local malware, other users or privileged browser extensions.
- Requests allow one JSON question of 2–360 characters, at most 2,048 bytes, with a declared length. One inference runs at a time. The single worker limits authenticated submissions to 12 per minute. A local HTTP timeout limits waiting on the model. These controls do not provide general denial-of-service protection.
- The app reads a fixed corpus. No shell execution, file upload, dynamic URL fetching or model tools are offered. Prompts are untrusted. Validation can still accept an incorrect answer. Review the citations before acting.
- The launch command disables Uvicorn access logs and the model request sets store to false. LM Studio, the browser and the operating system can retain diagnostics or history. Avoid entering secrets. The evaluation script writes only the specified benchmark inputs and their outputs.
- Model weights and the Python environment stay outside the repository. E5 uses a pinned revision, offline loading, safetensors and no remote code. Check dependencies and model sources before installation. Do not put credentials in the web directory, Git history or public issues.

See the [OWASP REST security guidance](https://cheatsheetseries.owasp.org/cheatsheets/REST_Security_Cheat_Sheet.html) and [LM Studio documentation](https://lmstudio.ai/docs/developer) when adapting this setup.
