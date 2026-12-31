"""
Royalty-free, zero-watermark contextual photo & video B-roll fetcher for Yummy Mithila Reels.
Priority cascade per scene:
  1) Coverr Videos API (free non-premium HD MP4 B-roll — requires COVERR_API_KEY)
  2) Pexels Videos API (optional backup — requires PEXELS_API_KEY)
  3) Pixabay Videos API (optional backup — requires PIXABAY_API_KEY)
  4) Unsplash Photos API (high-res portrait JPG — requires UNSPLASH_ACCESS_KEY)
  5) Pexels Photos API (optional backup — requires PEXELS_API_KEY)
  6) Pixabay Photos API (optional backup — requires PIXABAY_API_KEY)
  7) Wikimedia Commons Photos API (zero-key fallback)
  8) Local cached stock image (last resort only)

Features:
- Skips any URL already present in `used_urls` so consecutive Reels never reuse the same clip/photo.
- Brand-safety filter drops clips/photos whose titles/tags reference third-party snack brands.
- Never uses watermarked stock libraries.
"""
import os
import re
import requests

ROOT = os.path.dirname(os.path.dirname(__file__))
STOCK_CACHE_DIR = os.path.join(ROOT, "assets", "stock")
USER_AGENT = "YummyMithilaReelBot/2.0 (https://www.yummymithila.com; contact@yummymithila.com)"

# Filter out third-party packaged snack / beverage brands from stock results
BLOCKED_BRAND_TERMS = (
    "lays", "lay's", "doritos", "kurkure", "pringles", "cheetos", "ruffles",
    "haldiram", "bikaji", "balaji", "binge", "bingo", "uncle chips", "parle",
    "britannia", "oreo", "cadbury", "nestle", "maggi", "coca cola", "coca-cola",
    "pepsi", "sprite", "fanta", "mcdonald", "kfc", "burger king", "starbucks",
    "logo", "trademark", "packaging", "label", "supermarket shelf",
    "packet", "pouch", "chlorofeel", "serampore", "foods and spices", "call:",
    "whatsapp", "www.", "grocery", "barcode", "brand", "printed bag",
)

# Reject irrelevant dry-fruits / generic nuts so stock clips never show kaju, almonds, etc.
IRRELEVANT_FOOD_TERMS = (
    "cashew", "kaju", "almond", "badam", "walnut", "akhrot",
    "pistachio", "pista", "peanut", "moongfali", "groundnut",
    "mixed nuts", "mix nuts", "assorted nuts", "dry fruit", "dryfruit",
    "trail mix", "hazelnut", "pecan", "macadamia", "popcorn",
    "granola", "raisin", "kishmish", "dates ", "khajoor", "chestnut",
    "pine nut", "pumpkin seed", "sunflower seed", "muesli", "oats bowl",
)


def _is_brand_safe(text: str) -> bool:
    low = (text or "").lower()
    if any(term in low for term in BLOCKED_BRAND_TERMS):
        return False
    if any(term in low for term in IRRELEVANT_FOOD_TERMS):
        return False
    return True


def _download_file(url: str, out_path: str, min_bytes: int = 25_000, timeout: int = 35) -> bool:
    try:
        r = requests.get(url, headers={"User-Agent": USER_AGENT}, timeout=timeout, stream=True)
        if r.status_code != 200:
            return False
        total = 0
        with open(out_path, "wb") as f:
            for chunk in r.iter_content(chunk_size=65536):
                if chunk:
                    f.write(chunk)
                    total += len(chunk)
                    # Safety cap: keep B-roll clips under 28 MB so GitHub runners stay fast
                    if total > 28 * 1024 * 1024:
                        return False
        return total >= min_bytes
    except Exception:
        return False


