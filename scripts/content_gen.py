"""Generate fresh, rule-compliant Instagram Post & Story copy + topic-matched music genre via Gemini API."""
import json
import os
import random
import re
import requests

VALID_GENRES = (
    "indian_and_world",
    "happy_and_upbeat",
    "lofi_and_chill",
    "reels_beats",
    "funk_and_groove",
)

FALLBACK_POSTS = [
    {
        "eyebrow": "MAKHANA SUPERFOOD",
        "headline": "Crunch Smart. Feel Light.",
        "subheadline": "Low in calories, rich in plant protein & fiber for guilt-free evening snacking.",
        "pills": ["High Protein", "Low Calorie", "Olive Oil Roasted"],
        "music_genre": "funk_and_groove",
        "caption": (
            "Craving something crunchy at 5 PM without the post-snack guilt? "
            "Roasted Makhana from Mithila is naturally light, packed with plant protein, "
            "and gentle on digestion—no deep frying, no preservatives.\n\n"
            "Bring home the authentic taste of Yummy Mithila today. "
            "Search 'Yummy Mithila' and Buy on Flipkart!"
        ),
    },
    {
        "eyebrow": "DAILY WELLNESS BENEFIT",
        "headline": "Clean Energy That Lasts",
        "subheadline": "Low glycemic index fox nuts keep your afternoon energy steady without sugar crashes.",
        "pills": ["Low Glycemic", "Antioxidant Rich", "100% Homemade"],
        "music_genre": "reels_beats",
        "caption": (
            "Skip the heavy afternoon slump. Makhana releases energy slowly thanks to its "
            "low glycemic index, making it the ultimate desk and chai-time companion.\n\n"
            "Roasted in olive oil with zero preservatives—straight from Mithila's kitchens. "
            "Buy Yummy Mithila Roasted Makhana on Flipkart today!"
        ),
    },
    {
        "eyebrow": "HEART-FRIENDLY SNACK",
        "headline": "Zero Trans Fat. Pure Crunch.",
        "subheadline": "Naturally rich in magnesium and potassium to support everyday active living.",
        "pills": ["Zero Trans Fat", "Magnesium Rich", "Preservative-Free"],
        "music_genre": "reels_beats",
        "caption": (
            "Good snacking shouldn't mean compromising on taste. Makhana is naturally low "
            "in saturated fat and packed with essential minerals like magnesium and potassium.\n\n"
            "Upgrade your snack shelf with Yummy Mithila—available in Minty Salted, "
            "Cream & Onion, Tomato Twist, and Fiery Peri. Buy on Flipkart now!"
        ),
    },
    {
        "eyebrow": "GUT-FRIENDLY CHOICE",
        "headline": "Light On Your Stomach",
        "subheadline": "Naturally gluten-free and rich in dietary fiber so you stay full without feeling heavy.",
        "pills": ["Gluten-Free", "Fiber Rich", "Small Batch"],
        "music_genre": "lofi_and_chill",
        "caption": (
            "Fried chips leave you sluggish—roasted makhana keeps you light and satisfied. "
            "Naturally gluten-free and rich in fiber, it's the snack your whole family can enjoy.\n\n"
            "Taste tradition with Yummy Mithila. Order your favourite flavours on Flipkart!"
        ),
    },
    {
        "eyebrow": "PROTEIN POWER",
        "headline": "Your Post-Workout Crunch",
        "subheadline": "Wholesome plant protein and calcium in every handful—roasted, never fried.",
        "pills": ["Plant Protein", "Calcium Source", "Roasted Fresh"],
        "music_genre": "reels_beats",
        "caption": (
            "Refuel smart after a walk, workout, or busy workday. Makhana brings together "
            "plant protein, calcium, and irresistible crunch in every bite.\n\n"
            "100% homemade with pure ingredients. Buy Yummy Mithila on Flipkart today!"
        ),
    },
    {
        "eyebrow": "TRADITION MEETS HEALTH",
        "headline": "Ancient Mithila Superfood",
        "subheadline": "Handpicked fox nuts packed with antioxidants for glowing, everyday wellness.",
        "pills": ["Antioxidants", "Pure Ingredients", "Mithila Heritage"],
        "music_genre": "indian_and_world",
        "caption": (
            "Before 'superfoods' were a trend, Mithila kitchens already knew the magic of makhana. "
            "Rich in antioxidants and roasted in olive oil, every jar is pure comfort and crunch.\n\n"
            "Experience authentic Mithila flavours—Buy Yummy Mithila on Flipkart!"
        ),
    },
    {
        "eyebrow": "SMART FAMILY SNACK",
        "headline": "Kids Love It. Parents Trust It.",
        "subheadline": "No artificial flavours, no chemicals—just clean, crunchy roasted makhana.",
        "pills": ["No Chemicals", "Zero Preservatives", "Family Favourite"],
        "music_genre": "happy_and_upbeat",
        "caption": (
            "Finding a snack that tastes amazing AND has a clean ingredient list shouldn't be hard. "
            "Yummy Mithila Roasted Makhana is crafted in small batches with zero preservatives.\n\n"
            "Stock up on our bestselling flavours—Buy on Flipkart today!"
        ),
    },
]

