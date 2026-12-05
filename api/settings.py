"""Environment settings, read in one place so handlers never touch os.environ"""
import os
from dataclasses import dataclass
from functools import cached_property

import boto3


@dataclass(frozen=True)
class Settings:
    stage: str
    photo_bucket: str
    # Local only: the browser uploads through the local server because it cannot reach moto directly
    upload_url: str = ""
    token_secret_value: str = ""
    token_secret_parameter: str = ""

    @classmethod
    def from_environment(cls) -> "Settings":
        return cls(
            stage=os.environ["STAGE"],
            photo_bucket=os.environ["PHOTO_BUCKET"],
            upload_url=os.environ.get("UPLOAD_URL", ""),
            token_secret_value=os.environ.get("TOKEN_SECRET", ""),
            token_secret_parameter=os.environ.get("TOKEN_SECRET_PARAMETER", ""),
        )

    # In AWS the secret lives in SSM Parameter Store and is read once per Lambda start
    @cached_property
    def token_secret(self) -> str:
        if self.token_secret_value:
            return self.token_secret_value
        parameter = boto3.client("ssm").get_parameter(Name=self.token_secret_parameter, WithDecryption=True)
        return parameter["Parameter"]["Value"]
