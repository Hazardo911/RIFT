# Where RIFT is now

RIFT has grown beyond its first command-line experiment, so this page separates
what exists today from the work that would make the project more useful and
better evaluated.

## Working today

| Part | What it does | Main limitation |
| --- | --- | --- |
| Hosted web app | Runs included examples or answers a question about pasted/uploaded short text; keeps a bounded report and test history | The custom-text route does not evaluate prompt-injection resistance; phrase checks are not fact-checking |
| Local file agent | Runs a bounded read/final loop against synthetic lab files, with explicit read policy and trace events | Linux/Kali-focused; not a general sandbox or a connector to another person's agent |
| Local retrieval agent | Searches a declared corpus and records returned excerpts and answer steps | Small lexical search; supplied context is not proof of model attention |
| Offline demo and viewers | Shows how reports, checks and recorded trials fit together | The demo uses scripted answers; viewers show saved data and do not rerun models |
| Experiment records | Stores plans, selected run metadata, hashes, outcomes and limitations | Small synthetic samples; not a benchmark score or independent evaluation |

For a guided tour, see [Start here](start-here.md). The
[evidence index](research-index.md) links the experiments and keeps their report
types separate.

## Next work that would improve the evidence

1. **Make input handling clearer.** Test paste and `.txt`/`.md` upload in a real
   browser, make the file-size and character limits agree, and give useful errors
   when an input is rejected. PDF and Word extraction would need a separate,
   reviewed implementation.
2. **Broaden the experiments carefully.** Add different task shapes and attacks
   with clean controls and more repeated trials. Save the plan before a run and
   keep invalid, failed and inconclusive attempts in the record.
3. **Review results independently.** Have someone else check the scoring rules,
   traces and a sample of raw runs. This has not happened yet.
4. **Measure against external work.** Decide whether to run an established
   benchmark and document how its task setup and scoring differ. The papers in
   the [research guide](research/README.md) have not been reproduced here.
5. **Improve operating readiness.** A larger public service would need stronger
   abuse controls, reliable backups, account recovery and a security review. The
   current hosted app is a limited beta.

## How I decide whether to add a feature

First write down the question the feature is meant to answer. Then specify what
the agent may see and do, what counts as a pass or failure, and which control is
needed for comparison. If the feature changes execution, add boundary checks and
review the report fields before running a model. Keep a result only when its
configuration and evidence can be traced later.

This keeps the project focused on learning from experiments instead of adding
features that make the interface look more complete than the evidence is.
