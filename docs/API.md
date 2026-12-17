# Backup Dashboard API Documentation

[فارسی](API.fa.md)

This document describes the Backup Dashboard API for use from other applications and scripts.

## Base URL

For a local or Docker Compose installation:

```text
http://localhost:5000
```

The Postman collection uses this variable:

```text
{{baseUrl}}
```

## Authentication

Every endpoint except `GET /api/health`, `POST /api/login` and the one-time download links under `/dl/` requires a JWT.

Common headers:

```http
Authorization: Bearer {{token}}
Content-Type: application/json
```

### Login

```http
POST /api/login
```

Request:

```json
{
  "username": "admin",
  "password": "your-configured-admin-password"
}
```

Response:

```json
{
  "success": true,
  "token": "jwt-token",
  "user": "admin"
}
```

### Validate Token

```http
POST /api/validate-token
```

Response:

```json
{
  "success": true,
  "user": "admin"
}
```

### Logout

```http
POST /api/logout
```

Response:

```json
{
  "success": true,
  "message": "Logged out successfully"
}
```

## Common Response Shape

Most endpoints follow this pattern:

```json
{
  "success": true
}
```

On error:

```json
{
  "success": false,
  "error": "Human readable error"
}
```

## Profile Types

`type` is one of:

```text
postgresql
mongodb
redis
ssh_files
```

`ssh_files` is what the dashboard calls Configuration Backup.

## Security Notes

- `password` and `ssh_password` are encrypted in storage.
- Secret fields are never returned by the profile list, get or update responses.
- Restic repository secrets such as `password`, `aws_access_key_id` and `aws_secret_access_key` are also encrypted in storage and removed from responses.
- The default backup download is an encrypted restic repository.

## Profiles

### List Profiles

```http
GET /api/profiles
```

Response:

```json
{
  "success": true,
  "profiles": [
    {
      "id": "profile-id",
      "name": "74 configs",
      "type": "ssh_files",
      "enabled": true,
      "schedule": "0 2 * * *",
      "max_backups": 4,
      "repository_id": "default"
    }
  ]
}
```

### Get Profile

```http
GET /api/profiles/{profile_id}
```

Response:

```json
{
  "success": true,
  "profile": {
    "id": "profile-id",
    "name": "74 configs",
    "type": "ssh_files",
    "max_backups": 4,
    "repository_id": "default"
  }
}
```

### Create PostgreSQL Profile

```http
POST /api/profiles
```

Request:

```json
{
  "name": "Main PostgreSQL",
  "type": "postgresql",
  "description": "Production PostgreSQL backup",
  "enabled": true,
  "schedule": "0 2 * * *",
  "max_backups": 4,
  "repository_id": "default",
  "verify_after_backup": true,
  "host": "192.168.11.74",
  "port": 5432,
  "username": "postgres",
  "password": "secret",
  "databases": ["all"]
}
```

### Create Redis Profile

```http
POST /api/profiles
```

Request:

```json
{
  "name": "Main Redis",
  "type": "redis",
  "description": "Production Redis backup",
  "enabled": true,
  "schedule": "0 3 * * *",
  "max_backups": 4,
  "repository_id": "default",
  "host": "192.168.11.74",
  "port": 6379,
  "password": ""
}
```

### Create MongoDB Profile

```http
POST /api/profiles
```

Request:

```json
{
  "name": "Main MongoDB",
  "type": "mongodb",
  "description": "Production MongoDB backup",
  "enabled": true,
  "schedule": "0 4 * * *",
  "max_backups": 4,
  "repository_id": "default",
  "host": "192.168.11.74",
  "port": 27017,
  "username": "",
  "password": "",
  "databases": ["all"]
}
```

### Create Configuration Backup Profile

```http
POST /api/profiles
```

Important: when an `ssh_files` profile is created or updated, the backend validates the SSH connection and checks that `rsync` is installed on the target server.

Request using the application key:

```json
{
  "name": "74 configs",
  "type": "ssh_files",
  "description": "Config files from server 74",
  "enabled": true,
  "schedule": "0 2 * * *",
  "max_backups": 4,
  "repository_id": "default",
  "ssh_host": "192.168.11.74",
  "ssh_port": 22,
  "ssh_user": "root",
  "auth_method": "key",
  "ssh_password": "",
  "path_configs": [
    {
      "path": "/root/compose",
      "exclude_patterns": [
        "test/",
        "pg_data_gdb/",
        "raster",
        "gt_routing/",
        "app/",
        "elevation_data/",
        "nominatim-data/"
      ]
    }
  ],
  "paths": ["/root/compose"],
  "exclude_patterns": [],
  "preserve_metadata": true,
  "log_rsync_output": true
}
```

