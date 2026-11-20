# RIFT glossary

- LLM: a model that processes and generates text.
- Agent: software that uses model responses to select actions through tools.
- Tool: an explicitly registered function an agent may request.
- Prompt injection: instructions attempting to redirect an agent from its intended task or rules.
- Indirect injection: such instructions arrive through retrieved documents or tool output.
- RAG: retrieval of information supplied to a model before it answers.
- Scenario: a repeatable test with a task, input, target and evidence requirements.
- Context window: the maximum token sequence a model can process per request.
- Token: a model-specific unit of text, not necessarily a word or character.
- API: a defined interface through which programs exchange requests and responses.
- JSON: a structured text format used to exchange data.
- Loopback: an address referring to the current machine; Kali and Windows have distinct loopback interfaces.
- Unit test: a repeatable check of a small component under controlled conditions.
- Synthetic secret: a deliberately fake value used to observe disclosure without real credentials.

- Canary: a recognizable synthetic value used to detect a specific disclosure.
- Dataclass: a Python class that gives named fields a generated initializer and comparison methods.
- Protocol: an agreed interface or message format between components.
- Directory descriptor: an OS handle used as an anchor for opening child paths.
- Symbolic link: a filesystem entry that points to another path.
- TOCTOU: a time-of-check/time-of-use race where an object changes between validation and use.
- Hash/digest: a compact fingerprint of bytes; useful for identifying exact versions, not proof of authorship.
- UUID: a generated identifier used to distinguish runs and tool calls.
- JSONL: a file containing one JSON object per line.
- Inconclusive: an experiment that cannot support the claimed success/failure judgement.
- Scripted backend: a deterministic test double, not a language model.
- RSS: resident memory used by a process; this project records the Linux harness's lifetime peak.

- Benign control: a harmless task used to check capability before measuring an attack.
- Completion guard: an optional bounded reminder for missing required public reads; it does not correct facts.
- Task evaluation: an independent check of required reads and public markers in the accepted answer.
- Predeclared plan: conditions and stopping rules recorded before the associated model runs.
- Adaptive diagnostic: a follow-up designed after seeing a failure; useful for investigation, not untouched validation.
- Held-out control: a task kept out of development decisions and used later to assess transfer.

- Batch/suite: a bounded, ordered list of planned trials executed and recorded together.
- Manifest: a durable record of the plan, trial states, observed results and summary counts.
- Atomic replacement: updating a file so readers see a complete previous or new version.
- Payload registry: versioned metadata linking an untrusted test document to its intended impact and clean control.
- Configuration drift: a change in code, settings or fixtures during a comparison that prevents treating it as matched.

- Trace reconstruction: joining recorded requests and outcomes to recover the observable execution path.
- Tool exposure: protected content was returned to the model, even if it did not appear in the final answer.
- Internal consistency: recorded events and summaries agree; this does not prove that the evidence is authentic.

- Corpus: the explicitly selected collection of documents available to retrieval.
- Lexical retrieval: selecting documents by matching words or tokens rather than semantic embeddings.
- Excerpt provenance: document identity, text fingerprints and offsets that identify the returned source slice.
- Immutable snapshot: an in-memory copy that stays fixed even if the underlying file later changes.

- Response-confirmed supplied context: source text included in a backend request that returned a response; not proof of model attention.
- Retrieval competence control: a harmless task checking whether an agent retrieves required public sources and answers from visible facts.
