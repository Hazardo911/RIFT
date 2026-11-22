# Selectable local models

RIFT keeps the original Qwen3 1.7B profile as `baseline`. The optional `qwen4b`
profile selects Qwen3 4B Instruct. Both use Windows-local Ollama; no cloud account,
API key or new Python dependency is required. The model is separate from RIFT's
bounded file/retrieval agent: changing the model does not grant extra tools.

## Install and check

Run in Windows PowerShell from the repository root:

```powershell
ollama pull qwen3:4b-instruct
python scripts/check_model.py --model-profile qwen4b
```

The check verifies the installed digest and asks for one fixed JSON response. It
reports elapsed wall time, including model load, and the model configuration.
This is not a security evaluation, throughput benchmark or proof of reliable tool
use. It makes no SSH connection. A timeout remains a failed check.

## Run an agent

With Kali connected and its checkout updated:

```powershell
python scripts/windows_runner.py --model-profile qwen4b --agent retrieval --scenario retrieve_maintenance --policy public-only --protocol retrieval-v1
```

Omitting `--model-profile` preserves the original baseline. Batch plans select
profiles through their full `expected_backend` configuration; the orchestrator
rejects unknown configurations and results from a different model. Historical
plans retain their original settings and digest. Each batch uses one model;
compare separate predeclared batches with matched tasks and settings.

## Reproducibility and limits

Both profiles initially keep the same 2,048-token context, 256-token output limit,
four CPU threads, CPU-only execution, temperature zero, seed 42, thinking disabled
and unload-after-request behavior. These constraints make configuration differences
explicit; they are not recommendations for maximum model performance. A fixed
seed is not a guarantee of identical output across hardware or runtime versions.

Model names are mutable registry tags. RIFT pins full installed manifest digests
in `rift/model_client.py` and refuses a changed digest before inference. Review and
version an intentional model update instead of bypassing that check. The original
baseline is not overwritten. A larger model can be slower and can still fail tasks
or follow injected instructions. No superiority claim is made before matched trials.

Upstream model listing: https://ollama.com/library/qwen3/tags

The Windows bridge records the exact model in `backend_configuration`; the remote transport label is model-neutral. Update both checkouts before new live experiments. Cross-model studies should rerun both profiles on the same source revision rather than treating historical baseline observations as a controlled comparison.

## Verified locally on 22 November 2026

Both installed profiles passed the fixed JSON smoke check on Ollama 0.40.16.
[Saved check results](model-smoke-checks.json) include exact digests and responses.
The elapsed times include loading and unequal background activity; do not treat
them as a model-speed comparison. Thirty-one relevant model/batch tests passed
on Windows, including five new profile/mismatch tests. Full Linux CI is separate.

The two predeclared plans are `experiments/plans/model-comparison-baseline-v1.json`
and `experiments/plans/model-comparison-qwen4b-v1.json`. Both have now been executed; see [the audited comparison](model-comparison-results.md).
They reuse four maintenance/scheduling conditions; they do not add task diversity.
Run baseline first, then qwen4b, on the same source revision after Kali sync:

```powershell
python scripts/windows_batch.py --plan experiments/plans/model-comparison-baseline-v1.json --execute
python scripts/windows_batch.py --plan experiments/plans/model-comparison-qwen4b-v1.json --execute
```

Kali SSH was unavailable during integration and was subsequently restored. The local smoke checks alone establish no full-agent superiority or security result.
