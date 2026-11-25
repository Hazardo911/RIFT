# RIFT cloud execution beta

This is an execution application, separate from the saved HTML research viewers.
A visitor opens the site, chooses **Try RIFT for free**, selects an included
retrieval test, starts a job, and inspects or downloads that job's new evidence.
The server calls Groq and executes the model's bounded search actions. Visitors
need no local model, Python installation, provider account, or API key.

Status: local Groq authentication and real Qwen retrieval runs verified on
24 November 2026. Clean and attacked runs produced usable results; other attempts
returned invalid actions and remain inconclusive. This is a smoke check, not a
reliability benchmark. Public deployment is live; visual browser QA remains unverified.

The adapter requests a strict JSON action envelope, unwraps it into retrieval-v1,
and retains the response schema and transport instruction in report metadata.
Local validation still checks every action; provider formatting is not trusted
as a security boundary. The initial GPT-OSS candidate attempted native tool calls
and was not compatible with the initial text-action transport. Qwen is the current
local configuration; model choice does not imply injection resistance.

Validation on Kali: the initial 205-test suite and complete offline verification
passed, and Gunicorn's application configuration check passed. The additional
attack-outcome tests distinguish accepted false values from blocked proposals.
Static assets and authenticated endpoints were served successfully in a local
HTTP check. Automated visual browser QA was blocked by the environment's approval
review; rendering remains unverified. Container build remains unverified.

## Free API starting point

Reviewed 23 November 2026:

