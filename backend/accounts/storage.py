"""Where private uploads are kept: identity photos, deposit receipts, profile
pictures and staff email attachments.

They go in the database, not in a folder. Hosts such as Render give the app a
temporary disk that is wiped at every deploy or restart, which left records
pointing at files that no longer existed. Nothing here has a public address:
a file can only be seen through a view that checks permission first.
"""

from django.apps import apps
from django.conf import settings
from django.core.files.base import ContentFile
from django.core.files.storage import FileSystemStorage


class PrivateStorage(FileSystemStorage):
    """Keeps files in the StoredFile table.

    Files saved to the private folder by earlier versions can still be read and
    deleted, if that folder still has them.
    """

    @property
    def _files(self):
        return apps.get_model('accounts', 'StoredFile').objects

    def _save(self, name, content):
        name = str(name).replace('\\', '/')
        content.seek(0)
        self._files.create(name=name, data=content.read())
        return name

    def _open(self, name, mode='rb'):
        if mode != 'rb':
            raise ValueError('Private files are read only.')
        data = self._files.filter(name=name).values_list('data', flat=True).first()
        if data is None:
            return super()._open(name, mode)  # FileNotFoundError when it is not there either
        return ContentFile(bytes(data), name=name)

    def exists(self, name):
        return self._files.filter(name=name).exists() or super().exists(name)

    def delete(self, name):
        self._files.filter(name=name).delete()
        super().delete(name)

    def size(self, name):
        with self.open(name) as handle:
            return handle.size

    def url(self, name):
        raise ValueError('Private files have no public address.')


def get_private_storage():
    return PrivateStorage(location=settings.PRIVATE_MEDIA_ROOT)
