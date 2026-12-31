"""Main orchestrator for Yummy Mithila automated Instagram Posts & Stories."""
import argparse
import datetime
import json
import os
import random
import shutil
import tempfile

from content_gen import generate_copy, generate_reel_script
from publish_ig import post_first_comment, publish_to_instagram
from reel_engine import render_kinetic_reel
from renderer import THEMES, render_creative
from story_engine import render_morning_story
from voiceover import DEFAULT_VOICE, generate_scene_voiceovers

ROOT = os.path.dirname(os.path.dirname(__file__))
RULES_PATH = os.path.join(ROOT, "config", "rules.json")
HISTORY_PATH = os.path.join(ROOT, "data", "history.json")
PACKAGING_DIR = os.path.join(ROOT, "assets", "packaging")
MUSIC_DIR = os.path.join(ROOT, "assets", "music")
PUBLISHED_DIR = os.path.join(ROOT, "published")
PENDING_META_PATH = os.path.join(PUBLISHED_DIR, "pending_meta.json")

AUDIO_EXTS = (".mp3", ".wav", ".m4a", ".aac")
IST = datetime.timezone(datetime.timedelta(hours=5, minutes=30))


def today_ist_iso() -> str:
    return datetime.datetime.now(IST).date().isoformat()


def load_json(path: str) -> dict:
    with open(path, "r", encoding="utf-8") as f:
        return json.load(f)


def save_json(path: str, data: dict) -> None:
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, "w", encoding="utf-8") as f:
        json.dump(data, f, indent=2, ensure_ascii=False)


def pick_non_repeating_image(
    history: dict,
    no_repeat_days: int = 7,
    exclude: set[str] | None = None,
    allowed: list[str] | None = None,
    history_key: str = "image",
) -> str:
    """Pick a verified front-branded jar or model image without repeating recent picks."""
    exclude = exclude or set()
    if allowed:
        all_images = [f for f in allowed if os.path.exists(os.path.join(PACKAGING_DIR, f)) and f not in exclude]
    else:
        all_images = sorted(
            f for f in os.listdir(PACKAGING_DIR)
            if not f.startswith(".")
            and f.lower().endswith((".jpg", ".jpeg", ".png"))
            and f not in exclude
        )
    if not all_images:
        all_images = sorted(
            f for f in os.listdir(PACKAGING_DIR)
            if not f.startswith(".") and f.lower().endswith((".jpg", ".jpeg", ".png"))
        )
    if not all_images:
        raise RuntimeError(f"No packaging images found in {PACKAGING_DIR}")

    cutoff = (datetime.datetime.now(IST) - datetime.timedelta(days=no_repeat_days)).date()
    recently_used = set()
    used_order = []
    for bucket in ("posts", "stories"):
        for entry in history.get(bucket, []):
            val = entry.get(history_key)
            if val:
                used_order.append(val)
            try:
                dt = datetime.date.fromisoformat(entry["date"])
                if dt >= cutoff and val:
                    recently_used.add(val)
            except Exception:
                pass

    candidates = [img for img in all_images if img not in recently_used]
    if not candidates:
        # Pick least-recently-used image (never repeating the immediately previous one)
        last_used = used_order[-1] if used_order else None
        pool = [img for img in all_images if img != last_used] or all_images
        pool.sort(key=lambda x: (len(used_order) - 1 - used_order[::-1].index(x)) if x in used_order else -1)
        return pool[0]

    return random.choice(candidates)


def _list_genre_tracks(genre_name: str) -> list[str]:
    gdir = os.path.join(MUSIC_DIR, genre_name)
    if not os.path.isdir(gdir):
        return []
    return sorted(
        f"{genre_name}/{f}"
        for f in os.listdir(gdir)
        if not f.startswith(".") and f.lower().endswith(AUDIO_EXTS)
    )


def _list_all_tracks() -> list[str]:
    tracks = []
    if not os.path.isdir(MUSIC_DIR):
        return tracks
    for root, _, files in os.walk(MUSIC_DIR):
        for f in sorted(files):
            if not f.startswith(".") and f.lower().endswith(AUDIO_EXTS):
                rel = os.path.relpath(os.path.join(root, f), MUSIC_DIR).replace("\\", "/")
                tracks.append(rel)
    return sorted(tracks)


