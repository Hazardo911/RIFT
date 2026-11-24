# Hosting decision — 24 November 2026

RIFT is currently a Python service with a durable SQLite database and a background
job runner. The existing local website is not a publicly deployed service.

## Free managed hosting route

The recommended route for a small free beta is **Render for the web service and
Neon for PostgreSQL storage**. This requires two accounts and a storage adapter
that is not implemented yet. Do not deploy the current SQLite configuration on a
free Render instance: restarts can erase accounts, reports, and usage limits.

[Render free services](https://render.com/docs/free) cannot attach persistent
disks and sleep after inactivity. [Neon's free plan](https://neon.com/docs/introduction/plans)
provides persistent PostgreSQL with usage allowances and scale-to-zero behavior.
Both services have limits; this is a small beta route, not an unlimited or
high-availability hosting promise. Recheck each signup screen before enabling
billing. The current Render free PostgreSQL offering is not a substitute for a
durable long-term database because its free instances expire.

Before using this route, implement and verify PostgreSQL transactions for account
ownership, idempotent job submissions and call reservations. Worker coordination
must tolerate overlapping deployments and interrupted jobs without replaying
potentially billable calls. Keep connection credentials in host secrets, not Git.
Provide a safe invitation bootstrap because free services may not provide a shell.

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
public URL has been issued. Account selection and the persistence work above are
required before deploying the managed free route.
