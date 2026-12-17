"""
Read-only Instagram Insights fetcher for @yummymithila.
Pulls account profile, 30-day account insights, and per-Reel/Post performance
(views, reach, likes, comments, saves, shares, avg watch time) via Meta Graph API v21.0
and saves a structured JSON snapshot to data/insights.json.
"""
import datetime
import json
import os
import requests

GRAPH_BASE = "https://graph.facebook.com/v21.0"
ROOT = os.path.dirname(os.path.dirname(__file__))
OUT_PATH = os.path.join(ROOT, "data", "insights.json")
IST = datetime.timezone(datetime.timedelta(hours=5, minutes=30))


def _get_json(url: str, params: dict, timeout: int = 25) -> dict:
    try:
        r = requests.get(url, params=params, timeout=timeout)
        return r.json()
    except Exception as e:
        return {"error": {"message": str(e)}}


def fetch_profile(ig_id: str, token: str) -> dict:
    fields = "id,username,name,biography,website,followers_count,follows_count,media_count"
    data = _get_json(f"{GRAPH_BASE}/{ig_id}", {"fields": fields, "access_token": token})
    if "error" in data:
        return {"error": data["error"].get("message", str(data["error"]))}
    return {
        "username": data.get("username"),
        "name": data.get("name"),
        "biography": data.get("biography"),
        "website": data.get("website"),
        "followers_count": data.get("followers_count"),
        "follows_count": data.get("follows_count"),
        "media_count": data.get("media_count"),
    }


def fetch_account_insights_30d(ig_id: str, token: str) -> tuple[dict, str | None]:
    now_utc = datetime.datetime.now(datetime.timezone.utc)
    since_ts = int((now_utc - datetime.timedelta(days=30)).timestamp())
    until_ts = int(now_utc.timestamp())

    metrics_to_try = [
        "reach",
        "views",
        "accounts_engaged",
        "total_interactions",
        "profile_views",
        "website_clicks",
    ]
    results = {}
    perm_error = None

    for metric in metrics_to_try:
        data = _get_json(
            f"{GRAPH_BASE}/{ig_id}/insights",
            {
                "metric": metric,
                "period": "day",
                "metric_type": "total_value",
                "since": since_ts,
                "until": until_ts,
                "access_token": token,
            },
        )
        if "error" in data:
            msg = data["error"].get("message", str(data["error"]))
            if "permission" in msg.lower() or data["error"].get("code") in (10, 190, 200):
                perm_error = msg
            continue
        items = data.get("data", [])
        if items:
            tv = items[0].get("total_value", {})
            if isinstance(tv, dict) and "value" in tv:
                results[metric] = tv["value"]
            elif items[0].get("values"):
                results[metric] = sum(
                    v.get("value", 0) for v in items[0]["values"] if isinstance(v.get("value"), (int, float))
                )
    return results, perm_error


def fetch_media_insights(media_id: str, is_reel: bool, token: str) -> tuple[dict, str | None]:
    if is_reel:
        metric_candidates = [
            "views,reach,saved,shares,likes,comments,ig_reels_avg_watch_time,ig_reels_video_view_total_time",
            "plays,reach,saved,shares,likes,comments,ig_reels_avg_watch_time,ig_reels_video_view_total_time",
            "reach,saved,shares,likes,comments",
        ]
    else:
        metric_candidates = [
            "views,reach,saved,shares,likes,comments",
            "impressions,reach,saved,shares",
        ]

    last_err = None
    for m_str in metric_candidates:
        data = _get_json(
            f"{GRAPH_BASE}/{media_id}/insights",
            {"metric": m_str, "access_token": token},
        )
        if "error" not in data and data.get("data"):
            out = {}
            for row in data["data"]:
                name = row.get("name")
                vals = row.get("values", [])
                if name and vals:
                    val = vals[0].get("value")
                    # Convert milliseconds to seconds for readability on watch time metrics
                    if name in ("ig_reels_avg_watch_time", "ig_reels_video_view_total_time") and isinstance(val, (int, float)):
                        out[f"{name}_sec"] = round(val / 1000.0, 2)
                    else:
                        out[name] = val
            return out, None
        if "error" in data:
            last_err = data["error"].get("message", str(data["error"]))
    return {}, last_err


def fetch_recent_media(ig_id: str, token: str, limit: int = 20) -> tuple[list[dict], str | None]:
    fields = "id,caption,media_type,media_product_type,timestamp,permalink,like_count,comments_count"
    data = _get_json(
        f"{GRAPH_BASE}/{ig_id}/media",
        {"fields": fields, "limit": limit, "access_token": token},
    )
    if "error" in data:
        return [], data["error"].get("message", str(data["error"]))

    items = []
    perm_err = None
    for m in data.get("data", []):
        m_id = m.get("id")
        m_type = m.get("media_type", "")
        prod_type = m.get("media_product_type", "")
        is_reel = prod_type == "REELS" or m_type == "VIDEO"
        ins, err = fetch_media_insights(m_id, is_reel=is_reel, token=token)
        if err and not perm_err and ("permission" in err.lower() or "insights" in err.lower()):
            perm_err = err

        caption = (m.get("caption") or "").strip()
        first_line = caption.splitlines()[0][:100] if caption else ""
        items.append({
            "timestamp": m.get("timestamp"),
            "media_type": m_type,
            "media_product_type": prod_type,
            "permalink": m.get("permalink"),
            "caption_preview": first_line,
            "like_count": m.get("like_count"),
            "comments_count": m.get("comments_count"),
            "insights": ins,
        })
    return items, perm_err


def main() -> None:
    ig_id = os.environ["IG_ACCOUNT_ID"].strip()
    token = os.environ["IG_ACCESS_TOKEN"].strip()

    profile = fetch_profile(ig_id, token)
    acct_30d, acct_err = fetch_account_insights_30d(ig_id, token)
    recent_media, media_err = fetch_recent_media(ig_id, token, limit=20)

    reels = [m for m in recent_media if m.get("media_product_type") == "REELS" or m.get("media_type") == "VIDEO"]
    reel_views = [
        (r.get("insights", {}).get("views") or r.get("insights", {}).get("plays"))
        for r in reels
        if (r.get("insights", {}).get("views") is not None or r.get("insights", {}).get("plays") is not None)
    ]
    reel_watch = [
        r.get("insights", {}).get("ig_reels_avg_watch_time_sec")
        for r in reels
        if r.get("insights", {}).get("ig_reels_avg_watch_time_sec") is not None
    ]

    snapshot = {
        "fetched_at_ist": datetime.datetime.now(IST).isoformat(timespec="seconds"),
        "profile": profile,
        "account_insights_30d": acct_30d,
        "reels_summary": {
            "reels_checked": len(reels),
            "avg_views": round(sum(reel_views) / len(reel_views), 1) if reel_views else None,
            "max_views": max(reel_views) if reel_views else None,
            "avg_watch_time_sec": round(sum(reel_watch) / len(reel_watch), 2) if reel_watch else None,
        },
        "insights_permission_note": acct_err or media_err,
        "recent_media": recent_media,
    }

    os.makedirs(os.path.dirname(OUT_PATH), exist_ok=True)
    with open(OUT_PATH, "w", encoding="utf-8") as f:
        json.dump(snapshot, f, indent=2, ensure_ascii=False)

    print(
        f"[fetch_insights] Saved {OUT_PATH} | Followers: {profile.get('followers_count')} | "
        f"Media fetched: {len(recent_media)} | Permission note: {snapshot['insights_permission_note']}"
    )


if __name__ == "__main__":
    main()
