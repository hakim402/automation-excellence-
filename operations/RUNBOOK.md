# Automex and Infinity shared backend operations

[Backend plan](../plans/backend/v1-development.md) · [Acceptance record](../progress/backend/v1-development.md) · [Deployment examples](../backend/deploy)

## Release and ownership

| Item | Configuration |
|---|---|
| Shared backend runtime | VPS staging uses Python 3.13.18, PostgreSQL 17.12, Nginx 1.18.0 and OpenSSL 3.0.2. Django 5.2.19, Wagtail 7.4.4 and Gunicorn 26.2.0 are in the [dependency lock](../backend/requirements.txt). |
| Admin hostname and private API | The staging admin is at `https://api.automex.tech/admin/`. The private API and readiness paths use the same hostname over a socket owned by the `automex` account. |
| Public probes | Configure a representative dynamic URL for Automex English and Infinity Dari in their staging environments when reachable. |
| Primary and backup operations contacts | Pending. Route the monitor webhook to both and verify each independently receives the same test incident. |
| Business Owner delivery alerts | Pending. Route the independent terminal inquiry webhook to the Owner and verify receipt with a synthetic inquiry. |
| Off-server pair storage and independent deletion journal storage | Both destinations pending. Mount them separately and verify their availability and permissions before starting timers. |

## Provision staging

1. Prepare a dedicated PostgreSQL database and role. Store runtime credentials in a restricted environment file outside the release tree. Use TLS for remote PostgreSQL and private HTTPS for frontend-to-backend traffic.
2. Extract a versioned backend artifact into its own release directory with a hash-pinned virtual environment. Retain the preceding supported artifact with its matching configuration and release identifier. Keep media outside the release directory.
3. Set the active release path, run `migrate`, `setup_brands`, `collectstatic --noinput`, and `check --deploy` before starting the service. Create the initial Wagtail Owner through the documented setup. Give the Nginx worker read and traverse access to the media group and static directories. Keep folders private from other system users.
4. Install the Nginx staging configuration with the actual hostnames and private interface. Update the [internal media alias](../backend/deploy/nginx-private-media.conf) to the configured storage path. Validate with `nginx -t`. Bind Gunicorn to a private Unix socket or loopback address. The admin host exposes admin and static paths, and the private listener handles API and probes. Confirm the public exposure of the private listener is blocked and each frontend credential is scoped to its own brand.
5. Install the [systemd units](../backend/deploy/systemd). Start the backend and check its private HTTPS readiness route from the monitoring network. Enable inquiry and retention timers after confirming the Owner webhook and staging email settings. Staging uses dummy email by default. Set `INQUIRY_STAGING_SMTP_ENABLED=true` after provisioning a staging relay and sender. Enable monitor and backup timers when their destinations are provisioned.

### Automex VPS staging instance

Connect using `ssh vps-automex` and work from `~/apps/automation-excellence`. The user service `automation-excellence-staging.service` starts rootless Compose using `deploy/compose.yaml` and `deploy/release.env`. The non-secret `RELEASE_SHA` identifies the image and should match `current/REVISION`. Use the existing administrator-managed public TLS and the company-managed Nginx configuration under `~/services/nginx/conf.d/`.

The application connects to `automex_infinity_db` over a shared PostgreSQL socket. Nginx connects to Gunicorn over a separate socket. `shared/` contains the restricted runtime configuration, private media, and the private API TLS material. Run the readiness check from the Automex account with certificate verification enabled. Provision a private transport and trust for the frontend and monitoring processes before integrating them.

```sh
cd ~/apps/automation-excellence
systemctl --user status automation-excellence-staging.service --no-pager
curl --fail --silent --show-error --unix-socket shared/run/private-api.sock \
  --cacert shared/tls/api-crt.pem https://api.automex.tech/readyz/
```

The initial Wagtail username is `staging-owner`. To set its password interactively from the VPS, run the following and remove `shared/bootstrap-owner-password` after verifying the new login.

