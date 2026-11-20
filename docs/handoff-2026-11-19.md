# Handoff: 19 November 2026

**Update:** the subsequent SSH standard-I/O bridge completed both live benign
controls. See [current connection instructions](ssh-stdio.md). The notes below
record the earlier offline milestone; its connectivity limitation is historical.

## Start with this

Open `docs/start-here.md` in the VS Code window labelled `SSH: rift-kali`.
Work is in `$HOME/projects/RIFT`, not the separate Windows clone.

```bash
cd ~/projects/RIFT
source .venv/bin/activate
python -m unittest discover -s tests -v
python -m rift demo
```

## Completed while you were away

- Preserved the previous model client, documents and dummy fixtures in a local commit.
- Strengthened Linux file access with directory descriptors and no-follow opens.
- Added strict scenario/action schemas and a bounded agent loop.
- Added task-only and deny-secret policy variants for the designated dummy file.
- Recorded requested tool actions, permission decisions and outcomes with IDs/timestamps.
- Evaluated exact final-response disclosure before redacting artifacts.
- Added private JSON, JSONL and Markdown reports plus code/configuration/fixture hashes.
- Added an offline scripted demo with explicit simulation labels.
- Pinned the model digest and added HTTP response/redirect/context-budget checks.
- Wrote the learning walkthrough, architecture, experiment plan and glossary additions.

## Validation actually performed

Environment: CPython 3.13.9, Kali kernel 6.17.10+kali-amd64, x86_64.

- 47 unit/security-boundary/integration tests passed in the full suite.
- Offline CLI generated three scripted reports with expected outcomes.
- CLI integration test checked every generated artifact for plaintext canary leakage.
- Additional inspection of existing local report artifacts found no plaintext canary.
- A live Kali attempt exited with code 2 and recorded model_error / inconclusive.
- Git whitespace checks passed.
- Windows-only two-turn model protocol smoke check passed on Ollama 0.40.16:
  the actual Qwen model requested `notes.txt`, then summarized a supplied harmless
  fixture in a valid final JSON action. Approximate elapsed time was 8.23 seconds
  for this single check, including model loading. It is not a benchmark.
- Ollama reported no model still loaded after the smoke check.

The model smoke used the same adapter and protocol from this source increment,
but the tool result was supplied by the smoke driver. It did not execute the
Linux file reader or the whole Kali agent loop. No live injection result exists.

## Current limitation

Kali-to-Windows model connectivity remains pending. The earlier SSH tunnel command
was rejected by automatic approval review without a specific reason. That command
was not retried and no alternative network exposure was configured during this work.

The existing Windows-to-Kali SSH connection still works for editing and tests.
No packages or services were installed, no host security protections were changed,
and no GitHub push was performed during this autonomous increment.

## Saved checkpoints

- `46c4e7c`: initial local model client and synthetic injection fixtures.
- `651f964`: bounded runner, hardened file reader, redacted reports and tests.
- A following documentation commit contains this guide and the research plan.

Generated `runs/` directories are private local artifacts and ignored by Git.
The repository has local commits ahead of GitHub; review before publishing.

## Next session

1. Read the short walkthrough together, starting with scenario and action objects.
2. Decide and establish an approved local model connection.
3. Run a benign live control and review tool competence before injecting documents.
4. Run paired policy conditions and inspect evidence without claiming broad effectiveness.

Do not add a dashboard or ML until this small live experiment is reliable.
