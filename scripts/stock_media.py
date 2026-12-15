"""Fetch free, zero-watermark, contextual real photographs from Wikimedia Commons for Reel scenes."""
import os
import requests

ROOT = os.path.dirname(os.path.dirname(__file__))
STOCK_CACHE_DIR = os.path.join(ROOT, "assets", "stock")

USER_AGENT = "YummyMithilaReelBot/1.0 (https://www.yummymithila.com; contact@yummymithila.com)"


def fetch_stock_image(query: str, out_path: str, fallback_filename: str | None = None) -> str | None:
    """
    Search Wikimedia Commons for a real, free, high-res JPEG/PNG photograph matching `query`.
    Downloads to `out_path` (width <= 1400px). Falls back to `assets/stock/<fallback_filename>`.
    """
    os.makedirs(os.path.dirname(out_path), exist_ok=True)
    headers = {"User-Agent": USER_AGENT}
    try:
        params = {
            "action": "query",
            "format": "json",
            "generator": "search",
            "gsrnamespace": "6",  # File namespace
            "gsrsearch": f"{query} filetype:bitmap",
            "gsrlimit": "8",
            "prop": "imageinfo",
            "iiprop": "url|size|mime",
            "iiurlwidth": "1400",
        }
        resp = requests.get(
            "https://commons.wikimedia.org/w/api.php",
            params=params,
            headers=headers,
            timeout=15,
        )
        if resp.status_code == 200:
            pages = resp.json().get("query", {}).get("pages", {})
            candidates = []
            for p in pages.values():
                info = (p.get("imageinfo") or [{}])[0]
                mime = info.get("mime", "")
                w = int(info.get("width", 0))
                h = int(info.get("height", 0))
                url = info.get("thumburl") or info.get("url")
                if url and mime in ("image/jpeg", "image/png") and w >= 700 and h >= 500:
                    # Prefer natural photo aspect ratios (not extreme banners)
                    ratio = max(w / h, h / w)
                    if ratio <= 2.1:
                        candidates.append((w * h, url))
            candidates.sort(reverse=True)
            for _, url in candidates[:3]:
                img_resp = requests.get(url, headers=headers, timeout=20)
                if img_resp.status_code == 200 and len(img_resp.content) > 25_000:
                    with open(out_path, "wb") as f:
                        f.write(img_resp.content)
                    return out_path
    except Exception as e:
        print(f"[stock_media] Wikimedia search fallback for '{query}': {e}")

    if fallback_filename:
        fb = os.path.join(STOCK_CACHE_DIR, fallback_filename)
        if os.path.exists(fb):
            return fb
    return None