def pick_non_repeating_music(
    history: dict,
    preferred_genre: str,
    rules: dict,
    no_repeat_days: int = 7,
) -> tuple[str | None, str | None]:
    """Pick a topic-matched track from preferred_genre without repeating any track within 7 days."""
    all_tracks = _list_all_tracks()
    if not all_tracks:
        return None, None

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

    genre_cfg = rules.get("music_rules", {}).get("genres", {}).get(preferred_genre, {})
    search_order = [preferred_genre] + list(genre_cfg.get("fallback_genres", []))

    for genre in search_order:
        tracks = _list_genre_tracks(genre)
        unused = [t for t in tracks if t not in recently_used]
        if unused:
            return random.choice(unused), genre

    any_unused = [t for t in all_tracks if t not in recently_used]
    if any_unused:
        chosen = random.choice(any_unused)
        return chosen, chosen.split("/")[0] if "/" in chosen else preferred_genre

    used_order = [
        e.get("music") for e in (history.get("posts", []) + history.get("stories", [])) if e.get("music")
    ]
    least_recent = sorted(all_tracks, key=lambda x: used_order.index(x) if x in used_order else -1)[0]
    return least_recent, least_recent.split("/")[0] if "/" in least_recent else preferred_genre


QUEUED_REEL_MP4 = os.path.join(PUBLISHED_DIR, "queued_next_reel.mp4")
QUEUED_REEL_META = os.path.join(PUBLISHED_DIR, "queued_next_reel.json")


def daily_limit_reached(history: dict, mode: str) -> bool:
    """Return True if today's IST scheduled daily cap is already met (1 Reel/day, 2 Stories/day)."""
    today = today_ist_iso()
    bucket = "posts" if mode == "post" else "stories"
    limit = 1 if mode == "post" else 2
    today_count = sum(1 for e in history.get(bucket, []) if e.get("date") == today)
    return today_count >= limit


def should_skip_today(history: dict, mode: str, skip_flag: bool = False) -> bool:
    env_skip = os.environ.get("SKIP_IF_POSTED_TODAY", "0").strip() == "1"
    if (skip_flag or env_skip) and daily_limit_reached(history, mode):
        today = today_ist_iso()
        print(f"[main] Daily limit already reached for {mode} on {today} (IST); skipping scheduled run.")
        return True
    return False


