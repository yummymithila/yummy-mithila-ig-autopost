"""Official LinkedIn Company Page Publisher (Posts, Images & Videos API).
Uses required Linkedin-Version & X-Restli-Protocol-Version headers.
"""
import os
import time
import requests

LINKEDIN_VERSION = os.environ.get("LINKEDIN_API_VERSION", "202611").strip()
API_BASE = "https://api.linkedin.com/rest"
CHUNK_SIZE = 4 * 1024 * 1024  # 4 MB safe multipart chunk size


def _headers(token: str, content_type: str | None = "application/json") -> dict:
    h = {
        "Authorization": f"Bearer {token}",
        "Linkedin-Version": LINKEDIN_VERSION,
        "X-Restli-Protocol-Version": "2.0.0",
    }
    if content_type:
        h["Content-Type"] = content_type
    return h


def _org_urn(org_id: str) -> str:
    org_id = org_id.strip()
    return org_id if org_id.startswith("urn:li:organization:") else f"urn:li:organization:{org_id}"


def _wait_until_available(asset_endpoint: str, asset_urn: str, token: str, max_wait: int = 180) -> None:
    encoded = requests.utils.quote(asset_urn, safe="")
    url = f"{API_BASE}/{asset_endpoint}/{encoded}"
    deadline = time.time() + max_wait
    while time.time() < deadline:
        resp = requests.get(url, headers=_headers(token, content_type=None), timeout=30)
        if resp.status_code == 200:
            status = resp.json().get("status", "")
            if status == "AVAILABLE":
                return
            if status in ("PROCESSING_FAILED", "DELETED"):
                raise RuntimeError(f"LinkedIn asset {asset_urn} failed with status={status}: {resp.text}")
        time.sleep(5)
    raise TimeoutError(f"Timed out waiting for LinkedIn asset {asset_urn} to become AVAILABLE")


def upload_image(image_path: str, org_id: str, token: str) -> str:
    init_resp = requests.post(
        f"{API_BASE}/images?action=initializeUpload",
        headers=_headers(token),
        json={"initializeUploadRequest": {"owner": _org_urn(org_id)}},
        timeout=30,
    )
    if init_resp.status_code not in (200, 201):
        raise RuntimeError(f"LinkedIn image init failed ({init_resp.status_code}): {init_resp.text}")
    val = init_resp.json()["value"]
    upload_url = val["uploadUrl"]
    image_urn = val["image"]

    with open(image_path, "rb") as f:
        put_resp = requests.put(
            upload_url,
            headers={"Authorization": f"Bearer {token}", "Content-Type": "application/octet-stream"},
            data=f.read(),
            timeout=120,
        )
    if put_resp.status_code not in (200, 201):
        raise RuntimeError(f"LinkedIn image upload failed ({put_resp.status_code}): {put_resp.text}")
    _wait_until_available("images", image_urn, token, max_wait=90)
    return image_urn


def upload_video(video_path: str, org_id: str, token: str) -> str:
    file_size = os.path.getsize(video_path)
    init_resp = requests.post(
        f"{API_BASE}/videos?action=initializeUpload",
        headers=_headers(token),
        json={
            "initializeUploadRequest": {
                "owner": _org_urn(org_id),
                "fileSizeBytes": file_size,
                "uploadCaptions": False,
                "uploadThumbnail": False,
            }
        },
        timeout=30,
    )
    if init_resp.status_code not in (200, 201):
        raise RuntimeError(f"LinkedIn video init failed ({init_resp.status_code}): {init_resp.text}")
    val = init_resp.json()["value"]
    video_urn = val["video"]
    upload_token = val.get("uploadToken", "")
    instructions = val.get("uploadInstructions", [])

    etags = []
    with open(video_path, "rb") as f:
        for part in instructions:
            first_b = int(part["firstByte"])
            last_b = int(part["lastByte"])
            f.seek(first_b)
            chunk = f.read(last_b - first_b + 1)
            put_resp = requests.put(
                part["uploadUrl"],
                headers={"Content-Type": "application/octet-stream"},
                data=chunk,
                timeout=180,
            )
            if put_resp.status_code not in (200, 201):
                raise RuntimeError(f"LinkedIn video part upload failed ({put_resp.status_code}): {put_resp.text}")
            etag = put_resp.headers.get("etag") or put_resp.headers.get("ETag")
            if not etag:
                raise RuntimeError("Missing ETag header from LinkedIn video part upload")
            etags.append(etag.strip('"'))

    fin_resp = requests.post(
        f"{API_BASE}/videos?action=finalizeUpload",
        headers=_headers(token),
        json={
            "finalizeUploadRequest": {
                "video": video_urn,
                "uploadToken": upload_token,
                "uploadedPartIds": etags,
            }
        },
        timeout=60,
    )
    if fin_resp.status_code not in (200, 201):
        raise RuntimeError(f"LinkedIn video finalize failed ({fin_resp.status_code}): {fin_resp.text}")
    _wait_until_available("videos", video_urn, token, max_wait=240)
    return video_urn


def publish_post(commentary: str, media_urn: str, org_id: str, token: str) -> str:
    payload = {
        "author": _org_urn(org_id),
        "commentary": commentary,
        "visibility": "PUBLIC",
        "distribution": {
            "feedDistribution": "MAIN_FEED",
            "targetEntities": [],
            "thirdPartyDistributionChannels": [],
        },
        "lifecycleState": "PUBLISHED",
        "isReshareDisabledByAuthor": False,
        "content": {"media": {"id": media_urn}},
    }
    resp = requests.post(f"{API_BASE}/posts", headers=_headers(token), json=payload, timeout=45)
    if resp.status_code not in (200, 201):
        raise RuntimeError(f"LinkedIn post publish failed ({resp.status_code}): {resp.text}")
    post_id = resp.headers.get("x-restli-id", "published")
    print(f"[linkedin] Published post: {post_id}")
    return post_id
