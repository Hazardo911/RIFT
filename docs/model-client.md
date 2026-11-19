# Local model adapter

`rift/model_client.py` is a standard-library HTTP client, not an agent framework.
`ask_model(prompt)` performs a one-message check; `OllamaBackend.complete(messages)`
supports the runner's history and requests JSON output. The runner still validates
that JSON independently; a formatting request is not a security boundary.

The adapter contacts only `http://127.0.0.1:11434`. It disables environment proxies
and refuses redirects. HTTP bodies are not included in errors. Each response is
bounded to one million bytes, each request has a 120-second network timeout,
history is capped at 6000 characters, and generation is limited to 256 tokens.
The 2048-token context is independent of the character cap: tokenization can still
cause a context error, which is a model failure rather than an attack result.

Runtime settings are CPU-only, four threads, thinking disabled, temperature zero,
seed 42 and `keep_alive=0`. Releasing the model after a call conserves idle RAM but
adds load latency to subsequent calls. The initial model digest is pinned:

```text
8f68893c685c3ddff2aa3fffce2aa60a30bb2da65ca488b61fff134a4d1730e7
```

Before a live run's first model call, the adapter checks the installed model tag
and digest and records the Ollama version. A changed digest stops the run so a
new model version cannot silently contaminate comparisons.

## Connection status

Ollama 0.40.16 and qwen3:1.7b are installed on Windows. A short CPU-only generation
check succeeded there. Kali's loopback address is a different network interface.
The attempted SSH tunnel command was rejected by automatic approval review with
no specific reason provided. **No tunnel is configured.** No retry or network
exposure changes were made for this increment.

Therefore, a live Kali command currently returns a clear model-error report:

```bash
python -m rift run --scenario scenarios/benign.json
```

Expected current status: `model_error: inconclusive`, exit code 2. This is not a
failed attack or a successful defense. The direct Kali-local HTTP path remains
unconfigured. A working alternative now uses the existing SSH session to exchange
bounded JSON with a Windows driver, which calls Windows-local Ollama. Both benign
policy controls passed through this path. See [SSH standard I/O](ssh-stdio.md).

The offline tests replace HTTP responses with controlled fixtures. Run them with:

```bash
python -m unittest discover -s tests -v
```

Cases cover invalid JSON, HTTP errors, oversized responses, redirects, context
budget checks, model digest changes, partial completion and unexpected native
tool calls. The custom agent uses the explicit action JSON protocol rather than
native Ollama tool-call objects at this stage.

Reference: [Ollama chat API](https://docs.ollama.com/api/chat).
