import subprocess
import tarfile

from django.core.management.base import BaseCommand, CommandError

from apps.operations.backup import restore_pair


class Command(BaseCommand):
    help = "Restore an encrypted pair into an empty isolated database and media path."

    def add_arguments(self, parser):
        parser.add_argument("--pair", required=True)
        parser.add_argument("--journal", action="append", required=True)
        parser.add_argument("--certificate", required=True)
        parser.add_argument("--private-key", required=True)

    def handle(self, *args, **options):
        try:
            removed, pending = restore_pair(
                options["pair"], options["journal"], options["certificate"], options["private_key"],
            )
        except (OSError, subprocess.CalledProcessError, ValueError, tarfile.TarError) as exc:
            raise CommandError("Restore failed. Keep the recovery instance isolated for inspection.") from exc
        self.stdout.write(f"Purged {removed} restored inquiries with later deletions.")
        self.stdout.write(f"Pending notifications requiring review: {pending}.")