```sh
docker compose --env-file deploy/release.env -f deploy/compose.yaml \
  exec web /opt/venv/bin/python manage.py changepassword staging-owner
```

The [staging email plan](../plans/backend/staging-email.md) records Hostinger mailbox provisioning and the password-reset test. The [private SMTP socket](../backend/deploy/systemd/automation-excellence-staging-smtp.socket) forwards to Hostinger's SMTP submission endpoint. Configure Django's `INQUIRY_SMTP_HOST` as `smtp.hostinger.com`, `INQUIRY_SMTP_PORT` as `587`, and `INQUIRY_SMTP_SOCKET` as `/run/staging-app/smtp.sock`. Leave STARTTLS enabled so Django verifies the Hostinger certificate. On the VPS, the hidden `deploy/store-staging-mail-credential.py` prompt authenticates to SMTP and IMAP before saving the app credential in `shared/mail.env` with mode `0600`.

Staging sends mail as `info@automex.tech`. The Compose service reads the SMTP settings from `shared/mail-settings.env` and reads `shared/mail.env` in raw format to preserve the app password. Keep `automation-excellence-staging-smtp.socket` enabled. To revert SMTP activation, use the saved `deploy/compose.before-mail.yaml` and `deploy/release.before-mail.env` with the matching previous release. The [staging email verification record](../progress/backend/staging-email.md) documents the successful reset test and pending SPF change.

### Public Astro frontends on the Automex account

| Domain | User service | Loopback listener | Default locale |
| --- | --- | --- | --- |
| `automex.tech` | `automation-excellence-automex-frontend.service` | `127.0.0.1:14321` | English |
| `infinity-solutions.pro` | `automation-excellence-infinity-frontend.service` | `127.0.0.1:14322` | Dari |

Both administrator-managed TLS routes send the apex and `www` hosts to Automex Nginx at `127.0.0.1:11080`. Automex Nginx selects the Node service by hostname. Each Node service reads its own owner-only environment file under `frontend/shared/` and uses its brand’s credential through the backend’s private socket with TLS verification enabled.

Create each frontend artifact from a pinned Git revision under `frontend/releases/<sha>`. Include `apps`, `packages`, the root npm manifests, and the tracked `hero-artwork.png` used by each app under `designs/public-website/<brand>/home/`. Both builds also require the local `brand-kit/` directory at the build root. Build with the kit in the owner’s workspace or arrange a separately authorized build input. A Git archive alone omits the kit. Use Node 24 and run `npm ci`, `npm run check`, and `npm run build` in the build directory. Keep a `REVISION` file in the release. Check the target app privately before switching public traffic. Update `frontend/current-automex` or `frontend/current-infinity` atomically and restart that brand’s service. Verify HTTPS, locale direction, Services, a service detail, and one published media request. For an app rollback, restore its previous symlink target and restart that service. Verify the other public site during the switch.

## Monitoring and simulated incidents

The minute worker handles due inquiry jobs and independent Owner alerts. The five-minute monitor checks private readiness, both public dynamic URLs, overdue and terminal jobs, overdue Owner alerts, and a backup pair older than 26 hours. Configure deduplication in the operations service because unresolved incidents are reported on subsequent monitor runs. Keep webhook credentials in the environment. Alert payloads contain check names, counts, and opaque references.

In isolated staging, configure a frontend probe fixture returning 503, stop or isolate the backend briefly, seed a pending job more than ten minutes overdue and a terminal job, and point the monitor at a stale backup directory. Record timestamps for delivery to the primary and backup contacts. Trigger a synthetic terminal inquiry alert and record the Owner receipt. Restore the normal configuration after the drill.

## Encrypted backup and deletion journals

