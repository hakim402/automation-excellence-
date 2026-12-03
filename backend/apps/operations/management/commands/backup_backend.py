import subprocess

from django.core.management.base import BaseCommand, CommandError

from apps.operations.backup import backup_pair, export_deletions


class Command(BaseCommand):
    help = "Write an encrypted paired backup or export the independent inquiry deletion journal."

    def add_arguments(self, parser):
        parser.add_argument("--destination", required=True)
        parser.add_argument("--certificate", required=True)
        parser.add_argument("--deletions-only", action="store_true")
        parser.add_argument("--prune", action="store_true", help="Prune pairs older than 30 days after a successful backup.")

    def handle(self, *args, **options):
        try:
            if options["deletions_only"]:
                if options["prune"]:
                    raise CommandError("Pruning applies only to backup pairs.")
                target = export_deletions(options["destination"], options["certificate"])
            else:
                target = backup_pair(options["destination"], options["certificate"], prune=options["prune"])
        except (OSError, subprocess.CalledProcessError) as exc:
            raise CommandError("Backup failed. Check database tools, the destination, and the encryption certificate.") from exc
        self.stdout.write(target.name)
