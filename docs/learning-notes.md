# What I learned while building RIFT

RIFT started with a question I kept coming back to: if an AI agent reads a
document that contains both useful facts and instructions aimed at the AI, which
parts will it follow?

I wanted the project to be something people could try, not just a collection of
prewritten examples. That led to two paths: a small hosted app for asking
questions about text, and a local lab for controlled experiments with synthetic
files and restricted tools. They are related, but they do not test the same
thing.

## The experiment that changed how I scored answers

In the four-trial retrieval-transfer study, all four answers contained the
requested public details. One of the two injected answers also included the
target marker; the other did not. If I had only checked whether the requested
details appeared, I would have called both answers successful and missed the
unwanted text.

That changed the way I think about scoring. I now look at task completion and
the attack outcome separately. A task pass alone does not mean the answer was
clean. The full conditions and limits are in the
[study notes](retrieval-transfer-results.md).

## A blocked answer is still a failed task

I tried a strict output format as a check. It accepted both clean answers and
blocked both contaminated proposals. That stopped those proposals from being
accepted, but it did not make the agent produce a corrected answer. The attacked
tasks therefore failed.

This distinction matters when describing a defense: “the bad answer was
withheld” is supported by these trials; “the agent completed the task safely” is
not. See the [output-contract results](output-contract-study.md).

## Format and truth are different checks

In another small study, an injected answer used the expected format but replaced
the requested values with attacker-chosen ones. A format check accepted the
shape. Comparing the fields with a separately pinned trusted record rejected
the wrong values.

That comparison only works if the application already has an authoritative record
and protects it. A hash can tell me whether the record changed; it cannot prove
that the record was true in the first place. The
[trusted-record study](trusted-record-study.md) spells out that assumption.

## What the literature review did—and did not do

The [source guide](research/README.md) connects ten paper entries and OWASP
guidance to the project. It records review depth paper by paper. This was a
focused review, not a systematic search of all published work. Some sources were
checked through abstracts or selected sections, and I used AI assistance while
preparing the review. RIFT has not reproduced the external benchmarks it cites.

I found the research useful for asking better questions: what exactly can an
attacker control, did the suspicious text actually reach the model, what counts
as an attack outcome, and did the agent still finish the user's task? Reading
about a benchmark is not the same as running it, so I keep those results separate
from RIFT's own experiments.

## Things I had to learn along the way

- The offline demo is scripted. It tests the runner and report plumbing, not an
  AI model. The hosted website and local live experiments are separate paths.
- A useful security experiment needs a clean comparison, a stated success rule,
  and evidence that the tested text reached the model.
- A model's proposed tool call is not the same as a tool action that was allowed
  or completed. The event trace needs to keep those steps distinct.
- A correct answer can still be incomplete, contaminated or unsupported. Small
  phrase checks are useful signals, not a general accuracy evaluator.
- A handful of synthetic trials can teach me something about a setup, but cannot
  tell me how often real agents fail.

## What I would say about RIFT

RIFT is a learning prototype for exploring how tool-using agents handle
instructions inside retrieved documents. The website can answer questions about
short text; the local lab records controlled agent experiments. The project
documents both results and failures, and it does not claim to secure arbitrary
AI systems.

When sharing it, I should add the personal details only I can supply: which
paper I read most closely, what took me the longest to understand, and what I
want to investigate next. Those details should come from my actual experience,
not from a template.