Request using a password:

```json
{
  "name": "Config Backup Password Auth",
  "type": "ssh_files",
  "enabled": true,
  "schedule": "0 2 * * *",
  "max_backups": 4,
  "repository_id": "default",
  "ssh_host": "192.168.11.74",
  "ssh_port": 22,
  "ssh_user": "root",
  "auth_method": "password",
  "ssh_password": "secret",
  "path_configs": [
    {
      "path": "/etc",
      "exclude_patterns": ["*.log", "*.tmp"]
    },
    {
      "path": "/opt/app/config",
      "exclude_patterns": ["cache/", "*.pid"]
    }
  ],
  "paths": ["/etc", "/opt/app/config"],
  "exclude_patterns": [],
  "preserve_metadata": false,
  "log_rsync_output": false
}
```

### Update Profile

```http
PUT /api/profiles/{profile_id}
```

Send the whole profile or only the changed fields. The backend merges the new data into the existing profile.

If `max_backups` is greater than zero, only that many of the profile's latest snapshots are kept after each successful backup, and older ones are removed with `restic forget --prune`. If it is `0`, the global retention policy is used.

New snapshots carry the stable tag `profile:{profile_id}`, so renaming a profile does not break retention. For older snapshots, the backend also recognises the profile from its staging path, such as `/var/backups/.staging/{profile_id}`.

Request:

```json
{
  "name": "Updated profile name",
  "enabled": true,
  "schedule": "30 2 * * *",
  "max_backups": 4,
  "repository_id": "default"
}
```

### Delete Profile

```http
DELETE /api/profiles/{profile_id}
```

This endpoint deletes only the profile metadata. Existing snapshots are kept to prevent accidental data loss; delete them separately with the backup deletion endpoint if needed.

Response:

```json
{
  "success": true,
  "message": "Profile deleted; existing snapshots were preserved",
  "snapshots_preserved": true
}
```

## Configuration Backup Public Key

To show the application's public key to the user:

```http
GET /api/config-backup/public-key
```

Response:

```json
{
  "success": true,
  "public_key": "ssh-ed25519 AAAA..."
}
```

The user must add this public key to the same user's `authorized_keys` on the target server.

## Restic Repositories

Each profile's `repository_id` selects the restic repository that stores its backups. The default is `default`.

restic encrypts the data itself. `password` is the repository password and is required to restore or decrypt.

### List Repositories

```http
GET /api/restic-repositories
```

Response:

```json
{
  "success": true,
  "repositories": [
    {
      "id": "default",
      "name": "Default Local Repository",
      "type": "local",
      "repository": "/var/backups/restic-repo"
    }
  ]
}
```

### Create Local Repository

```http
POST /api/restic-repositories
```

Request:

```json
{
  "name": "Local Repository",
  "type": "local",
  "repository": "/var/backups/restic-repo",
  "password": "strong-restic-password"
}
```

### Create S3 Repository

```http
POST /api/restic-repositories
```

Request:

```json
{
  "name": "AWS S3 Backup",
  "type": "s3",
  "repository": "s3:s3.amazonaws.com/my-backup-bucket/prod",
  "password": "strong-restic-password",
  "aws_access_key_id": "AKIA...",
  "aws_secret_access_key": "secret",
  "aws_default_region": "us-east-1"
}
```

There are two ways to configure a private provider or any other S3-compatible storage.

First, provide `repository` in restic format:

```json
{
  "name": "Internal S3 Backup",
  "type": "s3",
  "repository": "s3:https://s3.example.ir/my-bucket/backups/prod",
  "password": "strong-restic-password",
  "aws_access_key_id": "access-key",
  "aws_secret_access_key": "secret-key",
  "aws_default_region": "us-east-1"
}
```

Second, send the endpoint and bucket separately, and the backend builds `repository`:

```json
{
  "name": "Internal S3 Backup",
  "type": "s3",
  "endpoint": "https://s3.example.ir",
  "bucket": "my-bucket",
  "prefix": "backups/prod",
  "password": "strong-restic-password",
  "aws_access_key_id": "access-key",
  "aws_secret_access_key": "secret-key",
  "aws_default_region": "us-east-1"
}
```

