from django.core.management.base import BaseCommand
from django.db.models import Q
from django.utils.timezone import now

from apps.brands.models import AdminLoginAttempt


class Command(BaseCommand):
    help = "Remove expired admin sign-in throttle records."

    def handle(self, *args, **options):
        timestamp = now()
        deleted, _ = AdminLoginAttempt.objects.filter(window_ends_at__lte=timestamp).filter(
            Q(retry_at__isnull=True) | Q(retry_at__lte=timestamp),
        ).delete()
        self.stdout.write(f"Removed {deleted} expired sign-in records.")
