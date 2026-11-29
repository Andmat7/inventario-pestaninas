"""S3 bucket with the original photos: signed upload forms, size checks and the public path served by CloudFront"""
import boto3
from botocore.exceptions import ClientError

from errors import UploadNotFound
from models.photo import MAX_PHOTO_BYTES, PhotoUpload
from settings import Settings

# Objects live under photos/ so CloudFront can send /photos/* straight to this bucket
OBJECT_PREFIX = "photos/"
UPLOAD_FORM_SECONDS = 300


class PhotoBucket:
    def __init__(self, settings: Settings):
        self.settings = settings
        self.client = boto3.client("s3")

    def create_upload_form(self, upload: PhotoUpload, photo_key: str) -> dict:
        form = self.client.generate_presigned_post(
            Bucket=self.settings.photo_bucket,
            Key=OBJECT_PREFIX + photo_key,
            Fields={"Content-Type": upload.content_type},
            Conditions=[{"Content-Type": upload.content_type}, ["content-length-range", 1, MAX_PHOTO_BYTES]],
            ExpiresIn=UPLOAD_FORM_SECONDS,
        )
        return {"url": self.settings.upload_url or form["url"], "fields": form["fields"]}

    def photo_details(self, photo_key: str) -> tuple[int, str]:
        """(size in bytes, content type) of an uploaded photo, read from S3 itself and not from the phone"""
        try:
            head = self.client.head_object(Bucket=self.settings.photo_bucket, Key=OBJECT_PREFIX + photo_key)
        except ClientError as error:
            raise UploadNotFound() from error
        return head["ContentLength"], head.get("ContentType", "")

    def read_photo(self, photo_key: str) -> tuple[bytes, str]:
        """Local server only: in AWS CloudFront serves the photos"""
        try:
            stored = self.client.get_object(Bucket=self.settings.photo_bucket, Key=OBJECT_PREFIX + photo_key)
        except ClientError as error:
            raise UploadNotFound() from error
        return stored["Body"].read(), stored.get("ContentType", "application/octet-stream")


def photo_url(photo_key: str) -> str:
    # Relative on purpose: the page, the API and the photos share one origin (CloudFront or the local server)
    return f"/photos/{photo_key}"
