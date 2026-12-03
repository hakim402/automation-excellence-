from datetime import timedelta
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import Mock, patch

from django.core.management import call_command
from django.core.management.base import CommandError
from django.test import TestCase, override_settings

from apps.brands.models import Brand
from apps.inquiries.models import NotificationJob, OperationsAlert
from apps.operations.monitor import collect_issues, notify

from tests.inquiries.test_inquiry_workflow import NOW, saved_inquiry

PROBES = {"backend": "http://localhost/readyz/", "automex": "https://automex.example.test/en/",
          "infinity": "https://infinity.example.test/prs/"}


class MonitoringTests(TestCase):
    @classmethod
    def setUpTestData(cls):
        call_command("setup_brands", verbosity=0)
        cls.brand = Brand.objects.get(pk="infinity")

    def test_monitor_detects_outage_queue_and_backup_failures(self):
        stale = saved_inquiry(self.brand)
        failed = saved_inquiry(self.brand)
        stale.notification.due_at = NOW - timedelta(minutes=11)
        stale.notification.save(update_fields=["due_at"])
        failed.notification.status = NotificationJob.Status.FAILED
        failed.notification.save(update_fields=["status"])
        OperationsAlert.objects.create(job=failed.notification, reason="smtp_unavailable",
                                       due_at=NOW - timedelta(minutes=16))

        def response(status, data=None):
            mock = Mock(status_code=status)
            mock.json.return_value = data
            context = Mock()
            context.__enter__ = Mock(return_value=mock)
            context.__exit__ = Mock(return_value=None)
            return context

        with TemporaryDirectory() as temporary:
            Path(temporary, "pair-20261128T000000Z.cms").touch()
            with patch("apps.operations.monitor.requests.get", side_effect=[
                response(503), response(200), response(503),
            ]) as web:
                issues = collect_issues(probes=PROBES, backup_dir=temporary, now=NOW)
                self.assertEqual([entry.args[0] for entry in web.call_args_list], list(PROBES.values()))
            self.assertEqual(issues, [
                {"check": "backend", "reason": "http_503"},
                {"check": "infinity", "reason": "http_503"},
                {"check": "notification_stalled", "count": 1},
                {"check": "notification_failed", "count": 1},
                {"check": "owner_alert_stalled", "count": 1},
                {"check": "backup_freshness", "reason": "missing_or_stale"},
            ])

        with patch("apps.operations.monitor.requests.post", return_value=response(202)) as alerts:
            self.assertTrue(notify("https://alerts.example.test/monitor", "fixture-key", issues))
            payload = alerts.call_args.kwargs["json"]
            self.assertEqual(payload, {"event": "backend_monitor", "issues": issues})
            self.assertNotIn(stale.email, str(payload))
            self.assertNotIn(failed.description, str(payload))

    @override_settings(RECOVERY_MODE=True)
    def test_recovery_commands_cannot_process_notifications_or_delete_on_schedule(self):
        for command in ("run_inquiry_jobs", "sweep_inquiries"):
            with self.subTest(command=command), self.assertRaisesMessage(CommandError, "disabled in recovery mode"):
                call_command(command)