def _fetch_coverr_video(query: str, out_mp4: str, used_urls: set[str]) -> str | None:
    key = os.environ.get("COVERR_API_KEY", "").strip()
    if not key:
        return None
    headers = {"Authorization": f"Bearer {key}", "User-Agent": USER_AGENT}
    # Try vertical portrait clips first, then any free non-premium clip (center-cropped to 9:16)
    for filter_expr in ("is_vertical:true,is_premium:false,-is_ai_generated:true", "is_premium:false,-is_ai_generated:true"):
        try:
            resp = requests.get(
                "https://api.coverr.co/videos",
                headers=headers,
                params={
                    "query": query,
                    "page_size": 12,
                    "urls": "true",
                    "filter": filter_expr,
                    "sort": "popular",
                },
                timeout=15,
            )
            if resp.status_code != 200:
                continue
            data = resp.json()
            hits = data.get("hits") or data.get("videos") or []
            for vid in hits:
                # Strictly skip premium clips so Demo keys never receive watermarked files
                if vid.get("is_premium") or vid.get("premium"):
                    continue
                title_tags = " ".join([
                    str(vid.get("title") or ""),
                    str(vid.get("description") or ""),
                    " ".join(vid.get("tags") or []),
                ])
                if not _is_brand_safe(title_tags):
                    continue
                dur = float(vid.get("duration") or 0)
                if dur and (dur < 3 or dur > 60):
                    continue
                urls = vid.get("urls") or {}
                dl_url = urls.get("mp4") or urls.get("mp4_download") or urls.get("mp4_preview") or ""
                canon_id = f"coverr-vid:{vid.get('id')}"
                if not dl_url or canon_id in used_urls or dl_url in used_urls:
                    continue
                if _download_file(dl_url, out_mp4, min_bytes=80_000, timeout=40):
                    print(f"[stock_media] Coverr VIDEO hit for '{query}': {canon_id}")
                    return canon_id
        except Exception as e:
            print(f"[stock_media] Coverr video error for '{query}': {e}")
    return None


def _fetch_pexels_video(query: str, out_mp4: str, used_urls: set[str]) -> str | None:
    key = os.environ.get("PEXELS_API_KEY", "").strip()
    if not key:
        return None
    try:
        resp = requests.get(
            "https://api.pexels.com/videos/search",
            headers={"Authorization": key, "User-Agent": USER_AGENT},
            params={"query": query, "per_page": 10, "orientation": "portrait", "size": "medium"},
            timeout=15,
        )
        if resp.status_code != 200:
            return None
        for vid in resp.json().get("videos", []):
            page_url = vid.get("url", "")
            if not _is_brand_safe(page_url):
                continue
            dur = float(vid.get("duration") or 0)
            if dur < 3 or dur > 45:
                continue
            files = [
                f for f in vid.get("video_files", [])
                if f.get("file_type") == "video/mp4" and int(f.get("width") or 0) >= 540
            ]
            # Prefer portrait HD around 720–1080px wide for fast download + crisp render
            files.sort(key=lambda f: abs(int(f.get("width") or 0) - 720))
            if not files:
                continue
            dl_url = files[0].get("link", "")
            canon_id = f"pexels-vid:{vid.get('id')}"
            if not dl_url or canon_id in used_urls or dl_url in used_urls:
                continue
            if _download_file(dl_url, out_mp4, min_bytes=80_000, timeout=40):
                print(f"[stock_media] Pexels VIDEO hit for '{query}': {canon_id}")
                return canon_id
    except Exception as e:
        print(f"[stock_media] Pexels video error for '{query}': {e}")
    return None


def _fetch_pixabay_video(query: str, out_mp4: str, used_urls: set[str]) -> str | None:
    key = os.environ.get("PIXABAY_API_KEY", "").strip()
    if not key:
        return None
    try:
        resp = requests.get(
            "https://pixabay.com/api/videos/",
            params={"key": key, "q": query, "video_type": "film", "per_page": 10, "safesearch": "true"},
            timeout=15,
        )
        if resp.status_code != 200:
            return None
        for hit in resp.json().get("hits", []):
            tags = hit.get("tags", "")
            if not _is_brand_safe(tags):
                continue
            dur = float(hit.get("duration") or 0)
            if dur < 3 or dur > 45:
                continue
            videos = hit.get("videos", {})
            chosen = videos.get("medium") or videos.get("large") or videos.get("small")
            if not chosen:
                continue
            dl_url = chosen.get("url", "")
            canon_id = f"pixabay-vid:{hit.get('id')}"
            if not dl_url or canon_id in used_urls or dl_url in used_urls:
                continue
            if _download_file(dl_url, out_mp4, min_bytes=80_000, timeout=40):
                print(f"[stock_media] Pixabay VIDEO hit for '{query}': {canon_id}")
                return canon_id
    except Exception as e:
        print(f"[stock_media] Pixabay video error for '{query}': {e}")
    return None


