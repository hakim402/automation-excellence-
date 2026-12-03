import json
import os
import re
import subprocess
import tarfile
from datetime import UTC, datetime, timedelta
from pathlib import Path, PurePosixPath
from tempfile import TemporaryDirectory
from uuid import UUID

from django.conf import settings
from django.core.management.base import CommandError
from django.db import connection, transaction
from django.utils import timezone
from django.utils.dateparse import parse_datetime

from apps.brands.registry import SITES
from apps.content.storage import MEDIA_BACKUP_LOCK
from apps.inquiries.models import Inquiry, InquiryDeletion, NotificationJob

PAIR = re.compile(r"pair-([0-9]{8}T[0-9]{6}Z)\.cms\Z")
LEDGER = re.compile(r"deletions-([0-9]{8}T[0-9]{6}Z)\.cms\Z")


def stamp():
    return timezone.now().astimezone(UTC).strftime("%Y%m%dT%H%M%SZ")


def paired_backups(directory):
    for path in Path(directory).glob("pair-*.cms"):
        if (match := PAIR.fullmatch(path.name)) and path.is_file() and not path.is_symlink():
            try:
                yield datetime.strptime(match[1], "%Y%m%dT%H%M%SZ").replace(tzinfo=UTC), path
            except ValueError:
                continue


def postgres(command, directory, *args):
    config = connection.settings_dict
    password = config.get("PASSWORD")
    env = os.environ.copy()
    if password:
        fields = [config["HOST"] or "localhost", config["PORT"] or "5432", config["NAME"], config["USER"], password]
        escaped = [str(field).replace("\\", "\\\\").replace(":", "\\:") for field in fields]
        passfile = directory / "pgpass"
        with os.fdopen(os.open(passfile, os.O_WRONLY | os.O_CREAT | os.O_EXCL, 0o600), "w") as handle:
            handle.write(":".join(escaped) + "\n")
        env["PGPASSFILE"] = str(passfile)
        env.pop("PGPASSWORD", None)
    opts = config.get("OPTIONS", {})
    for option in ("sslmode", "sslrootcert"):
        if value := opts.get(option):
            env[f"PG{option.upper()}"] = value
    pg_bin = os.getenv("POSTGRES_BIN_DIR")
    executable = str(Path(pg_bin) / command) if pg_bin else command
    flags = ["--no-password", "--dbname", config["NAME"], "--username", config["USER"]]
    if config["HOST"]:
        flags += ["--host", config["HOST"]]
    if config["PORT"]:
        flags += ["--port", config["PORT"]]
    try:
        subprocess.run([executable, *flags, *map(str, args)], check=True, env=env)
    finally:
        if password:
            passfile.unlink()


def encrypt(source, target, certificate):
    try:
        with TemporaryDirectory(dir=target.parent, prefix=".upload-") as temporary:
            staged = Path(temporary) / "ciphertext"
            subprocess.run(["openssl", "cms", "-encrypt", "-binary", "-stream", "-aes-256-gcm",
                            "-outform", "DER", "-recip", certificate, "-keyopt", "rsa_padding_mode:oaep",
                            "-in", source, "-out", staged], check=True)
            staged.chmod(0o600)
            with staged.open("rb") as ciphertext:
                os.fsync(ciphertext.fileno())
            os.link(staged, target)
    except FileExistsError as exc:
        raise CommandError(f"A backup named {target.name} already exists.") from exc


def decrypt(source, target, certificate, key):
    subprocess.run(["openssl", "cms", "-decrypt", "-binary", "-inform", "DER",
                    "-recip", certificate, "-inkey", key, "-in", source, "-out", target], check=True)


def archive_member(member):
    if not (member.isdir() or member.isreg()):
        raise CommandError("Backup members must be regular files or directories.")
    parts = PurePosixPath(member.name).parts
    allowed = (parts == ("database.dump",) and member.isreg()) or (
        bool(parts) and parts[0] == "media" and ".." not in parts and (len(parts) > 1 or member.isdir())
    )
    if not allowed:
        raise CommandError("Unknown member in the backup pair.")
    return member


def extraction_member(member, destination):
    return tarfile.data_filter(archive_member(member), destination)


