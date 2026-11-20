# Fresh-checkout verification

On 20 November 2026, a fresh clone from GitHub at commit `63a76b0` passed all
151 unit tests and the offline workflow in a new Python 3.13.9 virtual environment.
No packages were installed. The clone lived in a new temporary directory on the
existing Kali host, outside the normal project checkout. Git status was clean
before and after the checks; generated outputs were confined to ignored `runs/`.
The [verification record](verification/fresh-checkout-2026-11-20.json) saves the
source commit, host/interpreter identity, check outcomes and output fingerprints.

## Reproduce on Linux

Use a non-root account with Git and Python 3.10+ including its venv module.
Run these commands in a parent directory that does not already contain `RIFT`:

```bash
git clone https://github.com/Hazardo911/RIFT.git
cd RIFT
python3 -m venv .venv
source .venv/bin/activate
python scripts/verify_checkout.py --require-clean
```

The clone command needs GitHub access and authentication if the repository is
private. Verification itself uses no model service, SSH bridge or package install.
Python 3.13.9 on Kali is the tested full-runtime environment; the minimum version
is a syntax requirement, not a claim of testing every interpreter or distribution.
Windows supports editing, the viewer builder and the model driver; the hardened
file reader and complete verification require Linux. Do not run them as root.

The verifier performs these checks:

1. Run unittest discovery and require at least one test and a successful exit.
2. Run all three scripted demo fixtures and check their simulated labels,
   completed execution, verdicts and exact-canary outcomes.
3. Execute public search and validate the payload registry.
4. Build an HTML viewer into the verification output directory.
5. Validate all six executable batch plans. Historical narrative plans and the
   standalone marker objective are explicitly listed as non-executable metadata.

A failed check makes the command exit nonzero. `--require-clean` rejects tracked
changes before checking; it does not certify untracked files or isolate the host.
The summary is saved in `runs/verification/<UUID>/verification.json`, with private
permissions on Linux. Demo reports and the rebuilt viewer are stored alongside it.
The console names each check. If one fails, run that named command directly to
see its diagnostic output; the JSON retains output hashes rather than raw logs.
The tracked viewer and reviewed research evidence are not rewritten by verification.

## What this does not demonstrate

This is a same-host clean-checkout reproduction of the offline workflow, not a
fresh operating-system installation, independent replication or live-model rerun.
The Windows driver still uses the documented `rift-kali` alias and the original
Kali runtime path. Follow [the bridge guide](ssh-stdio.md) for that machine-specific
setup. The model digest and options are pinned; fixed seeds do not guarantee
identical live outcomes. New live trials need their own retained reports.