def prepare(mode: str, dry_run: bool = False, skip_if_posted_today: bool = False) -> dict:
    rules = load_json(RULES_PATH)
    history = load_json(HISTORY_PATH)
    if should_skip_today(history, mode, skip_if_posted_today):
        return {"skipped": True, "mode": mode}

    # One-time pre-approved Reel override (publishes once on next 6 PM run, then clears)
    if mode == "post" and os.path.exists(QUEUED_REEL_MP4) and os.path.exists(QUEUED_REEL_META):
        qmeta = load_json(QUEUED_REEL_META)
        os.makedirs(PUBLISHED_DIR, exist_ok=True)
        shutil.copy2(QUEUED_REEL_MP4, os.path.join(PUBLISHED_DIR, "latest_post.mp4"))
        meta = {
            "date": datetime.datetime.now(datetime.timezone.utc).date().isoformat(),
            "mode": "post",
            "image": qmeta.get("image", "ym_pack_03.jpg"),
            "music": qmeta.get("music", "indian_and_world/01_saffron_and_silk.mp3"),
            "music_genre": qmeta.get("music_genre", "indian_and_world"),
            "theme": qmeta.get("theme", "Editorial Reel v2 (Gemini Aoede VO)"),
            "headline": qmeta.get("headline", "5 PM Craving Weight-Loss Swap"),
            "caption": qmeta.get("caption", ""),
            "is_video": True,
            "media_rel_path": "published/latest_post.mp4",
            "from_queue": True,
        }
        if not dry_run:
            save_json(PENDING_META_PATH, meta)
        print(f"[main] Using pre-approved queued Reel: {meta['headline']}")
        return meta

    no_repeat_days = rules["rules"].get("no_repeat_image_days", 7)
    no_repeat_music_days = rules["rules"].get("no_repeat_music_days", 7)
    no_repeat_topic_days = int(rules["rules"].get("no_repeat_topic_days", 14))
    bucket = "posts" if mode == "post" else "stories"
    topic_cutoff = (datetime.datetime.now(IST) - datetime.timedelta(days=no_repeat_topic_days)).date()
    recent_headlines = []
    for e in history.get(bucket, []):
        hl = (e.get("headline") or "").strip()
        if not hl:
            continue
        try:
            dt = datetime.date.fromisoformat(e.get("date", ""))
            if dt >= topic_cutoff:
                recent_headlines.append(hl)
        except Exception:
            pass
    # Keep chronological order (oldest -> newest) so LRU always picks the oldest topic if all were used

    has_ffmpeg = shutil.which("ffmpeg") is not None
    vo_cfg = rules["rules"].get("voiceover", {})
    use_kinetic_reel = (
        mode == "post"
        and rules["rules"].get("post_format", "REEL").upper() == "REEL"
        and vo_cfg.get("enabled", True)
        and has_ffmpeg
    )

    branded_jars = rules["rules"].get("branded_jar_images") or []
    model_pool = rules["rules"].get("model_images") or [rules["rules"].get("model_image", "ym_pack_01.png")]

    if use_kinetic_reel:
        # Rotate across all 3 verified model photos in Scene 4 and all 9 front-branded jars in Scene 5
        model_filename = pick_non_repeating_image(
            history, no_repeat_days=2, allowed=model_pool, history_key="model_image"
        )
        model_path = os.path.join(PACKAGING_DIR, model_filename)
        chosen_image = pick_non_repeating_image(
            history, no_repeat_days=no_repeat_days, exclude={model_filename}, allowed=branded_jars
        )
        jar_path = os.path.join(PACKAGING_DIR, chosen_image)
        if not os.path.exists(model_path):
            model_path = jar_path

        reel_script = generate_reel_script(rules=rules, recent_headlines=recent_headlines)
        preferred_genre = reel_script.get("music_genre", "indian_and_world")
        chosen_music, actual_genre = pick_non_repeating_music(
            history=history,
            preferred_genre=preferred_genre,
            rules=rules,
            no_repeat_days=no_repeat_music_days,
        )
        music_path = os.path.join(MUSIC_DIR, chosen_music) if chosen_music else None

        try:
            from stock_media import fetch_scene_media
            day_number = len(history.get("posts", [])) + 1
            used_stock_urls = set(history.get("used_stock_urls", []))
            new_stock_ids = []
            with tempfile.TemporaryDirectory() as vo_tmp:
                stock_fallbacks = [
                    "scene1_evening_chai.jpg",
                    "scene2_fried_snacks.jpg",
                    "scene3_roasted_makhana.jpg",
                ]
                cons_broll_dir = os.path.join(ROOT, "assets", "broll", "consumer")
                local_cons_clips = (
                    sorted(
                        os.path.join(cons_broll_dir, f)
                        for f in os.listdir(cons_broll_dir)
                        if not f.startswith(".") and f.lower().endswith(".mp4")
                    )
                    if os.path.isdir(cons_broll_dir)
                    else []
                )
                stock_media = {}
                used_local_this_reel = set()
                hook_clips = [c for c in local_cons_clips if not any(k in os.path.basename(c).lower() for k in ("pack", "labelling"))]
                pack_clips = [c for c in local_cons_clips if any(k in os.path.basename(c).lower() for k in ("pack", "labelling"))]
                for i_s, fb_name in enumerate(stock_fallbacks):
                    # Scene 1 ALWAYS starts with authentic local Yummy Mithila human/reaction B-roll!
                    if i_s == 0 and (hook_clips or local_cons_clips):
                        pool_s1 = [c for c in (hook_clips or local_cons_clips) if c not in used_local_this_reel] or local_cons_clips
                        pick_s1 = random.choice(pool_s1)
                        used_local_this_reel.add(pick_s1)
                        res_m = {"type": "video", "path": pick_s1, "source_id": f"local-cons:{os.path.basename(pick_s1)}"}
                        stock_media["scene1"] = res_m
                        new_stock_ids.append(res_m["source_id"])
                        continue
                    # Scene 3 ALWAYS uses a DISTINCT local packing/labelling/brand B-roll (never repeating Scene 1!)
                    if i_s == 2 and (pack_clips or local_cons_clips):
                        pool_s3 = [c for c in (pack_clips or local_cons_clips) if c not in used_local_this_reel]
                        if not pool_s3:
                            pool_s3 = [c for c in local_cons_clips if c not in used_local_this_reel] or local_cons_clips
                        pick_s3 = random.choice(pool_s3)
                        used_local_this_reel.add(pick_s3)
                        res_m = {"type": "video", "path": pick_s3, "source_id": f"local-cons:{os.path.basename(pick_s3)}"}
                        stock_media["scene3"] = res_m
                        new_stock_ids.append(res_m["source_id"])
                        continue
                    sc_i = reel_script["scenes"][i_s]
                    q = sc_i.get("video_query") or sc_i.get("stock_query", "")
                    vid_out = os.path.join(vo_tmp, f"broll_s{i_s + 1}.mp4")
                    img_out = os.path.join(vo_tmp, f"stock_s{i_s + 1}.jpg")
                    res_m = fetch_scene_media(
                        query=q,
                        video_out=vid_out,
                        photo_out=img_out,
                        used_urls=used_stock_urls,
                        prefer_video=True,
                        fallback_filename=fb_name,
                    )
                    if res_m.get("source_id"):
                        used_stock_urls.add(res_m["source_id"])
                        new_stock_ids.append(res_m["source_id"])
                    stock_media[f"scene{i_s + 1}"] = res_m
                vo_data = generate_scene_voiceovers(
                    scenes=reel_script["scenes"],
                    work_dir=vo_tmp,
                    voice=vo_cfg.get("voice", DEFAULT_VOICE),
                    gemini_voice=vo_cfg.get("gemini_reel_voice", "Aoede"),
                    style_note="warm, clear, natural Indian female health creator tone, comfortable conversational pace",
                    speed_factor=1.0,
                    tail_sec=float(vo_cfg.get("tail_seconds", 0.75)),
                )
                # Build couple thumbnail pool (Ritik & Rashmi): static couple_*.jpg first + all couple B-roll videos
                couple_candidates = []
                if os.path.isdir(PACKAGING_DIR):
                    for fn in sorted(os.listdir(PACKAGING_DIR)):
                        if fn.lower().startswith("couple") and fn.lower().endswith((".jpg", ".jpeg", ".png")):
                            couple_candidates.append(os.path.join(PACKAGING_DIR, fn))
                for bdir in (os.path.join(ROOT, "assets", "broll", "consumer"), os.path.join(ROOT, "assets", "broll", "distributor")):
                    if os.path.isdir(bdir):
                        for fn in sorted(os.listdir(bdir)):
                            low = fn.lower()
                            if low.endswith(".mp4") and any(k in low for k in ("couple", "cheers", "man_pointing", "thumbsup", "labelling")):
                                couple_candidates.append(os.path.join(bdir, fn))
                # Strict rule: last 3 posts must NEVER share the same thumbnail source
                recent_covers = [e.get("cover_source") for e in history.get("posts", [])[-3:] if e.get("cover_source")]
                fresh_couple = [p for p in couple_candidates if os.path.basename(p) not in recent_covers]
                cover_src_path = random.choice(fresh_couple or couple_candidates) if couple_candidates else model_path
                chosen_cover_name = os.path.basename(cover_src_path)

                render_res = render_kinetic_reel(
                    script=reel_script,
                    jar_image_path=jar_path,
                    model_image_path=model_path,
                    voiceover_path=vo_data["voiceover_path"],
                    scene_windows=vo_data["scenes"],
                    word_timings=vo_data["words"],
                    total_duration=vo_data["total_duration"],
                    output_dir=PUBLISHED_DIR,
                    music_path=music_path,
                    stock_media=stock_media,
                    cover_source_path=cover_src_path,
                    day_number=day_number,
                    fps=int(rules["rules"].get("fps", 30)),
                )
            media_rel = os.path.relpath(render_res["mp4_path"], ROOT)
            cover_rel = os.path.relpath(render_res["jpg_path"], ROOT)
            reel_caption = reel_script.get("full_caption", "").strip()
            if any(str(sid).startswith("coverr-vid:") for sid in new_stock_ids) and "coverr.co" not in reel_caption.lower():
                reel_caption = f"{reel_caption}\n\nVideos by Coverr (coverr.co)" if reel_caption else "Videos by Coverr (coverr.co)"
            meta = {
                "date": today_ist_iso(),
                "mode": mode,
                "day_number": day_number,
                "image": chosen_image,
                "model_image": model_filename,
                "cover_source": chosen_cover_name,
                "music": chosen_music,
                "music_genre": actual_genre,
                "theme": render_res.get("theme", "Kinetic Editorial Reel (Hindi VO)"),
                "headline": reel_script["headline"],
                "caption": reel_caption,
                "first_comment": (reel_script.get("first_comment") or "").strip(),
                "is_video": True,
                "media_rel_path": media_rel.replace("\\", "/"),
                "cover_rel_path": cover_rel.replace("\\", "/"),
                "stock_ids": new_stock_ids,
                "vo_provider": vo_data.get("provider"),
            }
            if not dry_run:
                save_json(PENDING_META_PATH, meta)
            print(
                f"[main] Prepared REEL DAY {day_number:02d} ({meta['theme']}) | Jar: {chosen_image} | "
                f"Model: {model_filename} | Music: {chosen_music} | Duration: {render_res['duration']:.1f}s | "
                f"Stock hits: {len(new_stock_ids)}"
            )
            return meta
        except Exception as e:
            print(f"[main] Kinetic Reel voiceover/render fallback to standard renderer: {e}")

    # Standard Story / Fallback Post pipeline: rotate across ALL 9 front-branded jars + 3 model photos
    story_branded_pool = list(branded_jars) + list(model_pool)
    chosen_image = pick_non_repeating_image(
        history, no_repeat_days=no_repeat_days, allowed=story_branded_pool or None
    )
    image_path = os.path.join(PACKAGING_DIR, chosen_image)
    copy_data = generate_copy(mode=mode, rules=rules, recent_headlines=recent_headlines)

    preferred_genre = copy_data.get("music_genre", "indian_and_world")
    chosen_music, actual_genre = pick_non_repeating_music(
        history=history,
        preferred_genre=preferred_genre,
        rules=rules,
        no_repeat_days=no_repeat_music_days,
    )
    music_path = os.path.join(MUSIC_DIR, chosen_music) if chosen_music else None

    total_count = len(history.get("posts", [])) + len(history.get("stories", []))
    theme_idx = total_count % len(THEMES)

    wants_video = (
        (mode == "story" and rules["rules"].get("story_format", "VIDEO").upper() == "VIDEO")
        or (mode == "post" and rules["rules"].get("post_format", "REEL").upper() == "REEL")
    )
    make_video = wants_video and has_ffmpeg
    if wants_video and not has_ffmpeg:
        print("[main] ffmpeg not installed locally; rendering static JPG preview only.")

    story_stock_ids = []
    story_vo_provider = None
    story_vo_error = None
    if mode == "story" and make_video:
        from stock_media import fetch_scene_media
        with tempfile.TemporaryDirectory() as st_tmp:
            used_stock_urls = set(history.get("used_stock_urls", []))
            st_q = copy_data.get("video_query") or copy_data.get("stock_query", "healthy snack bowl")
            story_idx_check = len(history.get("stories", []))
            cons_broll_dir = os.path.join(ROOT, "assets", "broll", "consumer")
            local_cons_clips = (
                sorted(
                    os.path.join(cons_broll_dir, f)
                    for f in os.listdir(cons_broll_dir)
                    if not f.startswith(".") and f.lower().endswith(".mp4")
                )
                if os.path.isdir(cons_broll_dir)
                else []
            )
            # Story Beat 1 ALWAYS starts with an authentic local Yummy Mithila consumer B-roll video!
            used_local_story = set()
            if local_cons_clips:
                pick_st_1 = local_cons_clips[story_idx_check % len(local_cons_clips)]
                used_local_story.add(pick_st_1)
                st_media = {
                    "type": "video",
                    "path": pick_st_1,
                    "source_id": f"local-cons:{os.path.basename(pick_st_1)}",
                }
            else:
                st_media = fetch_scene_media(
                    query=st_q,
                    video_out=os.path.join(st_tmp, "story_broll_1.mp4"),
                    photo_out=os.path.join(st_tmp, "story_stock_1.jpg"),
                    used_urls=used_stock_urls,
                    prefer_video=True,
                    allow_wikimedia=False,
                    fallback_filename="scene1_evening_chai.jpg",
                )
            if st_media.get("source_id"):
                used_stock_urls.add(st_media["source_id"])
                story_stock_ids.append(st_media["source_id"])

            # Story Beat 2 ALWAYS uses a DISTINCT second B-roll video (never repeats Beat 1!)
            rem_local = [c for c in local_cons_clips if c not in used_local_story]
            if rem_local and (story_idx_check % 2 == 0):
                pick_st_2 = rem_local[(story_idx_check + 1) % len(rem_local)]
                st_media_b2 = {
                    "type": "video",
                    "path": pick_st_2,
                    "source_id": f"local-cons:{os.path.basename(pick_st_2)}",
                }
            else:
                st_media_b2 = fetch_scene_media(
                    query=st_q,
                    video_out=os.path.join(st_tmp, "story_broll_2.mp4"),
                    photo_out=os.path.join(st_tmp, "story_stock_2.jpg"),
                    used_urls=used_stock_urls,
                    prefer_video=True,
                    allow_wikimedia=False,
                    fallback_filename="scene3_roasted_makhana.jpg",
                )
            if st_media_b2.get("source_id"):
                used_stock_urls.add(st_media_b2["source_id"])
                story_stock_ids.append(st_media_b2["source_id"])
            default_vo_beats = [
                "सुबह ग्यारह बजे की चाय के साथ आप क्या खाते हो? बिस्किट और नमकीन, या हल्का रोस्टेड मखाना?",
                "आज की हेल्दी आदत, स्नैक पैकेट के पीछे ऑयल ज़रूर पढ़ें। पाम ऑयल छोड़ो, ऑलिव ऑयल रोस्टेड चुनें।",
                "यमी मिथिला का रोस्टेड मखाना है सौ प्रतिशत होममेड, ऑलिव ऑयल में रोस्टेड और ज़ीरो प्रिजर्वेटिव्स के साथ।",
                "फ्लिपकार्ट पर यमी मिथिला सर्च करके आज ही ऑर्डर करें, या नीचे मखाना रिप्लाई करके डायरेक्ट लिंक पाएं!",
            ]
            vo_lines = copy_data.get("beat_voiceovers_hi") or default_vo_beats
            if len(vo_lines) != 4:
                vo_lines = default_vo_beats
            vo_path, beat_wins, st_dur = None, None, float(rules["rules"].get("story_duration_seconds", 20.0))
            story_vo_provider = "music-only"
            story_vo_error = None
            if vo_cfg.get("enabled", True):
                try:
                    st_voice = vo_cfg.get("story_voice", "hi-IN-MadhurNeural")
                    vo_data = generate_scene_voiceovers(
                        scenes=[{"voiceover_hi": ln, "subtitle_en": ln} for ln in vo_lines],
                        work_dir=st_tmp,
                        voice=st_voice,
                        gemini_voice=vo_cfg.get("gemini_story_voice", "Puck"),
                        style_note="warm, clear, friendly Indian male wellness host, comfortable natural conversational pace",
                        speed_factor=1.0,
                        tail_sec=float(vo_cfg.get("tail_seconds", 0.85)),
                    )
                    vo_path = vo_data["voiceover_path"]
                    beat_wins = vo_data["scenes"]
                    st_dur = max(18.0, vo_data["total_duration"])
                    story_vo_provider = vo_data.get("provider")
                except Exception as e:
                    story_vo_error = str(e)[:280]
                    print(f"[main] Story male voiceover fallback to music-only: {e}")
            story_idx = len(history.get("stories", []))
            fk_links = rules.get("post", {}).get("flipkart_links", [])
            if fk_links:
                copy_data["featured_product"] = fk_links[story_idx % len(fk_links)]
            # Distinct product jar photo for Beat 4 so Beat 3 (model) and Beat 4 (jar) never repeat
            jar_alt_name = pick_non_repeating_image(
                history, no_repeat_days=2, exclude={chosen_image}, allowed=branded_jars or None
            )
            prod_alt_path = os.path.join(PACKAGING_DIR, jar_alt_name)
            render_res = render_morning_story(
                story_data=copy_data,
                jar_image_path=image_path,
                product_image_path=prod_alt_path if os.path.exists(prod_alt_path) else image_path,
                stock_image_path=st_media.get("path") if st_media.get("type") == "image" else None,
                story_media=st_media,
                story_media_b2=st_media_b2,
                story_index=story_idx,
                output_dir=PUBLISHED_DIR,
                music_path=music_path,
                voiceover_path=vo_path,
                beat_windows=beat_wins,
                duration_sec=st_dur,
                fps=int(rules["rules"].get("fps", 30)),
            )
    else:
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
        "music_genre": actual_genre,
        "theme": render_res["theme"],
        "headline": copy_data["headline"],
        "caption": copy_data.get("full_caption", ""),
        "is_video": make_video,
        "media_rel_path": media_rel.replace("\\", "/"),
        "stock_ids": story_stock_ids,
        "vo_provider": story_vo_provider,
        "vo_error": story_vo_error,
    }
    if not dry_run:
        save_json(PENDING_META_PATH, meta)

    print(
        f"[main] Prepared {mode.upper()} | Image: {chosen_image} | "
        f"Music: {chosen_music} ({actual_genre}) | Theme: {render_res['theme']} | "
        f"VO: {story_vo_provider}"
    )
    return meta


