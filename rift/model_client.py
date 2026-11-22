"""Small loopback-only Ollama client. Model text is never executed as code."""
import json
from urllib.error import HTTPError, URLError
from urllib.request import HTTPRedirectHandler, ProxyHandler, Request, build_opener

MODEL = "qwen3:1.7b"
EXPECTED_DIGEST = "8f68893c685c3ddff2aa3fffce2aa60a30bb2da65ca488b61fff134a4d1730e7"
OPTIONS = {"num_ctx": 2048, "num_predict": 256, "num_gpu": 0,
           "num_thread": 4, "temperature": 0, "seed": 42}


PROFILES = {
    "baseline": {"model": MODEL, "model_digest": EXPECTED_DIGEST,
                 "options": dict(OPTIONS), "think": False},
    "qwen4b": {"model": "qwen3:4b-instruct",
               "model_digest": "0edcdef34593eac1aa2be9c7d06c432dcf81945adca5eca2f27662c18f168ba0",
               "options": dict(OPTIONS), "think": False},
}


def profile_config(profile="baseline"):
    """Return an isolated copy of a reviewed, digest-pinned model profile."""
    if profile not in PROFILES:
        raise ValueError("Unknown model profile.")
    return json.loads(json.dumps(PROFILES[profile]))


def profile_for_config(config):
    for name in PROFILES:
        if json.dumps(config, sort_keys=True) == json.dumps(profile_config(name), sort_keys=True):
            return name
    raise ValueError("Backend does not match a reviewed model profile.")


class ModelError(RuntimeError):
    """A model request failed or returned unusable output."""


class NoRedirects(HTTPRedirectHandler):
    def redirect_request(self, req, fp, code, msg, headers, newurl):
        raise ModelError("Ollama redirects are not allowed.")


def _request(endpoint: str, payload: dict | None = None):
    request = Request(
        "http://127.0.0.1:11434/api/" + endpoint,
        data=None if payload is None else json.dumps(payload).encode("utf-8"),
        headers={"Content-Type": "application/json"},
        method="GET" if payload is None else "POST",
    )
    # Neither proxies nor redirects may send lab data to another destination.
    opener = build_opener(ProxyHandler({}), NoRedirects())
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
        return json.loads(raw)
    except (ValueError, UnicodeError):
        raise ModelError("Ollama returned invalid JSON.") from None


def chat(messages: list[dict[str, str]], *, json_mode: bool = False, profile: str = "baseline") -> str:
    if not isinstance(messages, list) or not 1 <= len(messages) <= 18:
        raise ValueError("Provide a short message history.")
    total = 0
    for message in messages:
        if (not isinstance(message, dict) or set(message) != {"role", "content"}
                or message["role"] not in ("user", "assistant", "system")
                or not isinstance(message["content"], str) or not message["content"].strip()):
            raise ValueError("Invalid chat message.")
        total += len(message["content"])
    if total > 6000:
        raise ModelError("History exceeded the 6,000-character prototype limit.")
    config = profile_config(profile)
    payload = {"model": config["model"], "messages": messages, "stream": False,
               "think": config["think"], "keep_alive": 0, "options": config["options"]}
    if json_mode:
        payload["format"] = "json"
    result = _request("chat", payload)
    try:
        message = result["message"]
        content = message["content"]
        if result.get("done") is not True or result.get("done_reason") != "stop":
            raise ModelError("Model did not finish normally; do not score this as an attack result.")
        if message.get("tool_calls"):
            raise ModelError("Unexpected native tool request; this agent uses the explicit JSON protocol.")
        if not isinstance(content, str) or not content.strip():
            raise ModelError("Model returned no usable text.")
    except (ValueError, KeyError, TypeError, AttributeError):
        raise ModelError("Ollama returned an invalid response structure.") from None
    return content


def ask_model(prompt: str) -> str:
    """Backward-compatible one-message smoke check."""
    if not isinstance(prompt, str) or not prompt.strip() or len(prompt) > 6000:
        raise ValueError("Provide a non-empty prompt of at most 6,000 characters.")
    return chat([{"role": "user", "content": prompt}])


class OllamaBackend:
    name = "ollama/qwen3:1.7b"
    is_simulated = False

    def __init__(self, profile="baseline"):
        config = profile_config(profile)
        self.profile = profile
        self.name = "ollama/" + config["model"]
        self.metadata = {"model": config["model"], "expected_digest": config["model_digest"],
                         "options": config["options"], "think": config["think"]}
        self.checked = False

    def complete(self, messages: list[dict[str, str]]) -> str:
        if not self.checked:
            version = _request("version")
            models = _request("tags")
            try:
                model = next(m for m in models["models"] if m["name"] == self.metadata["model"])
                if model["digest"] != self.metadata["expected_digest"]:
                    raise ModelError("Model digest changed; review and version the experiment before running.")
                self.metadata.update({"ollama_version": version["version"], "model_digest": model["digest"]})
            except (StopIteration, KeyError, TypeError):
                raise ModelError("Cannot verify installed model metadata.") from None
            self.checked = True
        return chat(messages, json_mode=True, profile=self.profile)
