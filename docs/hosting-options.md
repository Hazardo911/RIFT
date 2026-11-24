# Hosting decision â€” 24 November 2026

RIFT is a Python service with SQLite for local use, optional PostgreSQL for
hosting, and a background job runner. The existing local website is not a publicly deployed service.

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

## Deploy from the prepared blueprint

1. Create free accounts at [Render](https://dashboard.render.com/) and
   [Neon](https://console.neon.tech/). Create a dedicated Neon project and copy its
   connection string privately, preserving `sslmode=require` (or stronger TLS).
   Direct and pooled connections are supported; locks are transaction-scoped.
2. In Render, create a Blueprint from your GitHub RIFT repository and its
   `render.yaml`. Review that the web service plan is **Free**. This blueprint
   creates no paid disk or Render database. Automatic redeploys are disabled.
3. Enter `RIFT_DATABASE_URL` from Neon and the existing server-side AI key into
   the requested secret fields. Do not send either value in chat or commit it.
4. Deploy. Render provides the public HTTPS URL. The container uses its assigned
   port, and `/healthz` checks database access without exposing configuration.
5. In the service environment settings, reveal `RIFT_BOOTSTRAP_ACCESS_CODE` and
   use that value as the RIFT website access code. This creates one operator
   account on the first startup. Keep the code private. Changing this environment
   variable later does not reset the account, and revoked accounts stay revoked.
6. Run one clean test, inspect the result, then redeploy and verify the same code
   and saved result still work. These hosted checks have not yet been performed.

Each additional tester should get a separate account. An operator can run
`python -m rift.web_app create-user NAME` locally with the hosted database URL
provided privately through the environment and the optional web dependencies
installed. Use a separate shell so local app configuration is not changed. The
command prints that person's access code once. Revoke with `revoke-user ID`.
Never distribute the operator code as a shared public login.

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

No hosting account has been connected, no paid resource has been created, and no
public URL has been issued. Account creation and the hosted checks above are
still required before inviting external users.
