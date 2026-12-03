from django.conf import settings
from django.core.management.base import BaseCommand, CommandError

from apps.content.deletion import purge_media_deletion
from apps.content.models import PendingMediaDeletion


class Command(BaseCommand):
    help = "Retry permanent removal of files for deleted Media Library records."

    def handle(self, *args, **options):
        if settings.RECOVERY_MODE:
            raise CommandError("Media file cleanup is disabled in recovery mode.")
        ids = list(PendingMediaDeletion.objects.order_by("pk").values_list("pk", flat=True))
        completed = sum(purge_media_deletion(pk) for pk in ids)
        self.stdout.write(f"Completed {completed} media deletions.")
        if completed != len(ids):
            raise CommandError("Some files could not be removed. Check private media storage and retry.")
