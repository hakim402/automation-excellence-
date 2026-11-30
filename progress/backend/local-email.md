# Local password-reset email

[Plan](../../plans/backend/local-email.md)

## 2026-11-30 · LOCAL-MAIL-01 · Local SMTP configuration ready

- Added opt-in SMTP to [local Django settings](../../backend/config/settings/local.py). Saved Hostinger's SMTP host, port and mailbox address in the ignored local `.env` with mode `0600`. [The local setup guide](../../backend/README.md#local-password-reset-email) shows how to enter the app password using a hidden terminal prompt.
- Verified the default console backend, opt-in Django SMTP backend, literal dotenv password parsing, and a certificate-verified STARTTLS connection to Hostinger. The existing Wagtail password-reset regression passed on a disposable local PostgreSQL database.
- Added an active, unprivileged `local-mail-test` account addressed to `info@automex.tech` in the loopback development database. Real SMTP authentication and reset delivery from this machine await the owner's app password entry.