def backup_pair(destination, certificate, *, prune=False):
    destination = Path(destination).resolve(strict=True)
    media = Path(settings.MEDIA_ROOT).resolve(strict=True)
    if destination.is_relative_to(media):
        raise CommandError("Keep the backup destination outside the media directory.")
    target = destination / f"pair-{stamp()}.cms"
    with TemporaryDirectory(prefix="automex-backup-") as temporary:
        staging = Path(temporary)
        dump = staging / "database.dump"
        archive = staging / "pair.tar"
        with transaction.atomic():
            with connection.cursor() as cursor:
                cursor.execute("SELECT pg_advisory_xact_lock_shared(%s)", [MEDIA_BACKUP_LOCK])
            postgres("pg_dump", staging, "--format=custom", "--file", dump)
            with tarfile.open(archive, "w") as pair:
                pair.add(dump, arcname="database.dump", filter=archive_member)
                pair.add(media, arcname="media", filter=archive_member)
        encrypt(archive, target, certificate)
    if prune:
        cutoff = timezone.now() - timedelta(days=30)
        for created, path in paired_backups(destination):
            if created < cutoff:
                path.unlink()
    return target


def export_deletions(destination, certificate):
    destination = Path(destination).resolve(strict=True)
    target = destination / f"deletions-{stamp()}.cms"
    with TemporaryDirectory(prefix="automex-deletions-") as temporary:
        source = Path(temporary) / "deletions.json"
        deleted = InquiryDeletion.objects.order_by("inquiry_id").values_list("inquiry_id", "brand_id", "deleted_at", "reason")
        source.write_text(json.dumps({"inquiries": [
            {"id": str(pk), "brand": brand, "deletedAt": date.isoformat(), "reason": reason}
            for pk, brand, date, reason in deleted.iterator()
        ]}))
        encrypt(source, target, certificate)
    return target


def read_deletions(sources, staging, certificate, key):
    journal = {}
    for source in sources:
        if not LEDGER.fullmatch(Path(source).name):
            raise CommandError("Unexpected deletion journal file name.")
        recovered = staging / "deletions.json"
        decrypt(source, recovered, certificate, key)
        payload = json.loads(recovered.read_text())
        if not isinstance(payload, dict) or set(payload) != {"inquiries"} or not isinstance(payload["inquiries"], list):
            raise CommandError("Invalid deletion journal.")
        for row in payload["inquiries"]:
            if not isinstance(row, dict) or set(row) != {"id", "brand", "deletedAt", "reason"} or not all(
                isinstance(value, str) for value in row.values()
            ):
                raise CommandError("Invalid deletion journal entry.")
            date = parse_datetime(row["deletedAt"])
            if not date or timezone.is_naive(date) or row["brand"] not in SITES or row["reason"] not in InquiryDeletion.Reason.values:
                raise CommandError("Invalid deletion journal entry.")
            pk = UUID(row["id"])
            deletion = InquiryDeletion(inquiry_id=pk, brand_id=row["brand"], deleted_at=date, reason=row["reason"])
            previous = journal.setdefault(pk, deletion)
            if (previous.brand_id, previous.deleted_at, previous.reason) != (deletion.brand_id, date, deletion.reason):
                raise CommandError("Conflicting deletion journal entries.")
    return journal


def restore_pair(pair, journals, certificate, key):
    if not PAIR.fullmatch(Path(pair).name):
        raise CommandError("Unexpected backup pair file name.")
    if not settings.RECOVERY_MODE or not journals:
        raise CommandError("Use recovery settings and supply the independent deletion journal.")
    media = Path(settings.MEDIA_ROOT)
    if not media.is_absolute() or (media.exists() and (not media.is_dir() or any(media.iterdir()))):
        raise CommandError("The recovery media path must be absolute and empty.")
    if connection.introspection.table_names():
        raise CommandError("The recovery database must be empty.")
    media.parent.mkdir(parents=True, exist_ok=True)
    with TemporaryDirectory(dir=media.parent, prefix="automex-restore-") as temporary:
        staging = Path(temporary)
        journal = read_deletions(journals, staging, certificate, key)
        archive = staging / "pair.tar"
        decrypt(pair, archive, certificate, key)
        with tarfile.open(archive, mode="r:") as handles:
            handles.extractall(staging, filter=extraction_member)
        recovered_media = staging / "media"
        dump = staging / "database.dump"
        if not dump.is_file() or not recovered_media.is_dir():
            raise CommandError("The backup must contain both the PostgreSQL dump and the media tree.")
        connection.close()
        postgres("pg_restore", staging, "--single-transaction", "--no-owner", "--no-privileges", dump)
        with transaction.atomic():
            removed = 0
            ids = list(journal)
            for start in range(0, len(ids), 1000):
                batch = ids[start:start + 1000]
                restored = Inquiry.objects.filter(pk__in=batch)
                if any(journal[pk].brand_id != brand for pk, brand in restored.values_list("pk", "brand_id")):
                    raise CommandError("A deletion journal entry does not match the restored inquiry brand.")
                removed += restored.count()
                restored.delete()
                InquiryDeletion.objects.bulk_create([journal[pk] for pk in batch], ignore_conflicts=True)
        recovered_media.rename(media)
    return removed, NotificationJob.objects.filter(status=NotificationJob.Status.PENDING).count()
