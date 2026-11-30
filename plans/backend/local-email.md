# Local password-reset email

Let developers opt in to real SMTP for the shared local Wagtail admin. Configure this checkout to send from `info@automex.tech` through Hostinger with STARTTLS. Use the local account email as the reset recipient and a reset URL on the local admin origin. [ADM-05 and ADM-07](../../requirements/WEBSITE-REQUIREMENTS.md)

1. **LOCAL-MAIL-01 — Configure local SMTP and secure credential entry.** Keep console email as the default. Add the nonsecret Hostinger settings to the ignored local environment and document a hidden prompt for storing the app password with owner-only permissions. Verify the default and opt-in backend settings, certificate-verified SMTP reachability, and the existing password-reset workflow on disposable PostgreSQL. **Status** Complete. Live delivery awaits local app password entry.