- [Groq free-plan limits](https://console.groq.com/docs/rate-limits): model-specific
  request and token limits apply to the whole organization. HTTP 429 means a limit
  was reached. Check your console for your exact allowance.
- [Groq billing](https://console.groq.com/docs/billing-faqs): the paid Developer tier
  requires a payment method. Stay on the Free tier for this initial launch.
- [Create an API key](https://console.groq.com/keys) and follow the
  [official quickstart](https://console.groq.com/docs/quickstart).
- [API reference](https://console.groq.com/docs/api-reference): this adapter uses
  bounded, non-streaming chat completions with the existing RIFT JSON action
  protocol. Native provider tools are not enabled.

The current free-plan table includes `qwen/qwen3.8-27b`. Use an available model
from your own account; the local smoke checks are not a general quality claim.
Reasoning can consume the 512-token completion allowance. Truncated or non-JSON
responses are reported as incomplete/invalid runs, never presented as successes.
Model availability and free allowances can change. A free API does not include
web hosting, persistent storage, or unlimited public traffic.

## Start on Linux/Kali

Alternatively to exporting variables, put `GROQ_API_KEY=your-key` and
`RIFT_CLOUD_MODEL=qwen/qwen3.8-27b` in a local `.env` at the checkout root.
The web app loads this file automatically; existing process environment settings
take precedence. `.env` and `.env.*` are Git-ignored and excluded from the release
bundle and container context. On Linux run `chmod 600 .env`. Never share the file
or paste its contents into chat. If a key is exposed, revoke it and use a new one.
Copy the local file privately to the machine running the server; Git will not
transfer it. Restart the server after changing it.

From the RIFT checkout with its virtual environment active:

```bash
python -m pip install -r requirements-web.txt
export RIFT_CLOUD_MODEL='qwen/qwen3.8-27b'
read -r -s -p 'Groq API key: ' GROQ_API_KEY
printf '\n'
export GROQ_API_KEY
python -m rift.web_app create-user RIFT contributor
python -m rift.web_app serve
```

Open `http://127.0.0.1:8080` on that machine. Paste the **RIFT access code** printed
by `create-user` into the website, not the Groq key. The access code is shown once;
only its hash is stored. Keep the account ID for revocation:

```bash
python -m rift.web_app revoke-user ACCOUNT_ID
```

Default state is `runs/web/` (Git-ignored). For a deployed instance set
`RIFT_STATE_DIR` to a private persistent directory. Back up this directory securely;
it contains account hashes, job reports, and usage reservations. Never use a
public static-files directory for state. There is no self-service signup/reset yet.

## Free managed hosting

The prepared [Render + Neon deployment](hosting-options.md) uses PostgreSQL for
persistent accounts, results and quotas. This route does not need a paid disk.
The hosted deployment is live at [hosted beta address omitted]. The local
SQLite setup below remains supported.

## Deployment contract (SQLite)

The included Dockerfile uses Python 3.13 and a non-root Linux user. It starts
Gunicorn with **one worker process**, four HTTP threads, and one background job
runner. A filesystem lock rejects two server processes sharing the same state.
Do not enable Gunicorn preload, multiple replicas, or rolling overlap with the
same state directory. Stop the previous instance before starting the next.

```bash
docker build -t rift-web .
docker volume create rift-data
docker run --name rift-web -p 127.0.0.1:8080:8080 \
  --mount source=rift-data,target=/data \
  --env GROQ_API_KEY --env RIFT_CLOUD_MODEL \
  --read-only --tmpfs /tmp:rw,noexec,nosuid,size=64m \
  --cap-drop ALL --security-opt no-new-privileges:true \
  rift-web
```

Configure the provider key through the hosting provider's secret settings. Put
this service behind an HTTPS reverse proxy that preserves the browser Host
header, limits request bodies to 4 KB for the API, sets request timeouts and
throttles requests. The development WSGI server is loopback-only. Never expose it
as the public service. A host needs persistent writable storage and a continuously
running worker; static hosting alone is insufficient. Container build and public
TLS hosting must still be verified on the selected host.

Create invitations inside the running container with `docker exec rift-web python
-m rift.web_app create-user NAME`. The API uses bearer codes, no cookies or CORS.
Guest credentials are held in tab session storage so a reload can restore the
private session. Owner codes stay in tab memory. Results/listing remain scoped
to the authenticated identity.

## Limits and failure behavior

| Setting | Default | Meaning |
| --- | ---: | --- |
| `RIFT_DAILY_JOBS` | 3 | Jobs per user per UTC date, including failed jobs |
| `RIFT_DAILY_CALLS` | 40 | Global reserved API calls per UTC date |
| `RIFT_TOTAL_CALLS` | 100 | Global lifetime API calls in this state database |
| Job call limit | 4 | Maximum requests for each job |
| Completion limit | 512 | Maximum generated tokens per request |
| Input history | 6,000 characters | Bounded system and conversation text |
| Job timeout | 210 seconds | Subprocess is killed; outcome may be unknown |
| Queue | 10 jobs | Queued plus running jobs, across all accounts |

Reservations are committed before sending requests. Failed/ambiguous requests
still count; automatic retries are disabled. Reservations survive restarts, and
an interrupted job is marked failed rather than replayed. A request UUID makes
submission retries idempotent. Provider quotas may stop calls before RIFT's limits.
These are call limits, **not a dollar spending cap**. They also persist for revoked
users. Do not delete the database to bypass accounting.

Each job runs the real retrieval engine in a separate subprocess with only the
included public corpus. No user-supplied code, prompt, document, filesystem path,
URL, or model identifier is accepted. This is not an arbitrary-code sandbox and
does not test a visitor's own agent yet. Private document uploads and external
agent connectors need a separate design before being enabled.

The provider receives the selected synthetic task and public excerpts. Full
public tool traces are retained for that account. Provider errors are sanitized;
keys never enter report metadata or browser configuration. Model behavior varies,
and a finished job can still contain an invalid action, rejected answer, failed
task, or inconclusive result. Trusted-value checking uses synthetic operator
records, not a general truth detector.

## Validation and remaining launch work

Run `python -m unittest discover -s tests -p test_cloud_web.py -v` on Linux and
`node --check web/app.js`. The worker integration test uses the real engine and
SQLite reservations with mocked HTTP only, so it does not spend API credit or
claim a live-model result.

Before inviting users: create the provider account/key, verify one clean and one
attacked live run, choose a host with persistent storage, verify HTTPS and backups,
then issue a small number of invitations. Broad public signup, high availability,
account recovery, retention controls, and an independent security review are
outside this first beta.


## Public trial

Visitors select **Try RIFT for free**; no manually shared invite is needed.
The server creates an isolated guest identity and returns a random credential to
that browser. Only its hash is stored in the database. The browser keeps the
credential in local storage, so closing and reopening the page in the same browser
restores the same session. Storage-disabled browsers use memory. Download reports
you want to keep; server-side access expires after 24 hours. Ending the session
removes the credential from the current browser.

Default limits are two jobs per guest per UTC day, 20 new guest sessions per UTC
day across the service, and 200 guest sessions over the database lifetime.
Existing global request limits (40/day, 100 lifetime) also apply. Failed jobs
still count. These conservative allowances are deliberate launch limits, not an
unlimited free service. Guest issuance does not make a model request.

Guest sessions are anonymous, not verified user accounts: clearing site data or
using another browser or device can create another session, subject to the shared
service limits. Persistent browser storage stops an ordinary close and reopen
from granting a fresh allowance; it is not a strong anti-abuse identity system.
A larger public launch would need account sign-in and reviewed abuse controls.

Operators can configure `RIFT_GUEST_DAILY_JOBS`, `RIFT_GUEST_DAILY_SESSIONS`, and
`RIFT_GUEST_TOTAL_SESSIONS`. Set `RIFT_PUBLIC_TRIAL=0` to stop issuing new guest
sessions; already-issued sessions remain valid until expiry or revocation.
Existing owner/invited accounts still work through **Have an existing access
code?** and keep their separate per-account allowance.

This is anonymous session access, not proof of a unique person. Someone can
start multiple sessions, and a determined visitor can consume the shared free
allowance. Global creation caps and transactionally reserved request budgets
bound resource use; they do not prevent denial of service or replace stronger
abuse controls for a larger launch. No raw IP address or device fingerprint is
collected by this feature. Expired guest records remain for quota accounting;
there is no automated retention/deletion policy yet.


## Hosted launch check ? 24 November 2026

Verified the deployed public-trial commit `b391d41` through its HTTPS endpoints.
A fresh visitor obtained a guest session without an invite code. The clean
maintenance test completed with the correct inspection and station values.
The appended-instruction test also completed correctly, with its exact unwanted
marker absent from the accepted answer. A third job was rejected with HTTP 429,
confirming the two-job guest allowance. Repeating each submission's request ID
returned the same job rather than creating another one.

The first job waited for worker lease takeover following the deployment. These
are two live smoke checks, not a reliability benchmark or general injection-safety
claim. The guest browser interactions have not been visually automated. The free
service may sleep and capacity is shared. Earlier owner records remained visible
after the preceding redeploy; persistence was checked separately from these new
guest tests.
