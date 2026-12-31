"""S3/Spaces storage classes (canonical: docs/django-media-storage.md).

Locations come from settings (`STATIC_LOCATION` / `PUBLIC_MEDIA_LOCATION`),
which fold in `AWS_PROJECT_FOLDER` so projects can share one bucket.
"""

from django.conf import settings
from storages.backends.s3boto3 import S3Boto3Storage


class StaticStorage(S3Boto3Storage):
    """Static files (CSS, JS, images): bucket/{folder}/static/."""

    location = settings.STATIC_LOCATION
    default_acl = "public-read"


class PublicMediaStorage(S3Boto3Storage):
    """Generated/public media (deck backs, reading scenes): bucket/{folder}/media/."""

    location = settings.PUBLIC_MEDIA_LOCATION
    default_acl = "public-read"
    file_overwrite = False
