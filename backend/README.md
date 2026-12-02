# Automex and Infinity backend

The shared Wagtail admin and versioned Django API use Python 3.13 and PostgreSQL 17. The backend development plan records which steps have been verified and which are pending. [Plan](../plans/backend/v1-development.md) · [Progress](../progress/backend/v1-development.md)

## Local setup

1. Start a PostgreSQL 17 server. Use an empty development database for the first migration.
2. In the repository root, run the setup below. If `backend/.env` already exists, keep it and check the required settings there.

   ```sh
   cd backend
   python3.13 -m venv .venv
   .venv/bin/pip install --require-hashes -r requirements.txt
   cp -n .env.example .env
   .venv/bin/python -c 'from django.core.management.utils import get_random_secret_key; print(get_random_secret_key())'
   ```

3. Set `DJANGO_SECRET_KEY` to a freshly generated key and `POSTGRES_PASSWORD` to your database password in `backend/.env`. The example uses database `automex_infinity_db`, user `postgres`, and `127.0.0.1:5432`. Change those values if your local instance uses different settings. Quote values with spaces or `#` in the dotenv file. Keep credentials private. Leave `POSTGRES_SSLMODE` unset for loopback development PostgreSQL without TLS so Django uses its default `prefer` mode. Use `verify-full` only with a TLS-enabled PostgreSQL server and a certificate that matches its hostname.
4. Run the database setup and start the development server from `backend/`.

   ```sh
   .venv/bin/python manage.py migrate
   .venv/bin/python manage.py setup_brands
   .venv/bin/python manage.py createsuperuser
   .venv/bin/python manage.py runserver 127.0.0.1:8000
   ```

