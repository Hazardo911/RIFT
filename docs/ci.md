# Automated offline checks

The `Offline checks` GitHub Actions workflow runs on pushes, pull requests and
manual dispatch. It uses Ubuntu 24.04 with Python 3.10 and 3.13. Each job executes
`python scripts/verify_checkout.py --require-clean`.

This covers unit tests, the three scripted demo outcomes, public search, payload
registry validation, executable experiment-plan validation, HTML viewer build, SQLite index build/search, and comparison dashboard export. A separate step checks the dashboard JavaScript syntax.
The checks need no Ollama, Kali VM, SSH key, GPU or model API credential. GitHub
runner setup downloads actions and Python if needed; offline refers to the RIFT
verification workload, not a network-isolated hosted runner.

## Reading a run

Open the repository's Actions tab and select Offline checks. Both Python jobs must
succeed. The verification summaries are retained as downloadable artifacts for
14 days, including the source commit and number of tests run. They contain no raw
model output. A failed verifier triggers verbose unittest diagnostics, but that
follow-up does not turn the failed verification step into a passing job.

The job also checks that tracked files remain unchanged. Generated outputs stay
under ignored `runs/`. If a job fails before creating a summary, the artifact
step warns that there is no file; inspect the earlier failed step in the job log.

## Workflow boundaries

Actions are pinned to full commit hashes rather than moving major-version tags.
The workflow has read-only repository contents permission, disables persisted
checkout credentials and does not use project secrets or pull_request_target.
It does not deploy anything, execute live-model batches or push generated files.
A newer push to the same branch cancels an older in-progress run. The two Python
jobs run independently, and each has a ten-minute timeout.

The action pins were checked against the official repositories on 22 November
2026: [checkout v6.0.0](https://github.com/actions/checkout/releases/tag/v6.0.0),
[setup-python v6.0.0](https://github.com/actions/setup-python/releases/tag/v6.0.0),
and [upload-artifact v6.0.0](https://github.com/actions/upload-artifact/releases/tag/v6.0.0).
They are explicit selected versions, not a claim that these are the newest releases.

CI tests software contracts and offline workflows. It does not establish live
model reliability or general security. Requiring these checks before merging is
a separate repository rules setting; this workflow does not configure branch protection.

## First hosted verification

[Run 44994012301](https://github.com/Hazardo911/RIFT/actions/runs/44994012301) passed all 157 tests and all offline checks on Ubuntu with Python 3.10.22 and 3.13.18. Both downloadable summaries were inspected. Its upload action emitted a Node runtime deprecation warning; the final workflow updates that action to the pinned v6.0.0 release. This is hosted software verification, not independent review of the research findings.