FALLBACK_STORIES = [
    {
        "eyebrow": "HEALTHY HABIT #1",
        "headline": "Swap 5 PM Chips For Crunch",
        "habit_tip": "Keep a jar of roasted makhana at your desk so evening cravings stay clean and light.",
        "cta_text": "Buy Healthy Makhana on Flipkart",
        "music_genre": "funk_and_groove",
    },
    {
        "eyebrow": "MORNING WELLNESS TIP",
        "headline": "Hydrate First, Snack Smart",
        "habit_tip": "Start with water and pair your mid-morning tea with protein-rich roasted makhana.",
        "cta_text": "Buy Healthy Makhana on Flipkart",
        "music_genre": "happy_and_upbeat",
    },
    {
        "eyebrow": "CLEAN EATING HABIT",
        "headline": "Read The Back Of The Pack",
        "habit_tip": "Choose snacks with zero preservatives and olive-oil roasting over deep-fried namkeen.",
        "cta_text": "Buy Healthy Makhana on Flipkart",
        "music_genre": "lofi_and_chill",
    },
    {
        "eyebrow": "SMART SNACKING",
        "headline": "Eat Mindfully, Not Heavily",
        "habit_tip": "Portion a handful of crunchy fox nuts between meals to stay full and energized all day.",
        "cta_text": "Buy Healthy Makhana on Flipkart",
        "music_genre": "indian_and_world",
    },
    {
        "eyebrow": "DAILY HABIT CHECK",
        "headline": "Ditch Refined Sugar Cravings",
        "habit_tip": "Beat late-night munchies with light, fiber-rich Yummy Mithila Roasted Makhana.",
        "cta_text": "Buy Healthy Makhana on Flipkart",
        "music_genre": "lofi_and_chill",
    },
    {
        "eyebrow": "WELLNESS ROUTINE",
        "headline": "Fuel Your Workday Cleanly",
        "habit_tip": "Swap heavy biscuits for low-glycemic makhana to stay focused without afternoon slumps.",
        "cta_text": "Buy Healthy Makhana on Flipkart",
        "music_genre": "reels_beats",
    },
    {
        "eyebrow": "FAMILY FOOD HABIT",
        "headline": "Keep Healthy Snacks Visible",
        "habit_tip": "When wholesome roasted makhana is on the kitchen counter, everyone reaches for better food.",
        "cta_text": "Buy Healthy Makhana on Flipkart",
        "music_genre": "happy_and_upbeat",
    },
]


def _extract_json(text: str) -> dict:
    text = text.strip()
    match = re.search(r"\{.*\}", text, re.DOTALL)
    if match:
        return json.loads(match.group(0))
    return json.loads(text)


def infer_music_genre(copy_data: dict, rules: dict) -> str:
    """Validate Gemini's chosen genre or infer the best matching genre from keywords."""
    g = str(copy_data.get("music_genre", "")).strip().lower()
    if g in VALID_GENRES:
        return g

    text_blob = " ".join(
        str(copy_data.get(k, "")) for k in ("eyebrow", "headline", "subheadline", "habit_tip", "caption")
    ).lower()
    genres_cfg = rules.get("music_rules", {}).get("genres", {})
    best_genre, best_score = "indian_and_world", -1
    for genre_key, cfg in genres_cfg.items():
        score = sum(1 for kw in cfg.get("keywords", []) if kw.lower() in text_blob)
        if score > best_score:
            best_score = score
            best_genre = genre_key
    return best_genre