def publish(mode: str, skip_if_posted_today: bool = False) -> None:
    history = load_json(HISTORY_PATH)
    if should_skip_today(history, mode, skip_if_posted_today):
        return
    meta = load_json(PENDING_META_PATH)
    if meta["mode"] != mode:
        raise RuntimeError(f"Pending meta mode mismatch: expected {mode}, got {meta['mode']}")

    repo = os.environ["GITHUB_REPOSITORY"].strip()
    branch = os.environ.get("GITHUB_REF_NAME", "main").strip()
    cache_bust = int(datetime.datetime.now(datetime.timezone.utc).timestamp())
    media_url = f"https://raw.githubusercontent.com/{repo}/{branch}/{meta['media_rel_path']}?v={cache_bust}"
    cover_url = None
    if mode == "post" and meta.get("is_video") and meta.get("cover_rel_path"):
        cover_url = f"https://raw.githubusercontent.com/{repo}/{branch}/{meta['cover_rel_path']}?v={cache_bust}"

    ig_media_id = publish_to_instagram(
        media_url=media_url,
        mode=mode,
        is_video=meta["is_video"],
        caption=meta.get("caption", ""),
        cover_url=cover_url,
    )
    if mode == "post" and meta.get("is_video") and ig_media_id:
        first_comments = [
            "Sach batao — chai ke saath biscuits ya kuch light & crunchy? Hum dono toh roasted makhana hi chunte hain! 👇",
            "Ritik loves Fiery Peri 🔥 & Rashmi loves Minty Salted 🌿 — aapki team kaun si hai?",
            "Kabhi snack packet ke peeche oil check kiya hai? Honest answer drop karo 👇",
            "5 PM bhookh hits different… ghar mein sabse pehle kaun sa jar khatam hota hai? 😅",
            "Comment MAKHANA aur hum DM mein Flipkart links bhej denge (Minty Salted, Fiery Peri, Cream & Onion, Tomato Twist & more)!",
        ]
        first_comment = (meta.get("first_comment") or "").strip() or random.choice(first_comments)
        post_first_comment(ig_media_id, first_comment)

    history = load_json(HISTORY_PATH)
    bucket = "posts" if mode == "post" else "stories"
    history.setdefault(bucket, []).append({
        "date": meta["date"],
        "day_number": meta.get("day_number"),
        "image": meta["image"],
        "model_image": meta.get("model_image"),
        "cover_source": meta.get("cover_source"),
        "music": meta.get("music"),
        "music_genre": meta.get("music_genre"),
        "theme": meta["theme"],
        "headline": meta["headline"],
        "vo_provider": meta.get("vo_provider"),
        "ig_media_id": ig_media_id,
    })
    if meta.get("stock_ids"):
        existing_used = list(history.get("used_stock_urls", []))
        for sid in meta["stock_ids"]:
            if sid and sid not in existing_used:
                existing_used.append(sid)
        # Keep last 120 used stock IDs so history stays compact
        history["used_stock_urls"] = existing_used[-120:]
    save_json(HISTORY_PATH, history)
    if mode == "post" and meta.get("from_queue"):
        for qf in (QUEUED_REEL_MP4, QUEUED_REEL_META):
            if os.path.exists(qf):
                os.remove(qf)
        print("[main] Cleared one-time queued_next_reel after publishing.")
    print(f"[main] Recorded {mode} in data/history.json.")


def main():
    parser = argparse.ArgumentParser(description="Yummy Mithila Instagram Autopost")
    parser.add_argument("--mode", choices=["post", "story"], required=True)
    parser.add_argument("--prepare-only", action="store_true")
    parser.add_argument("--publish-only", action="store_true")
    parser.add_argument("--dry-run", action="store_true")
    parser.add_argument("--skip-if-posted-today", action="store_true")
    args = parser.parse_args()

    if args.publish_only:
        publish(args.mode, skip_if_posted_today=args.skip_if_posted_today)
    else:
        prepare(args.mode, dry_run=args.dry_run, skip_if_posted_today=args.skip_if_posted_today)


if __name__ == "__main__":
    main()
