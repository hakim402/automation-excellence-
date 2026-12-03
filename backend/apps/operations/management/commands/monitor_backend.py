import os
from urllib.parse import urlsplit

import requests
from django.core.management.base import BaseCommand, CommandError

from apps.operations.monitor import PUBLIC_BRANDS, collect_issues, notify


def configured(name, schemes):
    value = os.getenv(name, "")
    parts = urlsplit(value)
    if parts.scheme not in schemes or not parts.hostname or parts.username:
        raise CommandError(f"Configure a valid {name}.")
    return value


class Command(BaseCommand):
    help = "Probe backend, public URLs, notification jobs and paired backups."

    def handle(self, *args, **options):
        probes = {"backend": configured("BACKEND_READY_URL", {"http", "https"})}
        probes.update({brand: configured(f"PUBLIC_{brand.upper()}_PROBE_URL", {"https"}) for brand in PUBLIC_BRANDS})
        target = configured("MONITOR_WEBHOOK_URL", {"https"})
        directory = os.getenv("BACKUP_PAIR_DIR")
        if not directory:
            raise CommandError("Configure BACKUP_PAIR_DIR.")
        issues = collect_issues(probes=probes, backup_dir=directory)
        if not issues:
            self.stdout.write("All backend monitor checks are healthy.")
            return
        try:
            delivered = notify(target, os.getenv("MONITOR_WEBHOOK_TOKEN", ""), issues)
        except requests.RequestException:
            delivered = False
        self.stdout.write("Failed checks: " + ", ".join(issue["check"] for issue in issues))
        if not delivered:
            raise CommandError("The operations monitor webhook did not accept the alert.")
        raise CommandError("The operations monitor webhook accepted the failure alert.")
