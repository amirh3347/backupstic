<div align="center">

<img src="frontend/static/favicon.svg" width="72" height="72" alt="Backupstic logo">

# Backupstic

**Self-hosted restic backup dashboard for PostgreSQL, MongoDB, Redis and remote files — with backups that are test-restored, not just stored.**

[![CI](https://github.com/amirh3347/backupstic/actions/workflows/ci.yml/badge.svg)](https://github.com/amirh3347/backupstic/actions/workflows/ci.yml)
[![License: MIT](https://img.shields.io/badge/license-MIT-blue.svg)](LICENSE)
[![Powered by restic](https://img.shields.io/badge/powered%20by-restic-4f8cff.svg)](https://restic.net/)
[![GitHub stars](https://img.shields.io/github/stars/amirh3347/backupstic?style=flat)](https://github.com/amirh3347/backupstic/stargazers)

[Website](https://amirh3347.github.io/backupstic/) ·
[Quick start](#quick-start) ·
[Setup guide](docs/SETUP.md) ·
[API](docs/API.md) ·
[فارسی](https://amirh3347.github.io/backupstic/fa/)

</div>

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="docs/images/dashboard-dark.webp">
  <img src="docs/images/dashboard-light.webp" alt="Backupstic web dashboard listing PostgreSQL, MongoDB and Redis backup profiles and verified restic snapshots">
</picture>

Backupstic is an open source web UI and scheduler around
[restic](https://restic.net/). It dumps your databases, pulls files from remote
servers over SSH, and stores everything as encrypted, deduplicated snapshots on
local disk, S3 or MinIO. It then answers the question most backup tools leave
open: **can this backup actually be restored?**

## Why Backupstic?

- **Proves backups are restorable.** One click, or automatically after every
  backup: restore the snapshot, decrypt it, compare checksums and read every
  archive. PostgreSQL dumps can be loaded into a scratch server, and Redis RDB
  files are checked with `redis-check-rdb`.
- **Understands databases.** Runs `pg_dump`, `mongodump` and `redis-cli --rdb`
  for you. No hooks to write.
- **Survives losing the backup server.** Each repository carries its own
  encrypted profiles. Add it to a fresh install and your profiles, schedules
  and backup history come back.
- **No lock-in.** Backups are ordinary restic repositories; the `restic` CLI can
  always read them without Backupstic.

<p align="center">
  <img src="docs/images/backup-health-check.webp" width="640" alt="Backup health check report: restic snapshot restored, decrypted, compared and the PostgreSQL dump loaded into a test server">
</p>

## Features

| Area | What you get |
| --- | --- |
| **Sources** | PostgreSQL, MongoDB, Redis, and files or configuration from remote servers over SSH (rsync) |
| **Storage** | Local, S3-compatible and MinIO restic repositories, selectable per profile |
| **Scheduling** | Cron schedule and retention per profile; overlapping jobs wait instead of being skipped |
| **Verification** | Manual or automatic restore tests with a step-by-step report |
| **Downloads** | An encrypted restic bundle or the plain dump, plus one-time links that work with `curl` |
| **Disaster recovery** | Profiles and schedules stored, encrypted, inside each repository |
| **Security** | Login required, credentials encrypted at rest, SSH host-key checks, localhost-only by default |
| **Automation** | [REST API](docs/API.md) and a Postman collection |

Elasticsearch snapshots and local directories are also supported through the
environment-configured [legacy jobs](#operations), not through the UI.

## Quick start

You need a Linux host with Docker Engine and Docker Compose v2.

```bash
git clone https://github.com/amirh3347/backupstic.git
cd backupstic
./init.sh
docker compose up -d --build
```

Open <http://127.0.0.1:5000> and sign in as `admin` with the password printed by
`./init.sh`. Then:

1. Click **New Profile** and enter your database or SSH connection.
2. Choose a cron schedule and how many backups to keep.
3. Enable **Run a health check after every backup**.
4. Click **Backup Now**.

To also test-restore PostgreSQL dumps, run `./init.sh --with-postgres-verify`
before `docker compose up`.

> [!IMPORTANT]
> Store `RESTIC_PASSWORD` from `configs/backup.env` somewhere other than the
> backup server. Without it, nobody can decrypt your backups.

> [!WARNING]
> Do not expose the dashboard directly to the internet. Put it behind an HTTPS
> reverse proxy and restrict source networks. See [Setup](docs/SETUP.md) and
> [Security](SECURITY.md).

## Guides

- [Back up PostgreSQL with restic](https://amirh3347.github.io/backupstic/guides/postgresql-backup-restic/)
- [Back up MongoDB with restic](https://amirh3347.github.io/backupstic/guides/mongodb-backup-restic/)
- [Back up Redis with restic](https://amirh3347.github.io/backupstic/guides/redis-backup-restic/)
- [Verify and test restic backups](https://amirh3347.github.io/backupstic/guides/verify-restic-backups/)
- [Production setup and disaster recovery](docs/SETUP.md)

## FAQ

### How do I restore a backup?

Download it from the dashboard. The plain download is the original file, so a
PostgreSQL dump restores with `gunzip -c shop.sql.gz | psql -d shop`. The
encrypted download is a small restic repository for `restic restore`.

### Can I read my backups without Backupstic?

Yes. Point the `restic` CLI at the repository and use the repository password.

### How is this different from using restic directly?

restic is the backup engine; it has no scheduler, database dumps or web UI.
Backupstic adds those, along with restore testing and configuration recovery.

### Which restic backends are supported?

Local paths, S3-compatible storage and MinIO. Other restic backends, such as
SFTP and rclone, are not available in the dashboard yet.

### Does it replace point-in-time recovery?

No. Backupstic takes scheduled logical dumps. If you cannot lose the changes
made between two backups, also use WAL archiving or your database's equivalent.

## SSH profiles

`./init.sh` creates one application keypair under `data/config-backup/`. Copy
only its public key to each target, which also needs `rsync` installed:

```bash
ssh-copy-id -i data/config-backup/id_ed25519.pub backup@example.internal
```

New host keys are enrolled on first connection and changed keys are rejected.
For stricter pre-enrollment, set `CONFIG_BACKUP_SSH_HOST_KEY_CHECKING=yes` and
add verified fingerprints to `data/config-backup/known_hosts` manually.

## Operations

```bash
docker compose logs -f dashboard
docker compose down
# Legacy jobs, configured in configs/backup.env
docker compose exec backup-cron /scripts/backup-all.sh full
docker compose exec backup-cron /scripts/restore.sh postgres
```

To expose the dashboard to a trusted private network:

```bash
DASHBOARD_BIND=0.0.0.0 docker compose up -d
```

The named Docker volume `backupstic-data` contains restic data, profiles,
schedules, and logs. `docker compose down` keeps it; `docker compose down -v`
deletes it and therefore must not be used unless data loss is intended.
Manual-run output is size-rotated at 10 MiB with three old files by default;
`MANUAL_BACKUP_LOG_MAX_BYTES` and `MANUAL_BACKUP_LOG_BACKUP_COUNT` configure
those limits.

The cron container rebuilds `schedules.cron` from profile storage whenever it
starts, and profile create/update/delete operations reconcile it immediately.
Profiles with the same cron expression run as one sequential batch. Jobs that
overlap for another reason wait up to `BACKUP_LOCK_WAIT_SECONDS` (six hours by
default) before failing visibly in `cron.log`.

For production, keep a repository on independent off-site storage, monitor
failed jobs and disk usage, follow the 3-2-1 backup rule, and run regular
restore drills in an isolated environment.

## Development

```bash
make check
make test
python3 site/build.py   # build the website into _site/
```

Contributions and bug reports are welcome; read [CONTRIBUTING.md](CONTRIBUTING.md).
If Backupstic is useful to you, a star helps other people find it.

Available under the [MIT License](LICENSE). Backupstic is an independent project
and is not affiliated with the restic project.