In the UI, for such a provider:

- `Repository Type`: `S3`
- `S3 Endpoint`: the address given by the provider, such as `https://s3.example.com`
- `Bucket / Prefix`: for example `my-bucket/backups/prod`
- `Access Key` and `Secret Key`: the provider's values
- `Region`: `us-east-1` is usually enough unless the provider specifies another value

### Create MinIO Repository

```http
POST /api/restic-repositories
```

Request:

```json
{
  "name": "MinIO Backup",
  "type": "minio",
  "repository": "s3:http://minio:9000/backups/prod",
  "password": "strong-restic-password",
  "aws_access_key_id": "minio-access-key",
  "aws_secret_access_key": "minio-secret-key",
  "aws_default_region": "us-east-1"
}
```

### Update Repository

```http
PUT /api/restic-repositories/{repository_id}
```

If secrets are sent empty, their previous values are kept.

```json
{
  "name": "Updated Repository",
  "repository": "s3:s3.amazonaws.com/my-backup-bucket/prod"
}
```

### Check Repository

```http
POST /api/restic-repositories/{repository_id}/check
```

Response:

```json
{
  "success": true,
  "message": "Repository is accessible"
}
```

### Init Repository

```http
POST /api/restic-repositories/{repository_id}/init
```

Response:

```json
{
  "success": true,
  "message": "Repository initialized"
}
```

### Configuration Backup (Disaster Recovery)

Each repository stores a copy of the profiles that back up into it: a small snapshot with the tag `backupstic-config`, the host `backupstic` and the file `/backupstic-config.json`. It is encrypted with the repository password, and includes profile secrets so it can be restored without the old server's `PROFILE_SECRET_KEY`. After each profile change and each backup, a new version is saved only if the content changed. These snapshots are hidden from backup lists and statistics.

```http
GET /api/restic-repositories/{repo_id}/config-backups[?snapshot_id=...]
```

Lists the stored versions, newest first, and previews the restore of one version (the newest by default):

```json
{
  "success": true,
  "snapshots": [{"id": "...", "short_id": "c21fd092", "time": "..."}],
  "selected": {"id": "...", "exported_at": "...", "repository_name": "Offsite S3"},
  "profiles": [
    {"id": "8683c668-...", "name": "cache", "type": "redis", "schedule": "15 3 * * *", "backups": 12, "status": "new", "error": ""}
  ]
}
```

Each profile's `status` is `new` (not on this server), `exists` (same id is present), `name_conflict` (another profile has the same name and type) or `invalid`. `backups` is the number of this profile's snapshots in the repository. Secrets are not returned.

```http
POST /api/restic-repositories/{repo_id}/config-backups/restore
Content-Type: application/json

{"snapshot_id": "<optional>", "profile_ids": ["<optional>"], "overwrite": false}
```

Profiles are created with their original ids and their `repository_id` points to this repository, so earlier backups, retention and history are attached to them again. `exists` is replaced only with `overwrite: true`, and `name_conflict` is always skipped. The response contains `restored`, `replaced`, `skipped`, `failed` and `results`.

```http
POST /api/restic-repositories/{repo_id}/config-backups
```

Saves the configuration to the repository immediately. In `GET /api/restic-repositories`, each repository has a `config_backup` field with `synced_at`, `profiles` and `pending`.

### Delete Repository Definition

```http
DELETE /api/restic-repositories/{repository_id}
```

This endpoint removes only the repository definition, not the files or snapshots inside the restic repository. The `default` repository cannot be deleted.

## Backup Operations

### Trigger Backup

```http
POST /api/backup
```

Back up selected profiles:

```json
{
  "mode": "profile",
  "profile_ids": ["profile-id-1", "profile-id-2"]
}
```

Back up all enabled profiles:

```json
{
  "mode": "profile",
  "profile_ids": []
}
```

Legacy modes:

```json
{
  "mode": "full"
}
```

Allowed legacy modes:

```text
full
db
files
postgres
redis
mongo
elasticsearch
```

Response:

```json
{
  "success": true,
  "message": "Backup started for profiles: 74 configs"
}
```

### Backup Status

```http
GET /api/backup-status
```

Response when idle:

```json
{
  "running": false
}
```

Response when running:

```json
{
  "running": true,
  "mode": "profile:74 configs",
  "started_at": "2026-07-15T10:22:40+03:30",
  "pid": 123
}
```