Use OpenSSL 3 and PostgreSQL 17 command-line clients. Keep the recovery private key separate from the application server, ciphertext stores, and backup certificate. Provision an RSA recovery certificate. The commands encrypt with CMS AES-256-GCM and an RSA-OAEP recipient. Grant only the service account authority to upload encrypted files and expire its own pairs. Configure remote access controls to prevent ciphertext replacement. Use mounted storage that supports atomic hard links. [OpenSSL CMS reference](https://docs.openssl.org/3.5/man1/openssl-cms/)

Schedule one pair daily with `manage.py backup_scheduled`. It publishes a single archive containing the database dump and private media, then prunes pairs older than 30 days. PostgreSQL is dumped before media is copied. Media assets are immutable and written before their database rows commit. Suspend any out-of-band media deletion or replacement during backup. Choose an encrypted scratch volume for `TMPDIR` on the service. Keep the mounted destination outside the media root. Record the artifact version, pair filename and checksum in the release log.

Run `manage.py backup_scheduled --deletions-only` independently. It exports a cumulative journal with the opaque inquiry ID, brand, deletion time, and reason. Restores carry those records forward so subsequent exports still include them. Keep the newest verified cumulative export and previous versions until their snapshots expire. Export after a planned deletion batch as well as on the timer. Before any restore is reopened, reconcile the journal with the surviving source database or independently retained audit evidence for the interval after the latest export. If you cannot establish completeness, keep the restored inbox and notification worker isolated. A scheduled export alone leaves a gap between a committed deletion and the next successful export.

## Restore and release validation

1. Use an isolated host or network, a fresh empty database and user, and an empty media directory. Set `DJANGO_SETTINGS_MODULE=config.settings.recovery`, the isolated database and media values, and synthetic frontend credentials. Keep all systemd timers disabled. Recovery settings also disable outgoing inquiry mail, Owner webhooks, queue execution, and the retention sweep.
2. Run the following from the release directory with the selected pair and the latest reconciled journal. Pass multiple `--journal` arguments when joining longer retention history or recovery-key exports still readable with the selected key. If historical keys differ, reconcile journals before running the restore.

   ```sh
   .venv/bin/python manage.py restore_backend \
     --pair /recovery/pair-YYYYMMDDTHHMMSSZ.cms \
     --journal /recovery/deletions-YYYYMMDDTHHMMSSZ.cms \
     --certificate /secure/recovery-cert.pem \
     --private-key /secure/recovery-key.pem
   ```

3. Check private readiness, the Wagtail roles, representative routes and private media for both brands, and that purged inquiry IDs and their jobs are absent. Inspect pending, overdue, and failed jobs before enabling delivery. Confirm a current Owner or operator approved any resumed deliveries. Record elapsed time from start to verification and record the version and files used. [PostgreSQL restore reference](https://www.postgresql.org/docs/17/app-pgrestore.html)

## Retry media file cleanup

The Owner's Media Library deletion removes the record and queues its original and rendition for deletion after the database commits. File cleanup waits for any active paired backup. If the admin reports pending cleanup, wait for the backup to finish and check write permissions for the configured private media directory. Run `manage.py purge_deleted_media` from the active backend release with its normal service account and environment. The command retries queued files and exits with an error if any remain. Retained backups follow the existing retention schedule.

## Roll back the backend

Pin a previous artifact before applying a new release. Use additive migrations during the rollback window. Stop schedulers while switching the active release and keep using the current PostgreSQL schema and media. Restart the previous artifact and verify readiness, staff access, the previous API contract and a newly saved inquiry and its pending job. Check existing frontend deployments separately once they are staged. Roll forward after the rehearsal. For an incompatible schema, use the isolated restore process and reconcile intervening writes and deletions before promoting any recovered database.

## Joint acceptance

Follow [BE-12](../plans/backend/v1-development.md#12-be-12--complete-joint-staging-and-launch-acceptance) when both staging frontends and the release candidates are available. Record the independent frontend rollbacks, approved content, real integration evidence, and Owner confirmations in the backend progress log.
