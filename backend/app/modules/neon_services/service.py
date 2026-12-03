import hashlib
import hmac
import json
from typing import Any, Dict, Optional
import boto3
from botocore.config import Config
import httpx
from sqlalchemy import text
from sqlalchemy.ext.asyncio import AsyncSession
from app.core.config import settings
from app.core.errors import ValidationError


class NeonServices:
    def __init__(self, db: AsyncSession):
        self.db = db

    async def postgres_status(self) -> Dict[str, Any]:
        row = (
            await self.db.execute(
                text("SELECT current_database() AS db_name, version() AS pg_version")
            )
        ).mappings().one()
        return {
            "status": "connected",
            "database": row["db_name"],
            "version": row["pg_version"],
            "branch": settings.NEON_BRANCH,
            "branch_id": settings.NEON_BRANCH_ID,
        }

    def _get_s3_client(self):
        if not settings.AWS_ENDPOINT_URL_S3 or not settings.AWS_ACCESS_KEY_ID or not settings.AWS_SECRET_ACCESS_KEY:
            raise ValidationError("Neon Object Storage env vars are not configured")
        return boto3.client(
            "s3",
            endpoint_url=settings.AWS_ENDPOINT_URL_S3,
            aws_access_key_id=settings.AWS_ACCESS_KEY_ID,
            aws_secret_access_key=settings.AWS_SECRET_ACCESS_KEY,
            region_name=settings.AWS_REGION,
            config=Config(s3={"addressing_style": "path"}),
        )

    def storage_list(self, prefix: str = "") -> Dict[str, Any]:
        s3 = self._get_s3_client()
        resp = s3.list_objects_v2(Bucket=settings.NEON_STORAGE_BUCKET, Prefix=prefix, MaxKeys=50)
        objects = [
            {"key": o["Key"], "size": o["Size"], "last_modified": o["LastModified"].isoformat()}
            for o in resp.get("Contents", [])
        ]
        return {"bucket": settings.NEON_STORAGE_BUCKET, "count": len(objects), "objects": objects}

    def storage_upload_bytes(self, key: str, content: bytes, content_type: str = "application/octet-stream") -> Dict[str, Any]:
        s3 = self._get_s3_client()
        s3.put_object(
            Bucket=settings.NEON_STORAGE_BUCKET,
            Key=key,
            Body=content,
            ContentType=content_type,
        )
        head = s3.head_object(Bucket=settings.NEON_STORAGE_BUCKET, Key=key)
        return {
            "status": "uploaded",
            "bucket": settings.NEON_STORAGE_BUCKET,
            "key": key,
            "size": head["ContentLength"],
        }

    def storage_read_text(self, key: str) -> Dict[str, Any]:
        s3 = self._get_s3_client()
        obj = s3.get_object(Bucket=settings.NEON_STORAGE_BUCKET, Key=key)
        body = obj["Body"].read().decode("utf-8", errors="replace")
        return {"bucket": settings.NEON_STORAGE_BUCKET, "key": key, "content": body}

    def storage_delete(self, key: str) -> Dict[str, Any]:
        s3 = self._get_s3_client()
        s3.delete_object(Bucket=settings.NEON_STORAGE_BUCKET, Key=key)
        return {"status": "deleted", "bucket": settings.NEON_STORAGE_BUCKET, "key": key}

    async def ai_gateway_models(self) -> Dict[str, Any]:
        if not settings.NEON_AI_GATEWAY_BASE_URL or not settings.NEON_AI_GATEWAY_TOKEN:
            raise ValidationError("Neon AI Gateway env vars are not configured")
        url = f"{settings.NEON_AI_GATEWAY_BASE_URL.rstrip('/')}/v1/models"
        async with httpx.AsyncClient(timeout=15.0) as client:
            resp = await client.get(
                url,
                headers={"Authorization": f"Bearer {settings.NEON_AI_GATEWAY_TOKEN}"},
            )
            data = resp.json() if resp.headers.get("content-type", "").startswith("application/json") else {"raw": resp.text}
            return {
                "status_code": resp.status_code,
                "base_url": settings.NEON_AI_GATEWAY_BASE_URL,
                "models_count": len(data.get("data", [])) if isinstance(data, dict) else 0,
                "response": data,
            }

    async def ai_gateway_chat(self, prompt: str, model: str = "gpt-5-mini") -> Dict[str, Any]:
        if not settings.NEON_AI_GATEWAY_BASE_URL or not settings.NEON_AI_GATEWAY_TOKEN:
            raise ValidationError("Neon AI Gateway env vars are not configured")
        url = f"{settings.NEON_AI_GATEWAY_BASE_URL.rstrip('/')}/v1/chat/completions"
        async with httpx.AsyncClient(timeout=30.0) as client:
            resp = await client.post(
                url,
                headers={
                    "Authorization": f"Bearer {settings.NEON_AI_GATEWAY_TOKEN}",
                    "Content-Type": "application/json",
                },
                json={
                    "model": model,
                    "messages": [{"role": "user", "content": prompt}],
                },
            )
            data = resp.json() if resp.headers.get("content-type", "").startswith("application/json") else {"raw": resp.text}
            return {"status_code": resp.status_code, "data": data}

    async def functions_ping(self, function_slug: str = "hello") -> Dict[str, Any]:
        if not settings.NEON_BRANCH_ID or not settings.NEON_FUNCTION_HOST_SUFFIX:
            raise ValidationError("Neon Functions env vars are not configured")
        suffix = settings.NEON_FUNCTION_HOST_SUFFIX
        if not suffix.startswith("."):
            suffix = "." + suffix
        fn_url = f"https://{settings.NEON_BRANCH_ID}-{function_slug}{suffix}/"
        async with httpx.AsyncClient(timeout=15.0) as client:
            resp = await client.get(fn_url)
            return {
                "url": fn_url,
                "status_code": resp.status_code,
                "body": resp.text,
            }

    def realtime_status(self) -> Dict[str, Any]:
        configured = bool(settings.NEON_REALTIME_URL and settings.NEON_REALTIME_SECRET)
        sample_sig: Optional[str] = None
        if settings.NEON_REALTIME_SECRET:
            payload = json.dumps({"sql": "SELECT 1", "branch": settings.NEON_BRANCH_ID}).encode("utf-8")
            sample_sig = hmac.new(
                settings.NEON_REALTIME_SECRET.encode("utf-8"),
                payload,
                hashlib.sha256,
            ).hexdigest()[:16]
        return {
            "configured": configured,
            "url": settings.NEON_REALTIME_URL,
            "branch_id": settings.NEON_BRANCH_ID,
            "seal_ready": sample_sig is not None,
            "sample_seal_prefix": sample_sig,
        }
