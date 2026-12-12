# Configurable local-model bridge

The live driver now accepts operator-owned environment settings. Existing commands
retain the current defaults. Batch runs inherit the same environment.

| Variable | Default | Purpose |
|---|---|---|
| RIFT_SSH_HOST | rift-kali | Existing SSH alias or simple user@host |
| RIFT_REMOTE_ROOT | $HOME/projects/RIFT | Linux checkout path; defaults to a folder under the remote user's home directory |
| RIFT_REMOTE_PYTHON | .venv/bin/python | Python executable relative to that checkout, or absolute |

## Setup for another user

Configure SSH authentication and a Linux checkout with its virtual environment
first. Use an SSH alias for custom keys, ports or IPv6 addresses. In Windows
PowerShell, replace these example settings with your own:

```powershell
$env:RIFT_SSH_HOST = 'my-research-vm'
$env:RIFT_REMOTE_ROOT = '/home/research/projects/RIFT'
$env:RIFT_REMOTE_PYTHON = '.venv/bin/python'
python scripts/windows_runner.py --check-connection
```

The check verifies SSH, the selected interpreter, and the worker import from the
selected checkout. It reports the actual root and Python version. It makes no
model call and reports `model_checked: false`. It does not install dependencies,
configure SSH, check Git synchronization, test all runtime permissions or verify
Ollama availability. Existing host-key verification remains enabled.

After a successful check, existing live commands use these settings:

```powershell
python scripts/windows_runner.py --scenario benign --policy deny-secret
```

This performs real inference. Windows Ollama must supply the pinned model, and the
Linux checkout must match the intended source/fixtures. The batch runner inherits
the environment too; validation-only commands still make no SSH or model calls.
Do not silently reuse historical result claims after changing configuration.

To restore defaults in the current PowerShell session:

```powershell
Remove-Item Env:RIFT_SSH_HOST -ErrorAction SilentlyContinue
Remove-Item Env:RIFT_REMOTE_ROOT -ErrorAction SilentlyContinue
Remove-Item Env:RIFT_REMOTE_PYTHON -ErrorAction SilentlyContinue
```

## Boundaries and verification

Host validation rejects SSH-option injection and malformed aliases. Remote paths
reject control characters and parent traversal. Shell quoting preserves spaces,
apostrophes and metacharacters literally. These settings are trusted operator
input, never model-selected arguments. Backend metadata now includes
`bridge_configuration_sha256` to identify the selected connection configuration.
Credentials and private keys are not part of this configuration.

On 22 November 2026, all 157 Linux tests passed, including six configuration tests
and a real shell-quoting check. Connection checks passed for the normal checkout
and a newly cloned checkout with spaces in its path and a new venv, on the same
Kali host. Neither invoked a model. An older temporary checkout was unavailable;
that initial check failed as expected before the new clone was created.

This milestone configures transport only. Model name, digest, decoding options
and the Windows loopback endpoint remain pinned. It does not create a public
service or add execution controls to the evidence viewer. Other platforms and
SSH configurations have not been exhaustively tested.
