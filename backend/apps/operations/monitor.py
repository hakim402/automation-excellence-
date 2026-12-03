from datetime import timedelta

import requests
from django.db import DatabaseError
from django.utils import timezone

from apps.inquiries.models import NotificationJob, OperationsAlert

from .backup import paired_backups

PUBLIC_BRANDS = ("automex", "infinity")


def collect_issues(*, probes, backup_dir, now=None):
    now = now or timezone.now()
    issues = []
    for name, url in probes.items():
        try:
            with requests.get(url, timeout=8, allow_redirects=False, stream=True) as response:
                if response.status_code != 200:
                    issues.append({"check": name, "reason": f"http_{response.status_code}"})
                elif name == "backend" and response.json().get("status") != "ready":
                    issues.append({"check": name, "reason": "not_ready"})
        except (requests.RequestException, ValueError, AttributeError):
            issues.append({"check": name, "reason": "unreachable"})

    try:
        queue = NotificationJob.objects
        stalled = queue.filter(status=NotificationJob.Status.PENDING, due_at__lt=now - timedelta(minutes=10)).count()
        failed = queue.filter(status=NotificationJob.Status.FAILED).count()
        unsent = OperationsAlert.objects.filter(delivered_at__isnull=True, due_at__lt=now - timedelta(minutes=15)).count()
        for name, count in (("notification_stalled", stalled), ("notification_failed", failed), ("owner_alert_stalled", unsent)):
            if count:
                issues.append({"check": name, "count": count})
    except DatabaseError:
        issues.append({"check": "database", "reason": "unavailable"})

    try:
        newest = max((created for created, _ in paired_backups(backup_dir) if created <= now), default=None)
    except OSError:
        newest = None
    if newest is None or newest < now - timedelta(hours=26):
        issues.append({"check": "backup_freshness", "reason": "missing_or_stale"})
    return issues


def notify(url, token, issues):
    headers = {"Authorization": f"Bearer {token}"} if token else {}
    with requests.post(url, headers=headers, json={"event": "backend_monitor", "issues": issues},
                       timeout=10, allow_redirects=False) as response:
        return 200 <= response.status_code < 300
