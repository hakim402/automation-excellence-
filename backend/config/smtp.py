from functools import partial
import smtplib
import socket

from django.conf import settings
from django.core.exceptions import ImproperlyConfigured
from django.core.mail.backends.smtp import EmailBackend


class UnixSocketSMTP(smtplib.SMTP):
    def __init__(self, *args, socket_path, **kwargs):
        self.socket_path = socket_path
        super().__init__(*args, **kwargs)

    def _get_socket(self, host, port, timeout):
        connection = socket.socket(socket.AF_UNIX, socket.SOCK_STREAM)
        try:
            connection.settimeout(timeout)
            connection.connect(self.socket_path)
        except (OSError, ValueError):
            connection.close()
            raise
        return connection


class UnixSocketEmailBackend(EmailBackend):
    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        if not self.use_tls or self.use_ssl:
            raise ImproperlyConfigured("The SMTP socket backend requires STARTTLS.")

    @property
    def connection_class(self):
        # smtplib still uses the configured SMTP hostname for STARTTLS verification.
        return partial(UnixSocketSMTP, socket_path=settings.EMAIL_SMTP_SOCKET)
