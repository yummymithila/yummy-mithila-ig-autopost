"""Publish Posts, Reels, and Stories to Instagram via Meta Graph API with transient retries."""
import os
import time
import requests

GRAPH_BASE = "https://graph.facebook.com/v21.0"


def wait_for_public_url(url: str, max_wait_sec: int = 120) -> None:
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


def _post_with_retry(url: str, data: dict, label: str, max_attempts: int = 3) -> dict:
    last_err = None
    for attempt in range(max_attempts):
        try:
            resp = requests.post(url, data=data, timeout=35)
            parsed = resp.json()
            if "id" in parsed:
                return parsed
            last_err = f"HTTP {resp.status_code}: {parsed}"
            if resp.status_code < 500 and parsed.get("error", {}).get("is_transient") is not True:
                break
        except Exception as e:
            last_err = str(e)
        if attempt < max_attempts - 1:
            wait_s = 6 * (attempt + 1)
            print(f"[publish_ig] {label} retry {attempt + 1}/{max_attempts} after {wait_s}s ({last_err})")
            time.sleep(wait_s)
    raise RuntimeError(f"Failed to {label}: {last_err}")


def _poll_container(creation_id: str, token: str, timeout_sec: int = 210) -> None:
    deadline = time.time() + timeout_sec
    while time.time() < deadline:
        try:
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
        except RuntimeError:
            raise
        except Exception as e:
            print(f"[publish_ig] Transient poll error ({e}); retrying...")
        time.sleep(6)
    raise RuntimeError(f"Timed out waiting for Instagram container {creation_id}")


def publish_to_instagram(
    media_url: str,
    mode: str,
    is_video: bool,
    caption: str = "",
    cover_url: str | None = None,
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
            if cover_url:
                try:
                    wait_for_public_url(cover_url, max_wait_sec=60)
                    payload["cover_url"] = cover_url
                    print(f"[publish_ig] Attached custom high-CTR Reel cover: {cover_url}")
                except Exception as e:
                    print(f"[publish_ig] Cover URL unavailable, continuing without cover_url: {e}")
        else:
            payload["image_url"] = media_url
            payload["caption"] = caption

    create_data = _post_with_retry(
        f"{GRAPH_BASE}/{ig_id}/media",
        data=payload,
        label="create Instagram media container",
    )
    creation_id = create_data["id"]
    print(f"[publish_ig] Created container ID: {creation_id}")

    _poll_container(creation_id, token)

    pub_data = _post_with_retry(
        f"{GRAPH_BASE}/{ig_id}/media_publish",
        data={"creation_id": creation_id, "access_token": token},
        label="publish Instagram media",
    )
    media_id = pub_data["id"]
    print(f"[publish_ig] Published successfully! Instagram Media ID: {media_id}")
    return media_id


def post_first_comment(media_id: str, message: str) -> bool:
    """Post a clean first comment on a newly published Reel (never fails the main publish)."""
    token = os.environ.get("IG_ACCESS_TOKEN", "").strip()
    if not media_id or not message or not token:
        return False
    try:
        resp = requests.post(
            f"{GRAPH_BASE}/{media_id}/comments",
            data={"message": message, "access_token": token},
            timeout=20,
        )
        data = resp.json()
        if resp.status_code == 200 and "id" in data:
            print(f"[publish_ig] First comment posted on {media_id}: {data['id']}")
            return True
        print(f"[publish_ig] First comment skipped (HTTP {resp.status_code}): {data}")
    except Exception as e:
        print(f"[publish_ig] First comment error (non-fatal): {e}")
    return False
