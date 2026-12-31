# BRYCEN ANNOTATION production deployment (H2/H3)

Production runs on Docker Compose using the base `docker-compose.yml` plus
`deploy/docker-compose.prod.yml`. The override builds the application images
from source (`brycen/cvat-server:2.87.0`, `brycen/cvat-ui:2.87.0`), pins all
dependency images by digest, enables HTTPS at Traefik, requires secrets, adds
resource limits/log rotation, and disables open registration.

## 1. Prerequisites

- Docker Engine and Docker Compose v2.24+ (`!override` tags are used).
- `openssl`.
- The project checkout, owned by the deploy user.
- If Docker Hub rate-limits pulls, configure `/etc/docker/daemon.json` with a
  registry mirror (the setup VM uses `https://mirror.gcr.io`).

## 2. Generate secrets and configuration

```bash
./deploy/init-secrets.sh <host-or-ip>
```

This creates `deploy/.env` (mode 600, gitignored) with strong random values for
`DJANGO_SECRET_KEY`, `CVAT_POSTGRES_PASSWORD`, Redis/Kvrocks passwords,
`CLICKHOUSE_PASSWORD`, and `GRAFANA_ADMIN_PASSWORD`. It refuses to overwrite an
existing file. Never commit `deploy/.env`.

`deploy/.env.example` documents the required variable names without values.

Provision the separate Tool3D login before starting the H3 service:

```bash
bash deploy/init-tool3d-secrets.sh
```

The script prompts for a username and hidden password, generates the signing key,
and refuses to overwrite an existing `deploy/tool3d-secrets/` directory. It does
not read or modify `deploy/.env`. Secret files are gitignored; keep the directory
private and do not print or commit their values. Tool3D uses this shared H3
service credential; job-scoped platform authorization is part of H4.

## 3. TLS certificate

Use a certificate supplied by the organization:

```bash
mkdir -p deploy/certs
cp <your-cert> deploy/certs/server.crt
cp <your-key>  deploy/certs/server.key
chmod 600 deploy/certs/server.key
```

The certificate must cover `<host-or-ip>` (SNI/SAN). For internal/self-signed
use only:

```bash
./deploy/gen-self-signed-cert.sh <host-or-ip>
```

The script creates a 4096-bit RSA certificate with the host/IP in SAN. If
either file already exists, it refuses to overwrite.

Traefik loads `deploy/traefik/rules/tls.yml` and serves TLS on port 443; port
80 redirects to HTTPS. `deploy/traefik/rules/grafana.yml` replaces the base
HTTP Grafana router with an HTTPS-only one.

## 4. Start the stack

```bash
./deploy/compose.sh config      # validate rendered configuration
./deploy/compose.sh up -d --build
./deploy/compose.sh ps
```

Only Traefik publishes ports (80, 443). All other services stay on the internal
`cvat` network. Tool3D runs non-root, uses the named `tool3d_data` volume and the
separate Docker secrets, and exposes only its internal `/health` check; it has no
published host port. The H4 browser bridge is not part of this H3 deployment.
Every service has restart policy `unless-stopped`, resource limits, and json-file
log rotation.

Create an administrator (open registration is disabled in production):

```bash
./deploy/compose.sh exec cvat_server python3 manage.py createsuperuser
```

## 5. Backup and restore

```bash
./deploy/backup.sh
./deploy/restore.sh deploy/backups/backup-<timestamp> --yes
```

`backup.sh` dumps PostgreSQL (`pg_dump -Fc`), archives the `cvat_data` and
`cvat_keys` volumes, and writes `SHA256SUMS`. Backups are stored under
`deploy/backups/` (gitignored) with mode 600 on the `.env`. The current backup and
restore scripts do not include `tool3d_data`; protect that volume separately
before relying on this routine for Tool3D annotations.

`restore.sh` verifies checksums, takes a safety backup of the current state
first, stops application services, restores PostgreSQL and both volumes, then
starts the stack again. It requires the explicit `--yes` confirmation because
it replaces live data.

Run `backup.sh` before upgrades and periodically (cron/systemd timer outside
this repository is recommended).

## 6. Existing installations

If an older base stack initialized PostgreSQL with `trust` authentication, the
existing database volume keeps that `pg_hba.conf` until reinitialized. This is
not the case for a fresh H2 deployment. For an existing stack, rotate the
database role password to match `CVAT_POSTGRES_PASSWORD` from `deploy/.env`
before switching, or restore into a fresh volume from a backup. Do not delete
volumes to work around this.

## 7. Security notes

- `ALLOWED_HOSTS=*` is rejected by production settings. `init-secrets.sh`
  also adds the internal container names (`cvat-server`, `cvat_server`,
  `localhost`, `127.0.0.1`) because OPA and Traefik forward-auth call the
  backend over the private network. Internal hosts are treated as HTTPS for
  `SECURE_SSL_REDIRECT`; external requests still go through Traefik HTTPS.
  `CSRF_TRUSTED_ORIGINS` and `CVAT_BASE_URL` must use `https://`.
- Registration endpoint `/api/auth/register` is not mounted; the UI reads the
  API schema and hides the registration link.
- Cookies are `Secure`/`HttpOnly`/`SameSite=Lax`, HSTS is enabled, and HTTPS
  redirect is enforced at Django and Traefik.
- Grafana anonymous access is disabled and uses `GRAFANA_ADMIN_PASSWORD`; it
  remains behind CVAT forward-auth and the HTTPS-only router.
- Dependency/image audit results are in `docs/SECURITY_AUDIT.md`; dependency
  upgrades wait for approval.
