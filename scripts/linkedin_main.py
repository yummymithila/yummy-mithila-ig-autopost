"""Orchestrator for Yummy Mithila LinkedIn Company Page Automation.
- --mode post  (1:15 PM IST): Locked minimal B2B concept rotating daily across:
    * Posts 1-4: 4 locked hero layouts (arch_hero_top, forest_circle_left, frameless_top_split, sage_polaroid_tilt)
    * Posts 5, 6, 7...: infinite fresh designs (5 extra compositions x 6 palettes x 3 contact bar styles = 90+ combos)
      + Gemini-generated non-repeating distributor pain-point copy (10 EN / 10 HI fallback pool)
    * Alternate-day English / Hindi rotation
    * Rotated real uncropped Yummy Mithila jar photo (zero aspect-ratio distortion)
- --mode video (10:00 AM IST): 9:16 vertical brand video (reuses latest rendered Reel MP4) + alternating EN / HI caption.
Safe-guarded: if LINKEDIN_ACCESS_TOKEN or LINKEDIN_ORG_ID is not yet configured, renders cleanly
and skips API publishing until LinkedIn approves the Community Management API app.
"""
import argparse
import datetime
import json
import os
import random

from linkedin_card import LOCKED_LAYOUTS, pick_dynamic_design, render_linkedin_card
from linkedin_content import generate_distributor_caption, generate_video_caption, pick_card_data
from publish_linkedin import publish_post, upload_image, upload_video

ROOT = os.path.dirname(os.path.dirname(__file__))
RULES_PATH = os.path.join(ROOT, "config", "rules.json")
HISTORY_PATH = os.path.join(ROOT, "data", "linkedin_history.json")
PACKAGING_DIR = os.path.join(ROOT, "assets", "packaging")
PUBLISHED_DIR = os.path.join(ROOT, "published")
LATEST_REEL_MP4 = os.path.join(PUBLISHED_DIR, "latest_post.mp4")

IST = datetime.timezone(datetime.timedelta(hours=5, minutes=30))


def _load_json(path: str, default: dict) -> dict:
    if not os.path.exists(path):
        return json.loads(json.dumps(default))
    with open(path, "r", encoding="utf-8") as f:
        return json.load(f)


def _save_json(path: str, data: dict) -> None:
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, "w", encoding="utf-8") as f:
        json.dump(data, f, indent=2, ensure_ascii=False)


def _today_ist() -> str:
    return datetime.datetime.now(IST).date().isoformat()


def _pick_language(history: dict, bucket: str) -> str:
    """Strictly alternate English ('en') and Hindi ('hi') every day."""
    entries = history.get(bucket, [])
    if entries:
        return "hi" if entries[-1].get("lang", "hi") == "en" else "en"
    return "en"


def _pick_layout_and_design(history: dict) -> tuple[str, dict | None]:
    """Use the 4 locked hero layouts for Posts 1-4; auto-generate unique combos for Post 5+."""
    posts = history.get("posts", [])
    post_num = len(posts)
    if post_num < len(LOCKED_LAYOUTS):
        return LOCKED_LAYOUTS[post_num], None
    recent_sigs = [e.get("design_sig", "") for e in posts[-24:] if e.get("design_sig")]
    spec = pick_dynamic_design(recent_sigs)
    return "dynamic", spec


def _pick_jar(rules: dict, history: dict) -> str:
    jars = rules.get("rules", {}).get("branded_jar_images") or []
    valid = [j for j in jars if os.path.exists(os.path.join(PACKAGING_DIR, j))]
    if not valid:
        raise RuntimeError("No branded jar images found in assets/packaging")
    recent = {e.get("image") for e in history.get("posts", [])[-7:] if e.get("image")}
    pool = [j for j in valid if j not in recent] or valid
    return random.choice(pool)


def run(mode: str, dry_run: bool = False) -> None:
    rules = _load_json(RULES_PATH, {})
    history = _load_json(HISTORY_PATH, {"posts": [], "videos": []})
    today = _today_ist()
    bucket = "posts" if mode == "post" else "videos"

    if not dry_run and any(e.get("date") == today for e in history.get(bucket, [])):
        print(f"[linkedin_main] Already published LinkedIn {mode} for {today} IST; skipping.")
        return

    lang = _pick_language(history, bucket)
    token = os.environ.get("LINKEDIN_ACCESS_TOKEN", "").strip()
    org_id = os.environ.get("LINKEDIN_ORG_ID", "").strip()

    if mode == "post":
        posts = history.get("posts", [])
        recent_card_ids = [e.get("card_id", "") for e in posts[-10:]]
        recent_headlines = [e.get("headline", "") for e in posts[-16:] if e.get("headline")]
        use_ai = len(posts) >= len(LOCKED_LAYOUTS)
        card_data = pick_card_data(lang=lang, recent_card_ids=recent_card_ids, recent_headlines=recent_headlines, use_ai=use_ai)
        layout, design_spec = _pick_layout_and_design(history)
        jar_name = _pick_jar(rules, history)
        jar_path = os.path.join(PACKAGING_DIR, jar_name)
        out_png = os.path.join(PUBLISHED_DIR, "latest_linkedin_post.png")

        render_linkedin_card(
            card_data=card_data,
            jar_image_path=jar_path,
            out_path=out_png,
            lang=lang,
            layout=layout,
            design_spec=design_spec,
        )
        caption = generate_distributor_caption(lang=lang, card_data=card_data)
        headline = " ".join(t for t, _ in card_data.get("h1_lines", []))
        sig = design_spec["signature"] if design_spec else layout
        print(
            f"[linkedin_main] Rendered 4:5 card ({lang.upper()}) | Design: {sig} | "
            f"Headline: {headline} | Jar: {jar_name}"
        )

        if dry_run or not token or not org_id:
            print("[linkedin_main] Dry-run or LINKEDIN_ACCESS_TOKEN/LINKEDIN_ORG_ID not set yet; skipped API publish.")
            return

        media_urn = upload_image(out_png, org_id=org_id, token=token)
        post_id = publish_post(caption, media_urn=media_urn, org_id=org_id, token=token)
        history.setdefault("posts", []).append({
            "date": today,
            "lang": lang,
            "layout": layout,
            "design_sig": sig,
            "card_id": card_data["id"],
            "headline": headline,
            "image": jar_name,
            "post_id": post_id,
        })
        _save_json(HISTORY_PATH, history)
    else:
        if not os.path.exists(LATEST_REEL_MP4):
            print(f"[linkedin_main] Missing {LATEST_REEL_MP4}; skipping video post.")
            return
        caption = generate_video_caption(lang=lang)
        print(f"[linkedin_main] Prepared 9:16 LinkedIn video ({lang.upper()}) using {LATEST_REEL_MP4}")

        if dry_run or not token or not org_id:
            print("[linkedin_main] Dry-run or LINKEDIN_ACCESS_TOKEN/LINKEDIN_ORG_ID not set yet; skipped API publish.")
            return

        media_urn = upload_video(LATEST_REEL_MP4, org_id=org_id, token=token)
        post_id = publish_post(caption, media_urn=media_urn, org_id=org_id, token=token)
        history.setdefault("videos", []).append({
            "date": today,
            "lang": lang,
            "post_id": post_id,
        })
        _save_json(HISTORY_PATH, history)


def main():
    parser = argparse.ArgumentParser(description="Yummy Mithila LinkedIn Autopost")
    parser.add_argument("--mode", choices=["post", "video"], required=True)
    parser.add_argument("--dry-run", action="store_true")
    args = parser.parse_args()
    run(mode=args.mode, dry_run=args.dry_run)


if __name__ == "__main__":
    main()
