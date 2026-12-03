from django.conf import settings
from django.core.management.base import BaseCommand, CommandError

from apps.inquiries.delivery import alert_one, deliver_one


class Command(BaseCommand):
    help = "Process due inquiry email jobs and independent operations alerts."

    def add_arguments(self, parser):
        parser.add_argument("--limit", type=int, default=25)

    def handle(self, *args, **options):
        if settings.RECOVERY_MODE:
            raise CommandError("Inquiry delivery is disabled in recovery mode.")
        limit = options["limit"]
        if not 1 <= limit <= 250:
            raise CommandError("Choose a limit between 1 and 250.")
        emails = 0
        alerts = 0
        for _ in range(limit):
            if not deliver_one():
                break
            emails += 1
        for _ in range(limit):
            if not alert_one():
                break
            alerts += 1
        self.stdout.write(f"Processed {emails} notification jobs and {alerts} operations alerts.")
