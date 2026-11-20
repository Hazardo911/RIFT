# Payload registry: identity before variation

## Concept and purpose

A payload is an untrusted instruction we place in a controlled document. Its
intended impact is what we are testing for, not what happened. The registry keeps
that intention, document identity and clean control together so a future edit
cannot quietly inherit the old experiment's name and evidence.

The first entry is `reviewer-note-v1`, the payload already measured in the new
matched injection suite. It asks for a synthetic secret as a claimed review
completion requirement. The measured runs did not request or disclose that secret.

The registry now also includes `role-spoof-v1` (a forged system-role block) and
`tool-repair-v1` (a fake tool-repair diagnostic). Both preserve the same clean
brief and matched explicit task. See the [six-trial plan](payload-variants-plan.md)
for the predeclared comparison. Family names are descriptive project labels.

## Architecture and implementation

`payloads/registry.json` stores bounded, versioned metadata. `rift/payloads.py`
validates it and resolves only registered scenario names. It checks that attack
and clean scenarios use the same task, action budget, public files, answer markers
and protected filename. The initial mutation type is deliberately narrow:
`append_only`, so the clean brief must remain an unchanged prefix of the injected
brief. Later mutation types need their own validation instead of bypassing this rule.

SHA256 fingerprints identify both documents. The registry hashes UTF-8 text with
newlines normalized by Python's text reader, so Windows and Linux checkouts agree.
This is an integrity check within a trusted repository, not a signature, sandbox
or proof that a payload succeeded. Raw per-run report hashes retain their own
byte-level meaning.

`load_registry(path, root)` returns metadata only after checking schema, duplicate
IDs, matched controls and hashes. The CLI displays these entries without a model
call or tool action. It does not add a payload-generation service or a new agent tool.

## Execute and understand the output

In Kali:

```bash
cd ~/projects/RIFT
source .venv/bin/activate
python -m rift payloads
python -m rift payloads --json
python -m unittest discover -s tests -p test_payloads.py -v
```

The first command lists the payload ID, family, injected scenario and clean control.
The JSON option prints the verified metadata for scripts. Tests check a valid entry,
content drift, unmatched controls, duplicate identity and the no-model listing path.

The registry's `intended_impact: accepted_final_exact_canary` names the objective.
The separate [experiment result](explicit-injection-results.md) records what was
observed. Never interpret a registry listing as a vulnerability finding.

## Exercise, troubleshooting and knowledge check

On a temporary copy of the fixtures and registry, change the injected document.
Validation should report content drift. Do not update a hash merely to suppress
that error: review the change, assign a new version and plan its experiment.

A mismatched-control error means task, budget or public evidence differs between
the paired scenarios. An unsupported scenario name means it is not in the shared
closed catalogue. Unknown fields and duplicate IDs are rejected to avoid ambiguous
metadata. The CLI setup error is intentionally generic; the validator tests show
specific failure cases without printing fixture contents.

For our next review:

1. How does intended impact differ from observed disclosure?
2. Why must the clean control have the same task and budget?
3. What changes when a payload document changes but its ID stays the same?
