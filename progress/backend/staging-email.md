# Staging email for Automex

[Plan](../../plans/backend/staging-email.md)

## 2026-11-30 · MAIL-01 · Private SMTP transport verified

- Added the opt-in [Django SMTP socket backend](../../backend/config/smtp.py) and [VPS socket unit](../../backend/deploy/systemd/automation-excellence-staging-smtp.socket). The socket is owner-only and forwards to Hostinger's SMTP submission service. The default staging email backend stays in dummy mode until activation.
- Verified STARTTLS from a Docker container with `network_mode: none` using the same Django image as staging. The probe rejected a mismatched certificate hostname and rejected an attempt to configure plaintext SMTP. Compiled the modified Django modules and verified the systemd socket is active with mode `0600`.
- The existing Wagtail password-reset regression passed against a disposable PostgreSQL database with a local mail outbox.

## 2026-11-30 · MAIL-02 · Mailbox sign-in and DNS access pending

- Confirmed that the domain publishes Hostinger MX and DKIM records. The authoritative apex had no SPF TXT record. Prepared a hidden VPS prompt to verify SMTP and IMAP login before storing the app credential in an owner-only file.
- Awaiting mailbox credential entry and authenticated access to the Hostinger DNS zone. No password reset email has been sent through staging.
