# Hosting decision Ã¢â‚¬â€ 24 November 2026

RIFT is a Python service with SQLite for local use, PostgreSQL for hosted
accounts and job records, and a background job runner. The hosted beta address is
shared separately and is intentionally omitted from this repository.

## Free managed hosting route

The recommended route for a small free beta is **Render for the web service and
Neon for PostgreSQL storage**. This requires two accounts. The PostgreSQL adapter and deployment blueprint are
implemented and have been tested against a disposable local database. Do not deploy the current SQLite configuration on a
free Render instance: restarts can erase accounts, reports, and usage limits.

[Render free services](https://render.com/docs/free) cannot attach persistent
disks and sleep after inactivity. [Neon's free plan](https://neon.com/docs/introduction/plans)
provides persistent PostgreSQL with usage allowances and scale-to-zero behavior.
Both services have limits; this is a small beta route, not an unlimited or
high-availability hosting promise. Recheck each signup screen before enabling
billing. The current Render free PostgreSQL offering is not a substitute for a
durable long-term database because its free instances expire.

PostgreSQL transactions now protect account ownership, idempotent submissions and
usage limits. A 240-second database lease coordinates workers across overlapping
deployments. Expired workers cannot reserve another request or publish a late
result. Interrupted running jobs fail conservatively; queued jobs remain queued.
Takeover can take up to four minutes. No interrupted job is automatically replayed.
Provider requests already in flight cannot be undone by lease expiry.

The database must be dedicated to RIFT. A database URL configured with
`RIFT_REQUIRE_DATABASE=1` must require TLS; missing configuration fails closed
instead of silently using disposable local storage. Keep credentials in host
secrets. The local SQLite database is not automatically migrated or uploaded.

## Current deployment and updates

The Render service uses the repository's `render.yaml` and Dockerfile. It is on
the Free plan, connects to a dedicated Neon PostgreSQL database over TLS, and
has automatic deployment disabled. The hosted checks on 24 November 2026
confirmed the clean and injected guest scenarios, the two-test guest allowance,
and persistence of existing owner data after redeployment. See the
[hosted test record](cloud-web.md).

After a code change is pushed to `main`, open the RIFT service in Render and use
**Manual Deploy â†’ Deploy latest commit**. Check the deploy logs, then open
`/healthz` and the public site. The health endpoint checks the app and database;
it does not run an AI test. A clean guest flow and actual test are separate
checks.

Keep the Neon URL, AI provider key, and operator access code in Render's secret
environment settings. Never put them in GitHub or share them in a public issue.
The operator code is created on first startup and changing the environment
variable later does not reset an existing account. Public visitors can use the
anonymous guest trial; issue private access codes only to people who need an
operator account.

Free hosting can sleep, and database/model usage allowances can run out. The
worker polls every five seconds while the application is awake; that activity
uses database compute. Do not add artificial keep-alive traffic. Check both
services' usage dashboards before expanding the invitation list. Back up hosted
data separately; the current beta has no scheduled backup job.

## Server route

[Oracle Always Free](https://www.oracle.com/cloud/free/) includes eligible compute
and storage, so it can retain the existing SQLite design. Its
[FAQ](https://www.oracle.com/cloud/free/faq/) describes card verification and
capacity restrictions. Availability is not guaranteed. This route also needs
server maintenance, firewall configuration, HTTPS, and backups. Paid resources or
trial-only allowances must not be selected as though they were Always Free.

## Other options reviewed

- [Render disks](https://render.com/docs/disks) require a paid service.
- [Koyeb volumes](https://www.koyeb.com/docs/reference/volumes) cannot attach to a
  free instance, so it has the same local-database problem.
- [Hugging Face compute Spaces](https://huggingface.co/docs/huggingface_hub/guides/manage-spaces)
  currently require a subscription for CPU Basic compute; static hosting does not
  run this Python application.

## Deployment preparation completed

`python -m rift.web_server` runs one Gunicorn worker and reads the hosting `PORT`
variable (default 8080). The container uses this entry point. `GET /healthz`
checks the web process and database connection without authentication, revealing
only `ok` or `unavailable`. It does not call the model or assert that the provider
account is ready. Hosts should preserve the external Host header and terminate
HTTPS in front of the application.

The live service is a small public beta, not a high-availability deployment. It
can sleep between visits, shared free allowances can run out, and scheduled
backups and independent production security review are not in place.

