# First model client

The client sends a small JSON request to Ollama and validates its reply.
It uses Python's standard library; no new packages are needed.
It cannot execute commands or call the file tool. The agent loop comes later.

Read rift/model_client.py from payload construction through response checks.
Request specifies the URL and JSON body. opener.open sends it; json.loads
converts the JSON reply into Python data. Exceptions distinguish an unavailable
model from a valid model answer. Raw responses and prompts are not logged.

Run from the Kali project directory:

    .venv/bin/python -m unittest discover -s tests -v

Tests substitute fake HTTP responses: they test client behaviour, not inference.
A live call will fail until Ollama is reachable on Kali's loopback port 11434.
The Windows model has passed a separate basic generation check. The attempted
SSH tunnel was rejected by automatic approval review and is NOT configured.
No network settings were changed for this client implementation.

2048 context tokens and 256 output tokens keep initial requests small.
The 6000-character input cap is NOT a tokenizer or guarantee of context fit.
Model context errors remain failures, never evidence of an attack outcome.
Temperature zero and a fixed seed improve repeatability but do not guarantee
identical output across versions or hardware. Pin model digest and runner version
in experiment records when the live experiment is introduced.

Exercise: locate keep_alive and explain why setting it to zero releases memory.
Next step: establish the approved local connection and test a live short request,
then add an explicit tool registry and a bounded agent loop incrementally.
