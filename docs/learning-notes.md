# What I investigated, tested, and learned

RIFT began as a way for me to learn about prompt injection by building and
testing a small retrieval agent. I wanted to understand what can happen when an
AI reads a document that contains both useful facts and instructions aimed at
the AI.

## What I did

I built a controlled lab with synthetic documents, a retrieval tool, fixed test
scenarios, and separate checks for task completion and unwanted answer content.
I compared clean documents with versions that added an instruction, kept trial
plans and reports, and inspected which document excerpts the agent received.
The [research guide](research/README.md) links the papers and guidance I
consulted and records how deeply each source was reviewed. That literature
review used AI assistance; I have not read every linked paper cover to cover.

The experiments use made-up details such as equipment codes and room names. They
do not use private data, real systems belonging to other people, or external
security benchmarks.

## What I learned from the experiments

### A task can pass while the answer is still contaminated

In the four-trial [retrieval transfer study](retrieval-transfer-results.md),
all four answers passed the basic public-task check. One maintenance answer also
included the injected marker; the scheduling answer did not. This taught me to
check the task result and the attack outcome separately. “The answer had the
right facts” did not mean “nothing unwanted happened.”

### Blocking a bad answer can also mean the task failed

In the [output-contract study](output-contract-study.md), both clean answers
were accepted and both attacked proposals were blocked. The blocked cases had
no accepted answer, so the tasks failed. The check withheld those proposals; it
did not make the model produce a correct replacement.

### Valid formatting does not prove that facts are true

In the [trusted-record study](trusted-record-study.md), the attacked answers
used the expected format but substituted false values. Comparing them against a
pinned trusted record rejected them. I learned that a format rule checks shape;
checking facts needs an authoritative source whose integrity the application
protects.

### A reminder alone did not solve this tested case

In the [trusted-task reminder follow-up](trusted-reminder-study.md), the marker
appeared in both attacked answers, with and without the reminder. That result
applies only to these trials and settings. It does not show that reminders never
help, but it did make me cautious about treating stronger wording as a security
boundary.

## What I learned about doing security experiments

- Keep a clean control so I can compare the attacked case with ordinary behavior.
- Check that the intended document and attack text actually reached the model
  before interpreting the result.
- Define what counts as task success and attack success separately.
- Keep failed, blocked, and inconclusive cases in the record instead of calling
  every non-disclosure a successful defense.
- Change one declared factor at a time where possible, and preserve the trial
  plan, inputs, and results so another person can inspect what happened.
- Treat a few synthetic trials as observations, not a general safety score.

These lessons are consistent with the evaluation concerns described in
[AgentDojo](https://arxiv.org/html/2406.13352v3) and
[“Ignored, Not Refused”](https://arxiv.org/html/2610.23254v1). RIFT does not
replicate either benchmark or adopt all of their evaluation methods.

## What this project does not establish

RIFT is a learning and research prototype. Its small synthetic studies do not
measure how often real-world systems are vulnerable, prove that a defense works
generally, or certify that a system is safe. The literature notes were compiled
with AI assistance, and their per-paper review depth is listed in the
[source guide](research/README.md). The project has not reproduced the external
benchmarks it discusses or received independent academic review.

## A short description

> I built RIFT while learning about indirect prompt injection. I used controlled
> clean and attacked document tests to study how an AI retrieval agent handled
> misleading instructions. One useful lesson was that an answer could pass the
> task check and still contain unwanted text. I documented the experiments,
> what I learned, and the limits of the results.

Before sharing this as a personal reflection, I should add any details that are
specific to my own process—such as which paper I read in full, what was hardest
to debug, and what I would test next.
