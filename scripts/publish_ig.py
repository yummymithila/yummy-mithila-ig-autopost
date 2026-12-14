"""Publish Posts, Reels, and Stories to Instagram via Meta Graph API."""
import os
import time
import requests

GRAPH_BASE = "https://graph.facebook.com/v21.0"


def wait_for_public_url(url: str, max_wait_sec: int = 90) -> None:
    """Wait until GitHub raw URL is live and serving HTTP 200."""
    deadline = time.time() + max_wait_sec
    while time.time() < deadline:
        try:
            r = requests.head(url, timeout=15, allow_redirects=True)
            if r.status_code == 200:
                print(f"[publish_ig] Public media URL ready: {url}")
                return
        except Exception:
            pass
        time.sleep(5)
    raise RuntimeError(f"Media URL did not become reachable in time: {url}")


def _poll_container(creation_id: str, token: str, timeout_sec: int = 180) -> None:
    deadline = time.time() + timeout_sec
    while time.time() < deadline:
        r = requests.get(
            f"{GRAPH_BASE}/{creation_id}",
            params={"fields": "status_code,status", "access_token": token},
            timeout=20,
        )
        data = r.json()
        code = data.get("status_code")
        print(f"[publish_ig] Container {creation_id} status: {code}")
        if code == "FINISHED":
            return
        if code in ("ERROR", "EXPIRED"):
            raise RuntimeError(f"Instagram media container failed: {data}")
        time.sleep(6)
    raise RuntimeError(f"Timed out waiting for Instagram container {creation_id}")


def publish_to_instagram(
    media_url: str,
    mode: str,
    is_video: bool,
    caption: str = "",
) -> str:
    ig_id = os.environ["IG_ACCOUNT_ID"].strip()
    token = os.environ["IG_ACCESS_TOKEN"].strip()

    wait_for_public_url(media_url)

    payload = {"access_token": token}
    if mode == "story":
        payload["media_type"] = "STORIES"
        if is_video:
            payload["video_url"] = media_url
        else:
            payload["image_url"] = media_url
    else:
        if is_video:
            payload["media_type"] = "REELS"
            payload["video_url"] = media_url
            payload["share_to_feed"] = "true"
            payload["caption"] = caption
        else:
            payload["image_url"] = media_url
            payload["caption"] = caption

    create_resp = requests.post(f"{GRAPH_BASE}/{ig_id}/media", data=payload, timeout=30)
    create_data = create_resp.json()
    if "id" not in create_data:
        raise RuntimeError(f"Failed to create Instagram media container: {create_data}")

    creation_id = create_data["id"]
    print(f"[publish_ig] Created container ID: {creation_id}")

    # Poll until Meta finishes downloading & processing the video/image
    _poll_container(creation_id, token)

    pub_resp = requests.post(
        f"{GRAPH_BASE}/{ig_id}/media_publish",
        data={"creation_id": creation_id, "access_token": token},
        timeout=30,
    )
    pub_data = pub_resp.json()
    if "id" not in pub_data:
        raise RuntimeError(f"Failed to publish Instagram media: {pub_data}")

    media_id = pub_data["id"]
    print(f"[publish_ig] Published successfully! Instagram Media ID: {media_id}")
    return media_id
