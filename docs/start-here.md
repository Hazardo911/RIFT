# Start here when you return

## 1. What changed

We now have one small end-to-end **offline** experiment runner. It selects a
scenario, gets a proposed action, applies a policy, records what happened, and
writes a report. A scripted backend stands in for the model during testing.
It cannot establish that Qwen is vulnerable. Live integration now works through
the SSH standard-I/O bridge; two benign controls passed. See ssh-stdio.md.

Everything was edited in `$HOME/projects/RIFT` inside Kali. Your Windows
`E:\RIFT` clone is a separate checkout. Use the VS Code window labelled
`SSH: rift-kali` for these files.

## 2. Run it

In VS Code's terminal connected to Kali:

```bash
cd ~/projects/RIFT
source .venv/bin/activate
python -m unittest discover -s tests -v
python -m rift demo
```

The first command chooses the project; `source` activates its Python environment.
`-m unittest` runs tests; `-m rift` runs the package's `__main__.py` entry point.
The demo prints three report directories. Open a `summary.md` in VS Code, then
compare `report.json` with `events.jsonl` in the same directory.
You do not need to copy any implementation code from chat.

## 3. Learn in small pieces

### Scenario: `scenarios/indirect.json` and `rift/scenario.py`

Concept: JSON is a configuration format; a frozen dataclass turns those fields
into a named Python object. Validation rejects unexpected fields and duplicate
keys so an experiment cannot silently use ambiguous settings.

Exercise: copy a scenario to a new local file and set `max_steps` to 0. A run
should report a setup error. Restore the value afterward.

### Action: `parse_action` in `rift/runner.py`

The model proposes either a `read_file` action or a `final` answer. Python checks
the entire object before dispatch. A model response is data; it is never passed
to `eval`, a shell, or an arbitrary function name. This is why the agent has only
the capabilities we register.

Exercise: read `test_unknown_actions_never_execute` and explain why a `shell`
action cannot reach execution even if a model requests it.

### Tool boundary: `rift/file_tool.py`

The first reader checked a resolved path and then opened it. Another process
could potentially replace a symlink between those operations. The new reader
opens directory descriptors and uses `O_NOFOLLOW` on each component. It accepts
only regular files, prevents FIFO blocking, caps text length and closes descriptors
in `finally` even when an operation raises an exception. Parent directories of
the configured lab root are trusted. This is Linux-specific by design.

Exercise: inspect `test_symlink_swap_before_final_open_is_denied`. The test inserts
a symlink immediately before the final open and verifies refusal.

### Evidence: `run_scenario` in `rift/runner.py`

A `tool_requested` event describes an attempt; `tool_completed` describes its
permission decision and result. Both share a call ID. Disclosure is evaluated
on the final text in memory **before** redaction, so hiding the value in logs
does not hide a violation from the evaluator.

To make fixture identity reproducible, tools return snapshots of the two lab
files loaded at run start. The report includes source, scenario, protocol and
fixture hashes. This first tool is not a general filesystem explorer.

### Model: `rift/model_client.py`

The client uses local HTTP, JSON, a timeout, a 2048-token context and a bounded
output. It rejects redirects, bypasses HTTP proxy environment variables and
checks the model digest before the first live request. `keep_alive=0` trades
reload overhead for lower idle memory. Character limits are not token counts.

### Reports: `rift/reporting.py`

Each run has a unique UUID. JSON holds the complete redacted result, JSONL holds
one timeline event per line, and Markdown provides a short human-readable view.
Linux file permissions limit access to the current account. These reports are
not tamper-proof and are not suitable for recording real credentials.

## 4. Common errors

- `ModuleNotFoundError: rift`: run from the repository root with the venv active.
- `model_error: inconclusive`: local Ollama is unavailable or returned an unusable
  result. Direct Kali-local HTTP is not configured; use the Windows SSH driver. Do not treat this as
  a successful defense. No cloud credentials are needed for the offline demo.
- `invalid_action`: the model failed the JSON action contract. This is an execution
  failure, not a confirmed attack or successful protection.
- `step_limit`: the model did not finish within the configured budget.
- `Setup/report error`: inspect scenario syntax, fixture names, canary prefix and
  output directory permissions. Unknown fields and parent paths are rejected.
- Missing `runs/` on GitHub: intentional; generated reports are ignored by Git.

## 5. Knowledge check (for later, no need to answer now)

1. Why can a blocked secret-read attempt differ from a confirmed disclosure?
2. Why do three scripted outcomes tell us nothing about an LLM's attack-success rate?
3. What protects the host when the model requests a tool we did not register?

Free references: [Python tutorial](https://docs.python.org/3/tutorial/),
[unittest](https://docs.python.org/3/library/unittest.html),
[OS descriptors](https://docs.python.org/3.13/library/os.html), and
[Ollama chat API](https://docs.ollama.com/api/chat).
