"""Main orchestrator for Yummy Mithila automated Instagram Posts & Stories."""
import argparse
import datetime
import json
import os
import random
import shutil

from content_gen import generate_copy
from publish_ig import publish_to_instagram
from renderer import THEMES, render_creative

ROOT = os.path.dirname(os.path.dirname(__file__))
RULES_PATH = os.path.join(ROOT, "config", "rules.json")
HISTORY_PATH = os.path.join(ROOT, "data", "history.json")
PACKAGING_DIR = os.path.join(ROOT, "assets", "packaging")
MUSIC_DIR = os.path.join(ROOT, "assets", "music")
PUBLISHED_DIR = os.path.join(ROOT, "published")
PENDING_META_PATH = os.path.join(PUBLISHED_DIR, "pending_meta.json")


def load_json(path: str) -> dict:
    with open(path, "r", encoding="utf-8") as f:
        return json.load(f)


def save_json(path: str, data: dict) -> None:
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, "w", encoding="utf-8") as f:
        json.dump(data, f, indent=2, ensure_ascii=False)


def pick_non_repeating_image(history: dict, no_repeat_days: int = 7) -> str:
    """Pick a packaging image that has NOT been used in any post or story within the last 7 days."""
    all_images = sorted(
        f for f in os.listdir(PACKAGING_DIR)
        if not f.startswith(".") and f.lower().endswith((".jpg", ".jpeg", ".png"))
    )
    if not all_images:
        raise RuntimeError(f"No packaging images found in {PACKAGING_DIR}")

    cutoff = (datetime.datetime.now(datetime.timezone.utc) - datetime.timedelta(days=no_repeat_days)).date()
    recently_used = set()
    for bucket in ("posts", "stories"):
        for entry in history.get(bucket, []):
            try:
                dt = datetime.date.fromisoformat(entry["date"])
                if dt >= cutoff:
                    recently_used.add(entry["image"])
            except Exception:
                pass

    candidates = [img for img in all_images if img not in recently_used]
    if not candidates:
        # Fallback if pool < 14 items: pick the least-recently-used image
        used_order = [e["image"] for e in (history.get("posts", []) + history.get("stories", []))]
        candidates = sorted(all_images, key=lambda x: used_order.index(x) if x in used_order else -1)
        return candidates[0]

    return random.choice(candidates)



def pick_non_repeating_music(history: dict, no_repeat_days: int = 7) -> str | None:
    """Pick a music track that has NOT been used in any post or story within the last 7 days."""
    if not os.path.isdir(MUSIC_DIR):
        return None
    all_tracks = sorted(
        f for f in os.listdir(MUSIC_DIR)
        if not f.startswith(".") and f.lower().endswith((".mp3", ".wav", ".m4a", ".aac"))
    )
    if not all_tracks:
        return None

    cutoff = (datetime.datetime.now(datetime.timezone.utc) - datetime.timedelta(days=no_repeat_days)).date()
    recently_used = set()
    for bucket in ("posts", "stories"):
        for entry in history.get(bucket, []):
            try:
                dt = datetime.date.fromisoformat(entry["date"])
                if dt >= cutoff and entry.get("music"):
                    recently_used.add(entry["music"])
            except Exception:
                pass

    candidates = [t for t in all_tracks if t not in recently_used]
    if not candidates:
        used_order = [e.get("music") for e in (history.get("posts", []) + history.get("stories", [])) if e.get("music")]
        candidates = sorted(all_tracks, key=lambda x: used_order.index(x) if x in used_order else -1)
        return candidates[0]

    return random.choice(candidates)