def _fetch_unsplash_photo(query: str, out_jpg: str, used_urls: set[str]) -> str | None:
    key = os.environ.get("UNSPLASH_ACCESS_KEY", "").strip()
    if not key:
        return None
    headers = {"Authorization": f"Client-ID {key}", "User-Agent": USER_AGENT}
    try:
        resp = requests.get(
            "https://api.unsplash.com/search/photos",
            headers=headers,
            params={
                "query": query,
                "per_page": 10,
                "orientation": "portrait",
                "content_filter": "high",
            },
            timeout=15,
        )
        if resp.status_code != 200:
            return None
        for photo in resp.json().get("results", []):
            alt = " ".join([
                str(photo.get("alt_description") or ""),
                str(photo.get("description") or ""),
            ])
            if not _is_brand_safe(alt):
                continue
            urls = photo.get("urls") or {}
            dl_url = urls.get("regular") or urls.get("full") or ""
            canon_id = f"unsplash-img:{photo.get('id')}"
            if not dl_url or canon_id in used_urls or dl_url in used_urls:
                continue
            if _download_file(dl_url, out_jpg, min_bytes=25_000, timeout=20):
                # Best-effort download tracking ping per Unsplash API guidelines
                dl_loc = (photo.get("links") or {}).get("download_location")
                if dl_loc:
                    try:
                        requests.get(dl_loc, headers=headers, timeout=8)
                    except Exception:
                        pass
                print(f"[stock_media] Unsplash PHOTO hit for '{query}': {canon_id}")
                return canon_id
    except Exception as e:
        print(f"[stock_media] Unsplash photo error for '{query}': {e}")
    return None


def _fetch_pexels_photo(query: str, out_jpg: str, used_urls: set[str]) -> str | None:
    key = os.environ.get("PEXELS_API_KEY", "").strip()
    if not key:
        return None
    try:
        resp = requests.get(
            "https://api.pexels.com/v1/search",
            headers={"Authorization": key, "User-Agent": USER_AGENT},
            params={"query": query, "per_page": 10, "orientation": "portrait"},
            timeout=15,
        )
        if resp.status_code != 200:
            return None
        for photo in resp.json().get("photos", []):
            alt = photo.get("alt", "")
            if not _is_brand_safe(alt):
                continue
            src = photo.get("src", {})
            dl_url = src.get("large2x") or src.get("large") or src.get("original")
            canon_id = f"pexels-img:{photo.get('id')}"
            if not dl_url or canon_id in used_urls or dl_url in used_urls:
                continue
            if _download_file(dl_url, out_jpg, min_bytes=25_000, timeout=20):
                print(f"[stock_media] Pexels PHOTO hit for '{query}': {canon_id}")
                return canon_id
    except Exception as e:
        print(f"[stock_media] Pexels photo error for '{query}': {e}")
    return None


def _fetch_pixabay_photo(query: str, out_jpg: str, used_urls: set[str]) -> str | None:
    key = os.environ.get("PIXABAY_API_KEY", "").strip()
    if not key:
        return None
    try:
        resp = requests.get(
            "https://pixabay.com/api/",
            params={
                "key": key,
                "q": query,
                "image_type": "photo",
                "orientation": "vertical",
                "per_page": 10,
                "safesearch": "true",
                "min_width": 600,
            },
            timeout=15,
        )
        if resp.status_code != 200:
            return None
        for hit in resp.json().get("hits", []):
            if not _is_brand_safe(hit.get("tags", "")):
                continue
            dl_url = hit.get("largeImageURL") or hit.get("webformatURL")
            canon_id = f"pixabay-img:{hit.get('id')}"
            if not dl_url or canon_id in used_urls or dl_url in used_urls:
                continue
            if _download_file(dl_url, out_jpg, min_bytes=25_000, timeout=20):
                print(f"[stock_media] Pixabay PHOTO hit for '{query}': {canon_id}")
                return canon_id
    except Exception as e:
        print(f"[stock_media] Pixabay photo error for '{query}': {e}")
    return None


