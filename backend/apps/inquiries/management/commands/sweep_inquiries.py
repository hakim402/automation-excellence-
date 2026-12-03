from django.conf import settings
from django.core.management.base import BaseCommand, CommandError

from apps.inquiries.workflow import sweep_retention


class Command(BaseCommand):
    help = "Delete expired closed inquiries, flag inactive open inquiries, and expire receipts."

    def handle(self, *args, **options):
        if settings.RECOVERY_MODE:
            raise CommandError("Retention jobs are disabled in recovery mode.")
        deleted, flagged = sweep_retention()
        self.stdout.write(f"Deleted {deleted} expired inquiries and flagged {flagged} inactive inquiries.")
