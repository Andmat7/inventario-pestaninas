"""Deploys one stage to AWS: token secret, stack (SAM), web pages, catalog. Run it only with the cascade green

Usage: python scripts/deploy.py --stage dev
"""
import argparse
import mimetypes
import os
import secrets
import shutil
import subprocess
import sys
import time
from pathlib import Path

import boto3

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "api"))
sys.path.insert(0, str(ROOT / "scripts"))

# Only what the stores use; mockups and old versions stay out of AWS
WEB_FILES = ["entrar.html", "subir_fotos.html", "inventario_pestaninas_v6.html", "logo.png"]
WEB_FOLDERS = ["login", "fotos", "v6", "v3/shared", "v3/app", "v3/styles", "difer_styles/styles", "img"]
# The mockup login lists fake test PINs; it only makes sense without a server
EXCLUDED_FILES = {"login/app/mock_sessions.js"}
SAM_FALLBACK = Path("C:/Program Files/Amazon/AWSSAMCLI/bin/sam.cmd")


class Deployer:
    def __init__(self, stage: str):
        self.stage = stage
        self.stack_name = f"difer-{stage}"

    def deploy(self) -> str:
        self.ensure_token_secret()
        self.deploy_stack()
        outputs = self.stack_outputs()
        self.upload_web(outputs["WebBucketName"])
        self.invalidate_cache(outputs["DistributionId"])
        self.seed_catalog()
        return outputs["SiteUrl"]

    # Created once and never printed; rotating it only logs every store out
    def ensure_token_secret(self) -> None:
        ssm = boto3.client("ssm")
        name = f"/difer/{self.stage}/token_secret"
        try:
            ssm.get_parameter(Name=name)
        except ssm.exceptions.ParameterNotFound:
            ssm.put_parameter(Name=name, Value=secrets.token_urlsafe(48), Type="SecureString")
            print(f"Secreto creado en SSM: {name}")

    def deploy_stack(self) -> None:
        sam = shutil.which("sam") or str(SAM_FALLBACK)
        command = [sam, "deploy", "--template-file", "template.yaml", "--config-env", self.stage]
        subprocess.run(command, cwd=ROOT / "infra", check=True)

    def stack_outputs(self) -> dict:
        stack = boto3.client("cloudformation").describe_stacks(StackName=self.stack_name)["Stacks"][0]
        return {output["OutputKey"]: output["OutputValue"] for output in stack["Outputs"]}

    def upload_web(self, bucket: str) -> None:
        s3 = boto3.client("s3")
        for path in self.web_paths():
            key = path.relative_to(ROOT).as_posix()
            content_type = mimetypes.guess_type(path.name)[0] or "application/octet-stream"
            # Pages and scripts carry Spanish text (ñ, á), so the charset is stated instead of left to the browser
            if content_type.startswith("text/"):
                content_type += "; charset=utf-8"
            # no-cache: phones ask again on every visit (a cheap 304 when nothing changed), so a deploy shows without clearing the cache
            s3.upload_file(str(path), bucket, key, ExtraArgs={"ContentType": content_type, "CacheControl": "no-cache"})
        print(f"Páginas subidas a {bucket}")

    def web_paths(self) -> list[Path]:
        files = [ROOT / name for name in WEB_FILES]
        for folder in WEB_FOLDERS:
            files += [path for path in (ROOT / folder).rglob("*") if path.is_file() and not path.name.endswith(".md")]
        return [path for path in files if path.relative_to(ROOT).as_posix() not in EXCLUDED_FILES]

    def invalidate_cache(self, distribution_id: str) -> None:
        boto3.client("cloudfront").create_invalidation(DistributionId=distribution_id, InvalidationBatch={
            "Paths": {"Quantity": 1, "Items": ["/*"]}, "CallerReference": str(time.time())})

    def seed_catalog(self) -> None:
        os.environ.update({"STAGE": self.stage, "PHOTO_BUCKET": "", "TOKEN_SECRET": "not-used-by-seed"})
        from seed import CatalogSeeder
        from settings import Settings
        from storage.services import Services

        totals = CatalogSeeder(Services(Settings.from_environment())).seed(ROOT / "data" / "catalog.json")
        print(f"Catálogo cargado: {totals}")


def main() -> None:
    parser = argparse.ArgumentParser(description="Despliega un ambiente en AWS")
    parser.add_argument("--stage", required=True, choices=["dev", "prod"])
    stage = parser.parse_args().stage
    site_url = Deployer(stage).deploy()
    print(f"\nListo: {site_url}\nAhora crea los PINs de hoy: python scripts/daily_pins.py --stage {stage}")


if __name__ == "__main__":
    main()