def _fetch_wikimedia_photo(query: str, out_jpg: str, used_urls: set[str]) -> str | None:
    headers = {"User-Agent": USER_AGENT}
    # Try original query plus shorter simplified fallback
    words = [w for w in re.split(r"\s+", (query or "").strip()) if len(w) > 2]
    queries = [query]
    if len(words) > 2:
        queries.append(" ".join(words[:2]))

    for q in queries:
        try:
            resp = requests.get(
                "https://commons.wikimedia.org/w/api.php",
                params={
                    "action": "query",
                    "format": "json",
                    "generator": "search",
                    "gsrnamespace": "6",
                    "gsrsearch": f"{q} filetype:bitmap",
                    "gsrlimit": "12",
                    "prop": "imageinfo",
                    "iiprop": "url|size|mime",
                    "iiurlwidth": "1400",
                },
                headers=headers,
                timeout=15,
            )
            if resp.status_code != 200:
                continue
            pages = resp.json().get("query", {}).get("pages", {})
            candidates = []
            for p in pages.values():
                title = p.get("title", "")
                if not _is_brand_safe(title):
                    continue
                info = (p.get("imageinfo") or [{}])[0]
                mime = info.get("mime", "")
                w = int(info.get("width", 0))
                h = int(info.get("height", 0))
                url = info.get("thumburl") or info.get("url")
                if url and mime in ("image/jpeg", "image/png") and w >= 700 and h >= 500:
                    ratio = max(w / h, h / w)
                    if ratio <= 2.1 and url not in used_urls:
                        candidates.append((w * h, url))
            candidates.sort(reverse=True)
            for _, url in candidates[:4]:
                if _download_file(url, out_jpg, min_bytes=25_000, timeout=20):
                    print(f"[stock_media] Wikimedia PHOTO hit for '{q}'")
                    return url
        except Exception as e:
            print(f"[stock_media] Wikimedia search fallback for '{q}': {e}")
    return None


def fetch_scene_media(
    query: str,
    video_out: str,
    photo_out: str,
    used_urls: set[str] | None = None,
    prefer_video: bool = True,
    allow_wikimedia: bool = True,
    fallback_filename: str | None = None,
) -> dict:
    """
    Fetch the best royalty-free media asset (MP4 video clip preferred, photo fallback)
    for a Reel scene. Returns {"type": "video"|"image", "path": str|None, "source_id": str|None}.
    """
    used = used_urls if used_urls is not None else set()
    os.makedirs(os.path.dirname(photo_out), exist_ok=True)

    if prefer_video:
        sid = _fetch_coverr_video(query, video_out, used)
        if sid:
            used.add(sid)
            return {"type": "video", "path": video_out, "source_id": sid}
        sid = _fetch_pexels_video(query, video_out, used)
        if sid:
            used.add(sid)
            return {"type": "video", "path": video_out, "source_id": sid}
        sid = _fetch_pixabay_video(query, video_out, used)
        if sid:
            used.add(sid)
            return {"type": "video", "path": video_out, "source_id": sid}

    sid = _fetch_unsplash_photo(query, photo_out, used)
    if sid:
        used.add(sid)
        return {"type": "image", "path": photo_out, "source_id": sid}

    sid = _fetch_pexels_photo(query, photo_out, used)
    if sid:
        used.add(sid)
        return {"type": "image", "path": photo_out, "source_id": sid}

    sid = _fetch_pixabay_photo(query, photo_out, used)
    if sid:
        used.add(sid)
        return {"type": "image", "path": photo_out, "source_id": sid}

    if allow_wikimedia:
        sid = _fetch_wikimedia_photo(query, photo_out, used)
        if sid:
            used.add(sid)
            return {"type": "image", "path": photo_out, "source_id": sid}

    if fallback_filename:
        fb = os.path.join(STOCK_CACHE_DIR, fallback_filename)
        if os.path.exists(fb):
            print(f"[stock_media] WARNING: Using local fallback '{fallback_filename}' for '{query}'")
            return {"type": "image", "path": fb, "source_id": None}

    return {"type": "image", "path": None, "source_id": None}


def fetch_stock_image(query: str, out_path: str, fallback_filename: str | None = None, used_urls: set[str] | None = None) -> str | None:
    """Backward-compatible helper for Stories (photo only)."""
    res = fetch_scene_media(
        query=query,
        video_out=out_path + ".mp4",
        photo_out=out_path,
        used_urls=used_urls,
        prefer_video=False,
        fallback_filename=fallback_filename,
    )
    return res.get("path")
