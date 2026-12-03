import os

from django.core.management import call_command
from django.core.management.base import BaseCommand, CommandError


class Command(BaseCommand):
    help = "Write the scheduled encrypted backup pair or the independent deletion journal."

    def add_arguments(self, parser):
        parser.add_argument("--deletions-only", action="store_true")

    def handle(self, *args, **options):
        journal = options["deletions_only"]
        directory = os.getenv("DELETION_JOURNAL_DIR" if journal else "BACKUP_PAIR_DIR")
        cert = os.getenv("BACKUP_RECIPIENT_CERT")
        if not directory or not cert:
            raise CommandError("Configure the mounted backup destination and recipient certificate.")
        call_command("backup_backend", destination=directory, certificate=cert, deletions_only=journal,
                     prune=not journal, stdout=self.stdout)