def generate_copy(mode: str, rules: dict, recent_headlines: list[str]) -> dict:
    api_key = os.environ.get("GEMINI_API_KEY", "").strip()
    recent_str = ", ".join(recent_headlines[-14:]) if recent_headlines else "None"

    genre_guide = "\n".join(
        f'- "{k}": {v["description"]}'
        for k, v in rules.get("music_rules", {}).get("genres", {}).items()
    )

    if mode == "post":
        prompt = f"""You are a senior social media copywriter for "{rules['brand']['name']}" ({rules['brand']['handle']}), an authentic Indian brand selling homemade, olive-oil roasted, preservative-free Mithila makhana (fox nuts) on Flipkart.

Create fresh content for today's 6 PM Instagram Post.
Rules:
- Focus strictly on ONE specific health benefit of makhana (e.g., high plant protein, low calorie, gluten-free, rich in magnesium/calcium, antioxidant-rich, low glycemic index, gut-friendly fiber, zero trans fat, heart-friendly, great for kids/office snacking).
- Include a clear "Buy on Flipkart" call-to-action.
- Do NOT repeat or closely paraphrase any of these recent headlines: {recent_str}
- Never make medical cure claims and never mention AI.
- Pick the single most relevant background music genre for this topic from these exact keys:
{genre_guide}

Return ONLY valid JSON with these exact keys:
{{
  "eyebrow": "2-3 UPPERCASE WORDS (e.g. MAKHANA SUPERFOOD)",
  "headline": "3-5 punchy words (max 28 chars, looks great in large editorial serif)",
  "subheadline": "1 crisp sentence explaining the benefit (max 90 chars)",
  "pills": ["2-word badge", "2-word badge", "2-word badge"],
  "music_genre": "one exact genre key from the list above",
  "caption": "Engaging 2-paragraph Instagram caption (60-90 words) highlighting the makhana benefit and ending with a clear 'Buy Yummy Mithila on Flipkart' CTA. Do NOT include hashtags (we append them automatically)."
}}"""
    else:
        prompt = f"""You are a senior social media copywriter for "{rules['brand']['name']}" ({rules['brand']['handle']}), an authentic Indian brand selling healthy, homemade, olive-oil roasted makhana on Flipkart.

Create fresh content for today's 11 AM Instagram Story.
Rules:
- Share ONE simple, actionable daily healthy food habit (e.g., swapping fried evening snacks, mindful portioning, reading ingredient labels, staying hydrated before snacking, avoiding refined sugar slumps, packing clean travel/office snacks).
- Connect it naturally to choosing healthy makhana from Yummy Mithila and include a clear "Buy on Flipkart" CTA.
- Do NOT repeat or closely paraphrase any of these recent headlines: {recent_str}
- Never mention AI.
- Pick the single most relevant background music genre for this topic from these exact keys:
{genre_guide}

Return ONLY valid JSON with these exact keys:
{{
  "eyebrow": "2-3 UPPERCASE WORDS (e.g. DAILY HEALTHY HABIT)",
  "headline": "3-5 punchy words (max 28 chars)",
  "habit_tip": "1 crisp, motivating tip (max 105 chars) linking the healthy habit to Yummy Mithila makhana",
  "cta_text": "Buy Healthy Makhana on Flipkart",
  "music_genre": "one exact genre key from the list above"
}}"""

    if api_key:
        url = f"https://generativelanguage.googleapis.com/v1beta/models/gemini-2.5-flash:generateContent?key={api_key}"
        payload = {
            "contents": [{"parts": [{"text": prompt}]}],
            "generationConfig": {
                "temperature": 0.85,
                "responseMimeType": "application/json",
            },
        }
        try:
            resp = requests.post(url, json=payload, timeout=30)
            if resp.status_code == 200:
                raw_text = resp.json()["candidates"][0]["content"]["parts"][0]["text"]
                data = _extract_json(raw_text)
                if mode == "post" and all(k in data for k in ("eyebrow", "headline", "subheadline", "pills", "caption")):
                    data["pills"] = [str(p)[:22] for p in data["pills"][:3]]
                    data["music_genre"] = infer_music_genre(data, rules)
                    hashtags = " ".join(rules["post"]["hashtags"])
                    data["full_caption"] = f"{data['caption'].strip()}\n\n{hashtags}"
                    return data
                if mode == "story" and all(k in data for k in ("eyebrow", "headline", "habit_tip")):
                    data.setdefault("cta_text", "Buy Healthy Makhana on Flipkart")
                    data["music_genre"] = infer_music_genre(data, rules)
                    return data
        except Exception as e:
            print(f"[content_gen] Gemini API fallback triggered: {e}")

    # Curated fallback (guarantees zero missed days)
    pool = FALLBACK_POSTS if mode == "post" else FALLBACK_STORIES
    unused = [item for item in pool if item["headline"] not in recent_headlines]
    chosen = dict(random.choice(unused or pool))
    chosen["music_genre"] = infer_music_genre(chosen, rules)
    if mode == "post":
        hashtags = " ".join(rules["post"]["hashtags"])
        chosen["full_caption"] = f"{chosen['caption'].strip()}\n\n{hashtags}"
    return chosen