5. Open [Wagtail admin](http://127.0.0.1:8000/admin/). Sign in as the Django superuser to access both brands as Owner and add scoped staff accounts in Users & Access. The local [health check](http://127.0.0.1:8000/healthz/) reports that Django is running. The [readiness check](http://127.0.0.1:8000/readyz/) also requires a PostgreSQL connection.

Generate a distinct random value for each frontend token with `.venv/bin/python -c 'import secrets; print(secrets.token_urlsafe(48))'`. Put each value in the matching `FRONTEND_AUTOMEX_TOKEN` or `FRONTEND_INFINITY_TOKEN` and configure the same value in the matching Astro server when it is available.

Run `.venv/bin/python manage.py check` to check the Django configuration and `.venv/bin/python manage.py test` for the backend test suite. Run database tests with local development credentials that can create a disposable PostgreSQL test database.

### Local password-reset email

Local Django prints email to the terminal by default. To send real reset emails as `info@automex.tech`, use Hostinger SMTP at `smtp.hostinger.com` on port `587` with STARTTLS. Set `INQUIRY_SMTP_HOST`, `INQUIRY_SMTP_PORT`, `INQUIRY_SMTP_USER` and `INQUIRY_FROM_EMAIL` in `backend/.env`. Use `info@automex.tech` for the username and sender.

Create a Hostinger app password for local development if available. From `backend/`, run the following in an interactive terminal. The input is hidden and saved to the Git-ignored `.env` with owner-only permissions.

```sh
.venv/bin/python - <<'PY'
from getpass import GetPassWarning, getpass
from pathlib import Path
import warnings
from dotenv import set_key

warnings.simplefilter("error", GetPassWarning)
password = getpass("Hostinger SMTP app password: ")
if not password.strip():
    raise SystemExit("A password is required.")
env = Path(".env")
env.chmod(0o600)
set_key(env, "INQUIRY_SMTP_PASSWORD", password)
set_key(env, "DJANGO_LOCAL_SMTP_ENABLED", "true")
PY
```

Restart the development server, then open [Forgot password](http://127.0.0.1:8000/admin/password_reset/). Enter the email address saved on an active **local** account. To receive the test in the `info@automex.tech` mailbox, use a local account with that email address. Open the reset link on the machine running the local server. Set `DJANGO_LOCAL_SMTP_ENABLED=false` and restart to return to console email.

## Staging and production settings

Run Gunicorn from `backend/` with `config.wsgi:application`. Set `DJANGO_SETTINGS_MODULE=config.settings.staging` for staging and `config.settings.production` for production. Set the database variables, a secret key, both frontend tokens, explicit allowed hosts, the HTTPS admin base URL, and any required CSRF trusted origins in the service environment. Use a dedicated database role in hosted environments. Use the appropriate PostgreSQL TLS verification mode and CA for remote connections. Let the trusted reverse proxy overwrite `X-Forwarded-Proto` and keep the Gunicorn listener private.

Run migrations, `setup_brands`, and `collectstatic` with the same settings before starting the hosted release. Serve the collected static directory through the reverse proxy and keep the media directory private. Staging uses Django's dummy mail backend. Deployment, monitoring, and recovery checks are tracked by BE-11.

Authorized media responses delegate to the [private Nginx location](deploy/nginx-private-media.conf) in staging and production. Use the same `MEDIA_ROOT` for Django and the Nginx `alias`, and retain the `internal` directive. The local settings serve authorized files and single byte ranges directly from Django. Public files and private media use separate roots.

Use the [frontend API integration guide](../packages/api-contract/FRONTEND-INTEGRATION.md) to connect Astro to this backend. The shared [fixture index and TypeScript shapes](../packages/api-contract/README.md) are in the same package.

The live API exposes pages, site settings, sitemaps, and media under `/api/v1/`. Call it from the frontend server using the matching bearer token. A newly bootstrapped local database has site and locale trees. Published page routes become available after editorial publication. Tests load representative records into their disposable database.

### Edit service and capability media

1. Create an example in **Work Demos** for the page's brand and language. Add the image or video first in the example and supply alt text, a poster, or caption tracks as applicable. A Publisher or Owner can publish the example directly.
2. Open the service or capability editor and select it under **Hero media**. On a capability, **Media on the parent service** picks a separate asset for the capability section, and **Work demos** controls the detail gallery. The capability description is shared by its section and detail page.
3. Use **Save draft** to keep changes private or **Publish** to publish the current form. An empty hero uses the published featured video on a service or the first published gallery asset on a capability. An empty parent-service placement uses the first gallery asset or the capability hero. The existing featured video and gallery data stay available in the API.

Choose an **Uploaded video** directly from **Hero media** or **Featured video** in the service editor. Use **Hero media** for the main hero, or leave it empty so **Featured video** supplies the hero. Saving creates and links a Work Demo draft in the service’s language. Open the draft from the confirmation message, add a caption and any required caption tracks or client permission, then publish it before publishing the service. Use **Play video preview** to load the clip in the picker. For faster playback startup, export MP4 files with web optimization or fast start enabled.

### Rename a media file

Select the pencil on a Media Library card, edit the title, and choose **Save title**. The file, its placements, and their captions and alternative text stay the same.

### Permanently delete content

An Owner can choose **Delete permanently** in a page, work demo, or public settings editor, or on a Media Library card. Review the affected brand, language, and child pages before confirming. Deleting a page removes its same-language descendants and old routes. Deleting a work demo removes its placements and leaves the files in the Media Library for reuse.

Deleting an uploaded image, video, or caption track also unlinks it from its work demos and site logo. Placements that lose their displayable media are cleared. An empty published demo returns to draft. A spoken clip that loses its final caption is removed from the affected demo and stays in the library. Media deletion removes the record and clears the original and rendition from private storage. If the admin reports pending file cleanup, see the [operations runbook](../operations/RUNBOOK.md#retry-media-file-cleanup).

### Draft previews and inquiry submissions

The Wagtail preview action issues a five-minute link for the matching frontend. Set `FRONTEND_AUTOMEX_PREVIEW_ORIGIN` and `FRONTEND_INFINITY_PREVIEW_ORIGIN` to the frontend origins for that environment. Local defaults are `http://127.0.0.1:4321` and `http://127.0.0.1:4322`, respectively. Staging requires explicit HTTPS origins for preview, and production defaults to the public brand origins. Its preview route exchanges the grant through `POST /api/v1/preview/` and holds it server-side for draft requests using `X-Preview-Grant`. Do not log the handoff query string. The fixture client exercises this contract locally while frontend integration is pending.

Quote submissions go to `POST /api/v1/inquiries/` with the same server-side bearer credential. Preserve the submission ID when retrying the same details. Django validates the brand and locale, checks the current source and selection, and stores the inquiry and one pending notification together. The frontend is responsible for its same-origin submission and visitor-facing validation and confirmation.