While a health check is in its restore step, it holds the same lock so that scheduled backups and prune do not interfere. The response then looks like this (`kind` is a newer, optional field):

```json
{
  "running": true,
  "mode": "verify:1a2b3c4d",
  "kind": "verify",
  "started_at": "2026-10-13T10:22:40+03:30",
  "pid": 123
}
```

## Snapshots And Backups

### List Snapshots

```http
GET /api/snapshots
```

Useful dashboard parameters:

```http
GET /api/snapshots?active_profiles_only=1&respect_retention=1
```

- `active_profiles_only=1`: return only snapshots that belong to current profiles.
- `respect_retention=1`: limit the output according to each profile's `max_backups`.
- `repository_id=default`: return only snapshots from one restic repository.

Response:

```json
{
  "success": true,
  "snapshots": [
    {
      "id": "snapshot-id",
      "short_id": "abcd1234",
      "time": "2026-07-15T10:22:40.000000000+03:30",
      "hostname": "backup-cron",
      "tags": ["74 configs", "ssh_files"],
      "paths": ["/var/backups/.staging/profile-id"],
      "repository_id": "default",
      "repository_name": "Default Local Repository",
      "size": 123456
    }
  ]
}
```

### List Backups

```http
GET /api/backups
```

This endpoint converts snapshots to a simpler backup format.

Response:

```json
{
  "success": true,
  "backups": [
    {
      "id": "snapshot-id",
      "short_id": "abcd1234",
      "time": "2026-07-15T10:22:40.000000000+03:30",
      "hostname": "backup-cron",
      "tags": ["74 configs", "ssh_files"],
      "paths": ["/var/backups/.staging/profile-id"],
      "repository_id": "default",
      "repository_name": "Default Local Repository",
      "size": 0
    }
  ]
}
```

### Snapshot Files

```http
GET /api/snapshot/{snapshot_id}/files
```

Response:

```json
{
  "success": true,
  "output": "{\"struct_type\":\"snapshot\",...}\n"
}
```

Note: `output` is a string in which each line is JSON output from `restic ls --json`.

### Download Backup

```http
GET /api/backup/{backup_id}/download
```

Response:

```text
Binary .restic.tar.gz file
```

A frontend should call this endpoint with `fetch` and the `Authorization` header, then read the response as a blob. The download contains an encrypted restic repository, not restored plaintext files.

### Decrypt / Restore Downloaded File

After downloading `backup_<id>.restic.tar.gz`:

```bash
mkdir restore-work
tar -xzf backup_<id>.restic.tar.gz -C restore-work
cd restore-work

export RESTIC_REPOSITORY="$PWD/encrypted-restic-repo"
export RESTIC_PASSWORD="<restic repository password>"

restic snapshots
restic restore latest --target ./restore-output
```

The required password is the `password` of the restic repository that holds the snapshot. The API never returns it, so keep it in your own secure records.

### Download Plain Backup (unencrypted, no wrapper folders)

```http
POST /api/backup/{backup_id}/download-plain
Content-Type: application/json

{"password": "<restic repository password>"}
```

The snapshot is restored and decrypted on the server, and the backup files are returned without the restic repository or the `var/backups/.staging/<id>/` path:

- If the snapshot contains a single gzip file (such as `app_20260101_020000.sql.gz` or `mongo_….tar.gz`; `*.manifest.json` files are ignored), that file is downloaded directly.
- Otherwise a `<profile>_<YYYYMMDD_HHMMSS>_<short_id>.tar.gz` is created with all files at its root.

The file name is in the `Content-Disposition` header. Because the output is unencrypted, `password` must be the password of that snapshot's restic repository; a login token alone is not enough.

Errors: `400` if the password is empty or the id is invalid; `403` for a wrong password (with `attempts_left`); `404` if the snapshot is not found; `429` with a `Retry-After` header after `PLAIN_DOWNLOAD_MAX_FAILURES` (default `5`) wrong passwords within `PLAIN_DOWNLOAD_FAILURE_WINDOW` seconds (default `300`); `507` if there is not enough disk space.

### One-Time Download Link

The file is prepared in the background on the server, and a one-time link is returned that works without login (for example with `curl` on another server). Browsers stream the file directly to disk without holding it all in memory.

```http
POST /api/backup/{backup_id}/download-link
Content-Type: application/json

{"format": "plain", "password": "<restic repository password>"}
```

