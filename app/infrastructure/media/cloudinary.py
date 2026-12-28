"""Minimal Cloudinary upload client (signed REST upload).

Configured by the CLOUDINARY_URL environment variable
(cloudinary://<api_key>:<api_secret>@<cloud_name>), which the owner sets in
Railway. Without it, callers fall back to storing images in the database.
"""

from __future__ import annotations

import hashlib
import os
import time
from dataclasses import dataclass
from urllib.parse import urlparse

import httpx

from core.logging import get_logger

logger = get_logger(__name__)


@dataclass(frozen=True)
class CloudinaryConfig:
    cloud_name: str
    api_key: str
    api_secret: str


def cloudinary_config(env: str | None = None) -> CloudinaryConfig | None:
    raw = (env if env is not None else os.environ.get("CLOUDINARY_URL", "")).strip()
    if not raw:
        return None
    u = urlparse(raw)
    if u.scheme != "cloudinary" or not (u.hostname and u.username and u.password):
        logger.warning("cloudinary_url_invalid")
        return None
    return CloudinaryConfig(
        cloud_name=u.hostname, api_key=u.username, api_secret=u.password
    )


def sign(params: dict[str, str], api_secret: str) -> str:
    """Cloudinary signature: sorted key=value pairs, '&'-joined, + secret, SHA-1."""
    payload = "&".join(f"{k}={params[k]}" for k in sorted(params) if params[k] != "")
    return hashlib.sha1(  # noqa: S324 - Cloudinary's signing scheme
        (payload + api_secret).encode()
    ).hexdigest()


async def upload_image(
    data: bytes,
    *,
    mime: str,
    public_id: str,
    folder: str = "quantforg/academy/uploads",
    config: CloudinaryConfig | None = None,
) -> str | None:
    """Upload bytes; return the secure URL, or None if not configured or failed."""
    cfg = config or cloudinary_config()
    if cfg is None:
        return None
    params = {
        "folder": folder,
        "public_id": public_id,
        "timestamp": str(int(time.time())),
    }
    form = {**params, "api_key": cfg.api_key, "signature": sign(params, cfg.api_secret)}
    url = f"https://api.cloudinary.com/v1_1/{cfg.cloud_name}/image/upload"
    try:
        async with httpx.AsyncClient(timeout=30.0) as client:
            res = await client.post(
                url, data=form, files={"file": ("image", data, mime)}
            )
        if res.status_code >= 400:
            logger.warning("cloudinary_upload_failed", status=res.status_code)
            return None
        secure = res.json().get("secure_url")
        return str(secure) if secure else None
    except (httpx.HTTPError, ValueError) as exc:
        logger.warning("cloudinary_upload_error", error=type(exc).__name__)
        return None
