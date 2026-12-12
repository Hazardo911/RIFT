# Start here

RIFT grew into two pieces of work. Pick the one you want to explore; you do not
need to set up both.

## I want to try the website

1. Open the RIFT test app using its address shared separately.
2. Start a free session. GitHub sign-in is optional while guest testing is open.
3. Choose an example, or select **Use my own text**.
4. Ask one clear question. For your own text, paste a short, non-sensitive
   passage or upload a `.txt`/`.md` file. The current limit is 10,000 characters.
5. Optionally add reference phrases, one per line. RIFT checks whether the phrases
   are in both the text it supplied to the assistant and the answer. This is a
   basic check, not fact verification.
6. Read the answer and the steps report. A completed run can still be wrong,
   unscored or inconclusive.

PDF and Word files are not parsed by the web app. Copy the text into the page
instead. The app sends submitted text to a hosted AI service, so do not paste
confidential material. The [web guide](cloud-web.md) describes data handling,
limits and failure cases.

## I want to understand the experiments

Start with the [evidence index](research-index.md). It lists the studies in plain
language and keeps the file-agent results separate from the retrieval-agent
results. Then open the [evidence viewer](results-viewer.html) to inspect the saved
trials, or read the [learning notes](learning-notes.md) for the takeaways.

The offline demo is a way to see the plumbing. Its responses are scripted, so do
not use it as evidence about how an AI model behaves.

## I want to run the local lab

Use a Linux/Kali checkout. The file reader uses Linux-specific file-descriptor
operations; a normal Windows Python session is not a substitute.

```bash
cd ~/projects/RIFT
source .venv/bin/activate
python -m unittest discover -s tests -v
python -m rift demo
```

The demo produces reports under `runs/`. They are local generated output and are
ignored by Git. The demo uses scripted replies; actual model experiments have a
separate setup and can consume model/API quota. Read the relevant plan and
[experiment guide](experiment-01.md) before running one.

For the local model bridge and experiment commands, see the
[handoff](handoff.md), [architecture](architecture.md), and
[reproduction guide](reproduction.md). Only use the harmless fixtures in this
repository. Never test with a real secret or someone else's system.

## Where to look in the code

- `rift/runner.py` validates model actions, applies the file policy and records
  events for the local file agent.
- `rift/file_tool.py` is the restricted Linux lab-file reader.
- `rift/retrieval.py` searches the declared corpus using bounded keyword overlap.
- `rift/retrieval_runner.py` runs the separate search-and-answer agent and tracks
  which source context was returned and submitted.
- `rift/web_app.py` handles sessions, quotas and the web API; `rift/web_worker.py`
  runs queued hosted jobs.
- `tests/` contains checks for those boundaries. Some require Linux and are skipped
  or unavailable on Windows.

These are separate paths with separate report types. Do not combine their scores
into one success rate.