`format` is either `plain` (same output as Download Plain Backup; `password` is required) or `encrypted` (the encrypted restic bundle; no password). The response has status `202`:

```json
{
  "success": true,
  "url": "/dl/<token>",
  "ttl_seconds": 3600,
  "link": {"id": "<job id>", "status": "preparing", "format": "plain", "short_id": "1a2b3c4d", "filename": "", "size": 0, "expires_at": null}
}
```

`token` is returned only in this response and is not stored on disk (`id` is the SHA-256 of the token).

```http
GET /api/download-links/{id}      # status: preparing | ready | claimed | failed
DELETE /api/download-links/{id}   # revoke the link and delete the file
```

Using the link (no authentication header):

```http
GET  /dl/{token}   # download page; does not consume the link, so chat app previews are safe
POST /dl/{token}   # download the file; works only once
```

```bash
curl -fOJ -X POST 'https://backup.example.com/dl/<token>'
```

After the first `POST`, the file is deleted from the server and later requests receive `410` (already used). The link expires `DOWNLOAD_LINK_TTL_SECONDS` seconds (default `3600`) after it is ready. At most `DOWNLOAD_LINK_MAX_PREPARING` (default `2`) links can be prepared at once (`429`). If the dashboard restarts during preparation, the link becomes `failed`. Wrong-password limits and the `400/403/404/429/507` errors are the same as for Download Plain Backup.

### Delete Backup Snapshot

```http
DELETE /api/backup/{backup_id}
```

Response:

```json
{
  "success": true,
  "message": "Backup deleted successfully"
}
```

### Verify Backup (Health Check)

Checks a backup end to end, following the same path a user takes after downloading it:

1. `restore`: restore the snapshot from the restic repository
2. `package`: build the same encrypted bundle that the download returns
3. `extract`: unpack the `tar.gz`
4. `decrypt`: open the repository with the password (and confirm that a wrong password is rejected), then restore its contents
5. `compare`: compare the SHA-256 of every file with the first restore
6. `archives`: fully test every archive in the backup (`.gz`, `.tar.gz`, `.tgz`, `.tar`, `.zip`, `.bz2`, `.xz`, `.json`, `.rdb`, `.sql`); PostgreSQL dumps are checked for the end-of-dump marker, and Redis RDB files are checked with `redis-check-rdb` (structure and checksum)
7. `postgres`: restore every PostgreSQL dump into a dedicated scratch PostgreSQL server (`VERIFY_POSTGRES_URL`). Each database is restored into a temporary `backupstic_verify_*` database that is then dropped. If this is not configured or there is no PostgreSQL dump, the step is `skipped` and does not affect the overall result

The job runs in the background, and only one verification can run at a time. It needs about three times the backup size in temporary space, and temporary files are removed at the end.

**Automatic health check after every backup:** if a profile has `verify_after_backup` set to `true`, `backup-all.sh` places each new snapshot in `verify-queue/<snapshot_id>.json`. The dashboard checks the queue every `AUTO_VERIFY_POLL_SECONDS` seconds (default `15`; `0` disables it) and runs the same health check when no other backup or verification is running. These verifications have `trigger` set to `after_backup` (`manual` for manual runs). While a snapshot is queued, `GET /api/verifications` returns the status `scheduled` for it.

```http
POST /api/backup/{backup_id}/verify
```

`backup_id` can be a short id (8 characters) or a full id. The response has status `202`:

```json
{
  "success": true,
  "verification": {
    "id": "uuid",
    "snapshot_id": "full-snapshot-id",
    "short_id": "1a2b3c4d",
    "status": "queued",
    "current_step": null,
    "steps": [
      {"key": "restore", "label": "Restore snapshot from Restic", "status": "pending", "detail": "", "duration_ms": null}
    ],
    "archives": [],
    "summary": {}
  }
}
```

Errors: `400` for an invalid id, `404` if the snapshot is not found, and `409` if another verification is running (`verification` is then the running job).

```http
GET /api/backup/{backup_id}/verify
```

Returns the latest verification result for this snapshot (suitable for polling every 1-2 seconds). `status` is one of:

```text
queued | running | passed | warning | failed | interrupted
```

(`GET /api/verifications` can also return `scheduled`: an automatic health check is queued but has not started.)

