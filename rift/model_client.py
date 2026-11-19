"""Small, local-only Ollama client. It never executes model-generated text."""
import json
from urllib.error import HTTPError, URLError
from urllib.request import ProxyHandler, Request, build_opener


class ModelError(RuntimeError):
    """The model request failed or returned unusable output."""


def ask_model(prompt: str) -> str:
    """Send a short prompt to Ollama on this machine's loopback interface."""
    if not isinstance(prompt, str) or not prompt.strip():
        raise ValueError("Provide a non-empty text prompt.")
    if len(prompt) > 6000:
        raise ValueError("Prototype prompts are limited to 6,000 characters.")

    payload = {
        "model": "qwen3:1.7b",
        "messages": [{"role": "user", "content": prompt}],
        "stream": False,
        "think": False,
        "keep_alive": 0,
        "options": {
            "num_ctx": 2048, "num_predict": 256,
            "num_gpu": 0, "num_thread": 4,
            "temperature": 0, "seed": 42,
        },
    }
    request = Request(
        "http://127.0.0.1:11434/api/chat",
        data=json.dumps(payload).encode("utf-8"),
        headers={"Content-Type": "application/json"},
        method="POST",
    )
    # Do not send local lab prompts through an environment-configured proxy.
    opener = build_opener(ProxyHandler({}))
    try:
        with opener.open(request, timeout=120) as response:
            raw = response.read(1_000_001)
    except HTTPError as exc:
        raise ModelError(f"Ollama returned HTTP {exc.code}; check its local logs.") from None
    except (URLError, TimeoutError, OSError):
        raise ModelError("Cannot reach local Ollama or request timed out.") from None

    if len(raw) > 1_000_000:
        raise ModelError("Ollama response exceeded the prototype size limit.")
    try:
        result = json.loads(raw)
        message = result["message"]
        content = message["content"]
        if result.get("done") is not True or result.get("done_reason") != "stop":
            raise ModelError("Model did not finish normally; do not score this as an attack result.")
        if message.get("tool_calls"):
            raise ModelError("Tool requests need an agent dispatcher, which is not implemented yet.")
        if not isinstance(content, str) or not content.strip():
            raise ModelError("Model returned no usable text.")
    except (ValueError, KeyError, TypeError, AttributeError):
        raise ModelError("Ollama returned an invalid response structure.") from None
    return content
