# Source download bundle

The bundle is a portable ZIP of committed RIFT source, reviewed research and
standalone HTML viewers. It contains no model weights, virtual environment,
local run output, Git credentials or `.git` history. It does not install services
or publish a GitHub release. The six-case walkthrough is explicitly scripted.

## Build from a checkout

With Python 3.10+ and Git, run on Windows or Linux:

```text
python scripts/package_release.py build
```

Commit tracked edits first. Untracked files are excluded. The output is
`runs/releases/RIFT-<commit>.zip` with a neighboring `.zip.sha256` file. Existing
artifacts are not overwritten; use `--output runs/another-release` to rebuild into
a new directory. ZIP entries use fixed timestamps and uncompressed canonical Git
bytes, so repeated builds of the same commit produce identical bytes.

Only reviewed top-level paths are eligible. Known environment/key paths and
symlinks are rejected. This is not a general secret scanner; review tracked
content before distributing it. Lab secret fixtures are deliberately synthetic.

## Verify before extraction

Using a trusted copy of the verification script:

```text
python scripts/package_release.py verify path/to/RIFT-<commit>.zip
```

The command checks archive paths, regular-file types, duplicate entries, bounded
size, exact manifest membership and every file hash. It prints the archive SHA-256
and source commit. Compare that hash with a checksum received through a trusted
channel. The manifest and checksum detect changed bytes; neither authenticates
a publisher if an attacker can replace them along with the archive.

## Use after extraction

Open `RIFT/START-HERE.md`. To view the demo, open `docs/boundary-demo.html`; to
inspect live research records, open `docs/comparison-dashboard.html`. Both are
standalone browser files and can be viewed on Windows without Kali or Ollama.

From the extracted `RIFT` folder on non-root Linux:

```bash
python3 -m unittest discover -s tests -v
python3 -m rift demo-boundaries
```

The tests need the Git executable for temporary packaging fixtures, but the
extracted folder needs no Git metadata. The demo needs only Python. No pip install
or model service is needed for these commands. `verify_checkout.py` intentionally
requires a Git checkout; it is not the command for an extracted bundle. Live model
runs have separate requirements documented in [model profiles](model-profiles.md).

The package builder is also checked by the offline checkout verifier and CI.