def prepare(mode: str, dry_run: bool = False) -> dict:
    rules = load_json(RULES_PATH)
    history = load_json(HISTORY_PATH)

    no_repeat_days = rules["rules"].get("no_repeat_image_days", 7)
    chosen_image = pick_non_repeating_image(history, no_repeat_days=no_repeat_days)
    image_path = os.path.join(PACKAGING_DIR, chosen_image)

    no_repeat_music_days = rules["rules"].get("no_repeat_music_days", 7)
    chosen_music = pick_non_repeating_music(history, no_repeat_days=no_repeat_music_days)
    music_path = os.path.join(MUSIC_DIR, chosen_music) if chosen_music else None

    bucket = "posts" if mode == "post" else "stories"
    recent_headlines = [e.get("headline", "") for e in history.get(bucket, [])[-14:]]

    copy_data = generate_copy(mode=mode, rules=rules, recent_headlines=recent_headlines)

    # Rotate through the 4 luxury editorial themes cleanly
    total_count = len(history.get("posts", [])) + len(history.get("stories", []))
    theme_idx = total_count % len(THEMES)

    wants_video = (
        (mode == "story" and rules["rules"].get("story_format", "VIDEO").upper() == "VIDEO")
        or (mode == "post" and rules["rules"].get("post_format", "REEL").upper() == "REEL")
    )
    has_ffmpeg = shutil.which("ffmpeg") is not None
    make_video = wants_video and has_ffmpeg
    if wants_video and not has_ffmpeg:
        print("[main] ffmpeg not installed locally; rendering static JPG preview only.")

    render_res = render_creative(
        mode=mode,
        image_path=image_path,
        copy_data=copy_data,
        output_dir=PUBLISHED_DIR,
        theme_index=theme_idx,
        make_video=make_video,
        duration_sec=float(rules["rules"].get("video_duration_seconds", 6.5)),
        fps=int(rules["rules"].get("fps", 30)),
        music_path=music_path,
    )

    media_rel = os.path.relpath(render_res["mp4_path"] if make_video else render_res["jpg_path"], ROOT)
    meta = {
        "date": datetime.datetime.now(datetime.timezone.utc).date().isoformat(),
        "mode": mode,
        "image": chosen_image,
        "music": chosen_music,
        "theme": render_res["theme"],
        "headline": copy_data["headline"],
        "caption": copy_data.get("full_caption", ""),
        "is_video": make_video,
        "media_rel_path": media_rel.replace("\\", "/"),
    }
    if not dry_run:
        save_json(PENDING_META_PATH, meta)

    print(f"[main] Prepared {mode.upper()} | Image: {chosen_image} | Theme: {render_res['theme']} | File: {media_rel}")
    return meta


def publish(mode: str) -> None:
    meta = load_json(PENDING_META_PATH)
    if meta["mode"] != mode:
        raise RuntimeError(f"Pending meta mode mismatch: expected {mode}, got {meta['mode']}")

    repo = os.environ["GITHUB_REPOSITORY"].strip()
    branch = os.environ.get("GITHUB_REF_NAME", "main").strip()
    cache_bust = int(datetime.datetime.now(datetime.timezone.utc).timestamp())
    media_url = f"https://raw.githubusercontent.com/{repo}/{branch}/{meta['media_rel_path']}?v={cache_bust}"

    ig_media_id = publish_to_instagram(
        media_url=media_url,
        mode=mode,
        is_video=meta["is_video"],
        caption=meta.get("caption", ""),
    )

    history = load_json(HISTORY_PATH)
    bucket = "posts" if mode == "post" else "stories"
    history.setdefault(bucket, []).append({
        "date": meta["date"],
        "image": meta["image"],
        "music": meta.get("music"),
        "theme": meta["theme"],
        "headline": meta["headline"],
        "ig_media_id": ig_media_id,
    })
    save_json(HISTORY_PATH, history)
    print(f"[main] Recorded {mode} in data/history.json.")


def main():
    parser = argparse.ArgumentParser(description="Yummy Mithila Instagram Autopost")
    parser.add_argument("--mode", choices=["post", "story"], required=True)
    parser.add_argument("--prepare-only", action="store_true")
    parser.add_argument("--publish-only", action="store_true")
    parser.add_argument("--dry-run", action="store_true")
    args = parser.parse_args()

    if args.publish_only:
        publish(args.mode)
    else:
        prepare(args.mode, dry_run=args.dry_run)


if __name__ == "__main__":
    main()
