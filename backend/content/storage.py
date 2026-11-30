from uuid import uuid4

from django.core.files.storage import FileSystemStorage, storages


class PrivateMediaStorage(FileSystemStorage):
    def url(self, name):
        raise ValueError("Private media has no storage URL.")


def private_media_storage():
    return storages["private_media"]


def media_upload_path(instance, filename):
    return f"{instance.brand_id}/{uuid4().hex}.{filename.rsplit('.', 1)[-1]}"
