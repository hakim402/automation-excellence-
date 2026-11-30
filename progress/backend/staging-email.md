# Staging email for Automex

[Plan](../../plans/backend/staging-email.md)

## 2026-11-30 · MAIL-01 · Private SMTP transport verified

- Added the opt-in [Django SMTP socket backend](../../backend/config/smtp.py) and [VPS socket unit](../../backend/deploy/systemd/automation-excellence-staging-smtp.socket). The socket is owner-only and forwards to Hostinger's SMTP submission service. The default staging email backend stays in dummy mode until activation.
- Verified STARTTLS from a Docker container with `network_mode: none` using the same Django image as staging. The probe rejected a mismatched certificate hostname and rejected an attempt to configure plaintext SMTP. Compiled the modified Django modules and verified the systemd socket is active with mode `0600`.
- The existing Wagtail password-reset regression passed against a disposable PostgreSQL database with a local mail outbox.

## 2026-11-30 · MAIL-02 · Mailbox authenticated, SPF pending

- Confirmed that the domain publishes Hostinger MX and DKIM records. The authoritative apex had no SPF TXT record. Prepared a hidden VPS prompt to verify SMTP and IMAP login before storing the app credential in an owner-only file.
- The owner entered the app credential on the VPS. Verified Hostinger SMTP and IMAP authentication, and confirmed the credential file uses mode `0600`. Both authoritative nameservers still lacked the apex SPF record. No authenticated Hostinger DNS tab was available. The missing Hostinger record is `v=spf1 include:_spf.mail.hostinger.com ~all`.

## 2026-11-30 · MAIL-03 · Staging reset email received and verified

- Backed up `automex_infinity_db` on the VPS and read the full PostgreSQL archive before activation. Deployed `e104de82d7cfa82d8d141dd5b7d17aad96820461` with the private SMTP socket. Retained the prior image and Compose configuration. No migrations were pending. Verified the isolated web container is healthy, the public admin login is available, and private HTTPS readiness returns 200.
- Submitted the public Wagtail reset form for a disposable account linked to `info@automex.tech`. Verified that the message was addressed to and received from `info@automex.tech` in Hostinger's inbox. The link opened the valid HTTPS reset form. Removed the disposable account after the test. The existing Owner accounts were preserved.