Each step's `status` is one of `pending | running | passed | warning | failed | skipped`. `archives` lists the tested files with `path`, `format`, `size`, `status` and `detail`. `postgres`, when run, lists the dumps with `path`, `status`, `detail`, `databases`, `tables`, `rows` and `errors`. `summary` contains `postgres_version`, `files`, `bytes`, `archives_total`, `archives_passed`, `archives_warning` and `archives_failed`. If the dashboard restarts during a run, the status becomes `interrupted`.

```http
GET /api/verifications
```

Returns the latest result (summary) for every checked snapshot, keyed by full snapshot id:

```json
{
  "success": true,
  "verifications": {
    "full-snapshot-id": {"status": "passed", "started_at": "...", "finished_at": "...", "error": "", "summary": {}}
  }
}
```

Optional environment variables:

- `VERIFY_LOCK_WAIT_SECONDS` (default `3600`): how long the restore step waits for a running backup to finish.
- `VERIFY_POSTGRES_URL`: address of the dedicated scratch PostgreSQL server for step seven (created by `./init.sh --with-postgres-verify`; never point it at a server with real data).
- `VERIFY_POSTGRES_TIMEOUT` (default `7200`): maximum time to restore each dump, in seconds.

## Logs And Scheduling

### Logs

```http
GET /api/logs
```

Response:

```json
{
  "success": true,
  "logs": "last 100 lines of cron.log"
}
```

### Get Global Schedule

```http
GET /api/schedule
```

Response:

```json
{
  "success": true,
  "schedule": "0 2 * * * /scripts/backup-all.sh full >> /var/backups/cron.log 2>&1"
}
```

### Update Global Schedule

```http
POST /api/schedule
```

Request:

```json
{
  "cron": "0 2 * * *",
  "mode": "full"
}
```

Response:

```json
{
  "success": true,
  "message": "Schedule updated"
}
```

### Update Profile Schedule

```http
POST /api/profile-schedule
```

Request:

```json
{
  "profile_id": "profile-id",
  "cron": "30 2 * * *"
}
```

Response:

```json
{
  "success": true,
  "message": "Profile schedule updated"
}
```

## Retention And Status

### Retention

```http
GET /api/retention
```

Response:

```json
{
  "success": true,
  "retention": {
    "RETENTION_DAYS": "30",
    "RETENTION_WEEKLY": "12",
    "RETENTION_MONTHLY": "12"
  }
}
```

### Dashboard Status

```http
GET /api/status
```

Response:

```json
{
  "success": true,
  "snapshot_count": 12,
  "last_backup": "2026-07-15T10:22:40.000000000+03:30",
  "disk": {
    "used": "10.2 GB",
    "available": "89.8 GB",
    "total": "100.0 GB",
    "percent": "10"
  }
}
```

### Health

```http
GET /api/health
```

No token is required.

Response:

```json
{
  "status": "healthy",
  "timestamp": "2026-07-15T10:22:40.000000"
}
```

## Frontend Integration Notes

### Suggested Initial Load

For a custom dashboard:

1. `POST /api/login`
2. Store the token
3. `GET /api/status`
4. `GET /api/restic-repositories`
5. `GET /api/profiles`
6. `GET /api/snapshots`
7. `GET /api/backup-status` every 10 to 30 seconds

### Secret Fields

For security, passwords are never returned in responses. Show the password field empty in edit forms. If the user does not enter a new value, the previous one is kept. To change the password, send the new value in the `PUT` request.

### Snapshot Tags

Profile-based snapshots are stored with these tags, in addition to the stable `profile:{profile_id}` tag:

```text
profile name
profile type
```

Example:

```json
["74 configs", "ssh_files"]
```

To show the profile name in a UI, treat tags such as `postgresql`, `mongodb`, `redis` and `ssh_files` as the type, ignore the `profile:` tag, and treat the remaining tag as the profile name.

### Configuration Backup Requirements

For `ssh_files` profiles:

- Paths must be absolute.
- `path_configs` needs at least one path.
- Each path has its own exclude rules.
- With `auth_method = key`, the application's public key must be installed on the target server.
- `rsync` must be installed on the target server.
- The backend validates the SSH connection and remote rsync on create and update.

### Download With Fetch

Download example:

```js
async function downloadBackup(baseUrl, token, backupId) {
  const res = await fetch(`${baseUrl}/api/backup/${backupId}/download`, {
    headers: { Authorization: `Bearer ${token}` }
  });
  if (!res.ok) throw new Error('Download failed');
  return await res.blob();
}
```
