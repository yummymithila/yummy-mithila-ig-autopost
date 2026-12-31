"""Alternating English / Hindi LinkedIn B2B Content Generator for Yummy Mithila.
- Every 1:15 PM post highlights a distributor pain point, pitches Yummy Mithila Roasted Makhana,
  and invites partners to connect and become distributors.
- Uses Gemini to generate fresh non-repeating card copy every day (with 10 EN + 10 HI fallback pool).
- Opens captions directly with 'Looking for FMCG distributors...' / 'FMCG डिस्ट्रीब्यूटर्स की तलाश है...'.
- NEVER quotes exact margin percentages or exact MOQ numbers.
"""
import json
import os
import random
import re
import time
import requests

GEMINI_TEXT_MODELS = [
    "gemini-2.5-flash",
    "gemini-2.5-flash-lite",
    "gemini-2.0-flash",
]

CONTACT_BLOCK_EN = (
    "Connect with us for our distributor kit & bulk pricing:\n"
    "WhatsApp / Call: +91 77399 21122\n"
    "Email: ritik@yummymithila.com | hello.yummymithila@gmail.com\n"
    "Website: www.yummymithila.com"
)

CONTACT_BLOCK_HI = (
    "डिस्ट्रीब्यूटर किट और बल्क प्राइसिंग के लिए संपर्क करें:\n"
    "व्हाट्सऐप / कॉल: +91 77399 21122\n"
    "ईमेल: ritik@yummymithila.com | hello.yummymithila@gmail.com\n"
    "वेबसाइट: www.yummymithila.com"
)

HASHTAGS_EN = (
    "#YummyMithila #RoastedMakhana #FMCGIndia #DistributorsWanted "
    "#HealthySnacking #MakeInIndia #Darbhanga #B2BIndia #SuperStockist"
)

HASHTAGS_HI = (
    "#YummyMithila #RoastedMakhana #FMCGIndia #DistributorsWanted "
    "#HealthySnacking #MakeInIndia #Darbhanga #BiharBusiness #B2BIndia"
)

# Expanded fallback pools — 10 EN + 10 HI distinct distributor pain points
CARD_POOL_EN = [
    {
        "id": "dead_stock",
        "kicker": "MAKHANA DISTRIBUTORS",
        "h1_lines": [("Tired of", False), ("Dead", True), ("Stock?", True)],
        "h2_lines": ["Low MOQ.", "Repeat Demand."],
        "h3_lines": ["Roasted Makhana", "Zero Preservatives"],
        "note_left": "Direct from Mithila",
        "note_right": "Pan-India Bulk Supply",
    },
    {
        "id": "thin_margins",
        "kicker": "MAKHANA DISTRIBUTORS",
        "h1_lines": [("Stuck With", False), ("Thin", True), ("Margins?", True)],
        "h2_lines": ["Low MOQ.", "Healthy Margins."],
        "h3_lines": ["Roasted Makhana", "Zero Preservatives"],
        "note_left": "Direct from Mithila",
        "note_right": "Pan-India Bulk Supply",
    },
    {
        "id": "high_moq",
        "kicker": "MAKHANA DISTRIBUTORS",
        "h1_lines": [("Forced to", False), ("Buy High", True), ("MOQ?", True)],
        "h2_lines": ["Start Lean.", "Fast Rotation."],
        "h3_lines": ["Roasted Makhana", "Zero Preservatives"],
        "note_left": "Direct from Mithila",
        "note_right": "Pan-India Bulk Supply",
    },
    {
        "id": "slow_shelves",
        "kicker": "MAKHANA DISTRIBUTORS",
        "h1_lines": [("Snacks Not", False), ("Moving", True), ("Fast?", True)],
        "h2_lines": ["High Repeat.", "Clean Label."],
        "h3_lines": ["Roasted Makhana", "Zero Preservatives"],
        "note_left": "Direct from Mithila",
        "note_right": "Pan-India Bulk Supply",
    },
    {
        "id": "copycat_brands",
        "kicker": "MAKHANA DISTRIBUTORS",
        "h1_lines": [("Too Many", False), ("Same", True), ("Snacks?", True)],
        "h2_lines": ["Stand Out.", "Earn Better."],
        "h3_lines": ["Roasted Makhana", "Zero Preservatives"],
        "note_left": "Direct from Mithila",
        "note_right": "Pan-India Bulk Supply",
    },
    {
        "id": "late_dispatch",
        "kicker": "MAKHANA DISTRIBUTORS",
        "h1_lines": [("Tired of", False), ("Late", True), ("Supply?", True)],
        "h2_lines": ["Fresh Batches.", "On-Time Dispatch."],
        "h3_lines": ["Roasted Makhana", "Zero Preservatives"],
        "note_left": "Direct from Mithila",
        "note_right": "Pan-India Bulk Supply",
    },
    {
        "id": "weak_repeat",
        "kicker": "MAKHANA DISTRIBUTORS",
        "h1_lines": [("No Repeat", False), ("Orders", True), ("Coming?", True)],
        "h2_lines": ["Bold Flavours.", "Family Favourite."],
        "h3_lines": ["Roasted Makhana", "Zero Preservatives"],
        "note_left": "Direct from Mithila",
        "note_right": "Pan-India Bulk Supply",
    },
    {
        "id": "damaged_packs",
        "kicker": "MAKHANA DISTRIBUTORS",
        "h1_lines": [("Losing Cash", False), ("on Broken", True), ("Packs?", True)],
        "h2_lines": ["Sturdy Jars.", "Shelf-Ready Look."],
        "h3_lines": ["Roasted Makhana", "Zero Preservatives"],
        "note_left": "Direct from Mithila",
        "note_right": "Pan-India Bulk Supply",
    },
    {
        "id": "palm_oil_pushback",
        "kicker": "MAKHANA DISTRIBUTORS",
        "h1_lines": [("Buyers", False), ("Skipping", True), ("Palm Oil?", True)],
        "h2_lines": ["Olive-Oil Roasted.", "Clean Taste."],
        "h3_lines": ["Roasted Makhana", "Zero Preservatives"],
        "note_left": "Direct from Mithila",
        "note_right": "Pan-India Bulk Supply",
    },
    {
        "id": "zero_support",
        "kicker": "MAKHANA DISTRIBUTORS",
        "h1_lines": [("Left Alone", False), ("After", True), ("Billing?", True)],
        "h2_lines": ["Direct Brand.", "Fast Support."],
        "h3_lines": ["Roasted Makhana", "Zero Preservatives"],
        "note_left": "Direct from Mithila",
        "note_right": "Pan-India Bulk Supply",
    },
]

CARD_POOL_HI = [
    {
        "id": "hi_dead_stock",
        "kicker": "मखाना डिस्ट्रीब्यूटर्स",
        "h1_lines": [("डेड स्टॉक", True), ("से परेशान", False), ("हैं क्या?", False)],
        "h2_line1_parts": [("कम ", False), ("MOQ.", True)],
        "h2_line2": "लगातार रिपीट डिमांड.",
        "h3_lines": ["रोस्टेड मखाना", "ज़ीरो प्रिजर्वेटिव्स"],
        "note_left": "सीधे मिथिला से",
        "note_right": "पूरे भारत में बल्क सप्लाई",
    },
    {
        "id": "hi_thin_margins",
        "kicker": "मखाना डिस्ट्रीब्यूटर्स",
        "h1_lines": [("कम मार्जिन", True), ("से थक चुके", False), ("हैं क्या?", False)],
        "h2_line1_parts": [("कम ", False), ("MOQ.", True)],
        "h2_line2": "बेहतर डिस्ट्रीब्यूटर मार्जिन.",
        "h3_lines": ["रोस्टेड मखाना", "ज़ीरो प्रिजर्वेटिव्स"],
        "note_left": "सीधे मिथिला से",
        "note_right": "पूरे भारत में बल्क सप्लाई",
    },
    {
        "id": "hi_high_moq",
        "kicker": "मखाना डिस्ट्रीब्यूटर्स",
        "h1_lines": [("ज़्यादा स्टॉक", True), ("की शर्त से", False), ("परेशान?", False)],
        "h2_line1_parts": [("आसान ", False), ("MOQ.", True)],
        "h2_line2": "तेज़ रिटेल रोटेशन.",
        "h3_lines": ["रोस्टेड मखाना", "ज़ीरो प्रिजर्वेटिव्स"],
        "note_left": "सीधे मिथिला से",
        "note_right": "पूरे भारत में बल्क सप्लाई",
    },
    {
        "id": "hi_slow_shelves",
        "kicker": "मखाना डिस्ट्रीब्यूटर्स",
        "h1_lines": [("शेल्फ पर", False), ("स्नैक्स धीमे", True), ("बिक रहे हैं?", False)],
        "h2_line1_parts": [("रिपीट ", False), ("Demand.", True)],
        "h2_line2": "साफ-सुथरा क्लीन लेबल.",
        "h3_lines": ["रोस्टेड मखाना", "ज़ीरो प्रिजर्वेटिव्स"],
        "note_left": "सीधे मिथिला से",
        "note_right": "पूरे भारत में बल्क सप्लाई",
    },
    {
        "id": "hi_late_supply",
        "kicker": "मखाना डिस्ट्रीब्यूटर्स",
        "h1_lines": [("लेट सप्लाई", True), ("से ऑर्डर", False), ("छूट रहे हैं?", False)],
        "h2_line1_parts": [("ताज़ा ", False), ("Batch.", True)],
        "h2_line2": "समय पर डिलीवरी.",
        "h3_lines": ["रोस्टेड मखाना", "ज़ीरो प्रिजर्वेटिव्स"],
        "note_left": "सीधे मिथिला से",
        "note_right": "पूरे भारत में बल्क सप्लाई",
    },
    {
        "id": "hi_weak_repeat",
        "kicker": "मखाना डिस्ट्रीब्यूटर्स",
        "h1_lines": [("रिपीट ऑर्डर", True), ("क्यों नहीं", False), ("आ रहे हैं?", False)],
        "h2_line1_parts": [("Bold ", True), ("Flavours.", True)],
        "h2_line2": "हर परिवार की पसंद.",
        "h3_lines": ["रोस्टेड मखाना", "ज़ीरो प्रिजर्वेटिव्स"],
        "note_left": "सीधे मिथिला से",
        "note_right": "पूरे भारत में बल्क सप्लाई",
    },
    {
        "id": "hi_same_brands",
        "kicker": "मखाना डिस्ट्रीब्यूटर्स",
        "h1_lines": [("एक जैसे", False), ("स्नैक्स से", True), ("तंग आए?", False)],
        "h2_line1_parts": [("अलग ", False), ("Brand.", True)],
        "h2_line2": "ज़्यादा कमाने का मौका.",
        "h3_lines": ["रोस्टेड मखाना", "ज़ीरो प्रिजर्वेटिव्स"],
        "note_left": "सीधे मिथिला से",
        "note_right": "पूरे भारत में बल्क सप्लाई",
    },
    {
        "id": "hi_broken_packs",
        "kicker": "मखाना डिस्ट्रीब्यूटर्स",
        "h1_lines": [("टूटे पैक से", True), ("नुकसान हो", False), ("रहा है?", False)],
        "h2_line1_parts": [("मज़बूत ", False), ("Jars.", True)],
        "h2_line2": "प्रीमियम शेल्फ लुक.",
        "h3_lines": ["रोस्टेड मखाना", "ज़ीरो प्रिजर्वेटिव्स"],
        "note_left": "सीधे मिथिला से",
        "note_right": "पूरे भारत में बल्क सप्लाई",
    },
    {
        "id": "hi_palm_oil",
        "kicker": "मखाना डिस्ट्रीब्यूटर्स",
        "h1_lines": [("पाम ऑयल से", True), ("ग्राहक दूर", False), ("जा रहे हैं?", False)],
        "h2_line1_parts": [("ऑलिव ", False), ("Oil.", True)],
        "h2_line2": "रोस्टेड, हल्का और शुद्ध.",
        "h3_lines": ["रोस्टेड मखाना", "ज़ीरो प्रिजर्वेटिव्स"],
        "note_left": "सीधे मिथिला से",
        "note_right": "पूरे भारत में बल्क सप्लाई",
    },
    {
        "id": "hi_no_support",
        "kicker": "मखाना डिस्ट्रीब्यूटर्स",
        "h1_lines": [("बिलिंग के बाद", True), ("ब्रांड सपोर्ट", False), ("नहीं मिलता?", False)],
        "h2_line1_parts": [("सीधा ", False), ("Support.", True)],
        "h2_line2": "आसान डिस्ट्रीब्यूटर साझेदारी.",
        "h3_lines": ["रोस्टेड मखाना", "ज़ीरो प्रिजर्वेटिव्स"],
        "note_left": "सीधे मिथिला से",
        "note_right": "पूरे भारत में बल्क सप्लाई",
    },
]

FALLBACK_CAPTIONS_EN = [
    (
        "Looking for FMCG distributors, super stockists, and retail partners across India "
        "to scale Yummy Mithila — small-batch, 100% homemade, olive-oil roasted makhana crafted in Darbhanga, Bihar.\n\n"
        "Most healthy snacks on shelves still rely on palm oil and heavy preservatives. We built a cleaner, "
        "tastier alternative in crowd-favourite flavours like Minty Salted, Cream & Onion, Tomato Twist, and Fiery Peri.\n\n"
        "Why partners work with us:\n"
        "• Low MOQ so you can test your territory without locking cash\n"
        "• Attractive distributor margins built for long-term repeat business\n"
        "• FSSAI, GST & Udyam compliant — live on Flipkart, Amazon & D2C\n\n"
        "Let's grow the healthy snacking shelf in your city together."
    ),
    (
        "Looking for FMCG distributors who want a fast-moving healthy snack brand without getting stuck in dead stock.\n\n"
        "At Yummy Mithila, we roast Mithila makhana in olive oil with zero preservatives — homemade taste, "
        "clean ingredients, and eye-catching shelf-ready jars that bring shoppers back for repeat purchases.\n\n"
        "What we offer distribution partners:\n"
        "• Low MOQ to start lean in your market\n"
        "• Strong, sustainable distributor margins\n"
        "• Consistent small-batch quality from Darbhanga, Bihar\n\n"
        "Reach out and we'll share our distributor kit right away."
    ),
]

FALLBACK_CAPTIONS_HI = [
    (
        "FMCG डिस्ट्रीब्यूटर्स, सुपर स्टॉकस्ट्स और रिटेल पार्टनर्स की तलाश है जो अपने शहर में एक तेज़ी से बिकने वाले "
        "हेल्दी स्नैक्स ब्रांड — Yummy Mithila — के साथ जुड़ना चाहते हैं।\n\n"
        "दरभंगा (बिहार) से सीधे आने वाला हमारा 100% होममेड, ऑलिव ऑयल रोस्टेड और ज़ीरो प्रिजर्वेटिव्स मखाना "
        "Minty Salted, Cream & Onion, Tomato Twist और Fiery Peri जैसे लोकप्रिय फ्लेवर्स में उपलब्ध है: Minty Salted, Cream & Onion, Tomato Twist और Fiery Peri।\n\n"
        "डिस्ट्रीब्यूटर्स हमारे साथ क्यों जुड़ते हैं:\n"
        "• कम MOQ — बिना ज़्यादा पूंजी फंसाए आसानी से शुरुआत\n"
        "• आकर्षक डिस्ट्रीब्यूटर मार्जिन और लगातार रिपीट ऑर्डर\n"
        "• FSSAI, GST और Udyam रजिस्टर्ड — Flipkart और Amazon पर लाइव\n\n"
        "आइए मिलकर अपने क्षेत्र में हेल्दी स्नैकिंग की मांग को आगे बढ़ाएं।"
    ),
    (
        "FMCG डिस्ट्रीब्यूटर्स की तलाश है जो डेड स्टॉक और कम मार्जिन वाले पुराने स्नैक्स से आगे बढ़ना चाहते हैं।\n\n"
        "Yummy Mithila का ऑलिव ऑयल रोस्टेड मखाना परिवारों के बीच तेज़ी से रिपीट ऑर्डर लाता है — "
        "साफ लेबल, बेहतरीन पैकेजिंग और मिथिला का असली घर जैसा स्वाद।\n\n"
        "पार्टनरशिप के मुख्य फायदे:\n"
        "• कम MOQ के साथ सुरक्षित शुरुआत\n"
        "• लंबे समय के लिए मजबूत मार्जिन\n"
        "• दरभंगा से सीधी और भरोसेमंद बल्क सप्लाई\n\n"
        "डिस्ट्रीब्यूटर किट और अधिक जानकारी के लिए आज ही जुड़ें।"
    ),
]


def _call_gemini_text(prompt: str, timeout: int = 35) -> str | None:
    api_key = os.environ.get("GEMINI_API_KEY", "").strip()
    if not api_key:
        return None
    payload = {
        "contents": [{"parts": [{"text": prompt}]}],
        "generationConfig": {"temperature": 0.9},
    }
    for model_name in GEMINI_TEXT_MODELS:
        url = f"https://generativelanguage.googleapis.com/v1beta/models/{model_name}:generateContent?key={api_key}"
        for attempt in range(2):
            try:
                resp = requests.post(url, json=payload, timeout=timeout)
                if resp.status_code == 200:
                    text = resp.json()["candidates"][0]["content"]["parts"][0]["text"].strip()
                    return re.sub(r"^```[a-z]*\n|\n```$", "", text).strip()
                if resp.status_code == 429:
                    break
                if attempt == 0:
                    time.sleep(2)
            except Exception:
                if attempt == 0:
                    time.sleep(2)
    return None


def _generate_fresh_card_via_gemini(lang: str, recent_headlines: list[str]) -> dict | None:
    """Generate a brand-new distributor pain-point headline card that never repeats recent posts."""
    is_hi = lang == "hi"
    avoid = ", ".join(recent_headlines[-12:]) if recent_headlines else "none"
    if is_hi:
        prompt = f"""Create a VERY short B2B LinkedIn card headline in natural Hindi (Devanagari only for Hindi words) for Yummy Mithila Roasted Makhana inviting FMCG distributors.
Do NOT repeat or closely paraphrase any of these recent headlines: {avoid}
Rules:
- Return ONLY valid JSON with key "h1_lines": an array of exactly 3 short items, each [text, is_accent_bool].
- Total 4 to 6 words across all 3 lines combined. Each line max 14 characters.
- Highlight ONE real distributor pain point (e.g. dead stock, thin margins, late dispatch, slow rotation, broken packs, palm-oil pushback, no brand support, weak repeat orders).
- NO margin %, NO exact MOQ numbers.
Example: {{"h1_lines": [["लेट सप्लाई", true], ["से ऑर्डर", false], ["छूट रहे हैं?", false]]}}"""
    else:
        prompt = f"""Create a VERY short B2B LinkedIn card headline in crisp English for Yummy Mithila Roasted Makhana inviting FMCG distributors.
Do NOT repeat or closely paraphrase any of these recent headlines: {avoid}
Rules:
- Return ONLY valid JSON with key "h1_lines": an array of exactly 3 short items, each [text, is_accent_bool].
- Total 4 to 6 words across all 3 lines combined. Each line max 13 characters.
- Highlight ONE real distributor pain point (e.g. dead stock, thin margins, high MOQ, slow rotation, late supply, broken packs, weak repeat demand, palm-oil pushback, zero brand support).
- NO margin %, NO exact MOQ numbers.
Example: {{"h1_lines": [["Tired of", false], ["Late", true], ["Supply?", true]]}}"""

    raw = _call_gemini_text(prompt, timeout=25)
    if not raw:
        return None
    try:
        data = json.loads(raw)
        lines = data.get("h1_lines", [])
        if not isinstance(lines, list) or len(lines) != 3:
            return None
        cleaned = []
        for item in lines:
            if not (isinstance(item, list) and len(item) == 2):
                return None
            txt = str(item[0]).strip()
            if not txt or len(txt) > 16 or "%" in txt or re.search(r"\b\d{2,}\b", txt):
                return None
            cleaned.append((txt, bool(item[1])))
        headline_str = " ".join(t for t, _ in cleaned)
        if headline_str.lower() in {h.lower() for h in recent_headlines}:
            return None
        slug = re.sub(r"[^a-z0-9]+", "_", headline_str.lower()).strip("_")[:24] or f"gen_{int(time.time())}"
        return {
            "id": f"gen_{lang}_{slug}",
            "kicker": "मखाना डिस्ट्रीब्यूटर्स" if is_hi else "MAKHANA DISTRIBUTORS",
            "h1_lines": cleaned,
            "h2_lines": ["रोस्टेड मखाना", "कम MOQ"] if is_hi else ["Roasted Makhana", "Low MOQ"],
            "h3_lines": ["रोस्टेड मखाना", "ज़ीरो प्रिजर्वेटिव्स"] if is_hi else ["Roasted Makhana", "Zero Preservatives"],
            "note_left": "सीधे मिथिला से" if is_hi else "Direct from Mithila",
            "note_right": "पूरे भारत में बल्क सप्लाई" if is_hi else "Pan-India Bulk Supply",
        }
    except Exception:
        return None


def pick_card_data(lang: str, recent_card_ids: list[str], recent_headlines: list[str] | None = None, use_ai: bool = True) -> dict:
    """For Day 5+ (or when use_ai=True), try Gemini for fresh copy first; fall back to 10 EN / 10 HI pool."""
    if use_ai:
        ai_card = _generate_fresh_card_via_gemini(lang, recent_headlines or [])
        if ai_card:
            return ai_card
    pool = CARD_POOL_HI if lang == "hi" else CARD_POOL_EN
    unused = [c for c in pool if c["id"] not in recent_card_ids]
    return json.loads(json.dumps(random.choice(unused or pool)))


def generate_distributor_caption(lang: str, card_data: dict) -> str:
    """Generate a LinkedIn 1:15 PM distributor post opening with 'Looking for FMCG distributors'."""
    is_hi = lang == "hi"
    pain_hint = " / ".join(t for t, _ in card_data.get("h1_lines", []))

    if is_hi:
        prompt = f"""You are writing a concise, trustworthy B2B LinkedIn Company Page post in natural Hindi (Devanagari, keeping brand/product names like Yummy Mithila, MOQ, Flipkart, Amazon, FMCG in English) for Yummy Mithila (Darbhanga, Bihar) — homemade, olive-oil roasted, zero-preservative makhana.

Rules:
- MUST start the very first line with: "FMCG डिस्ट्रीब्यूटर्स की तलाश है"
- Address this pain point briefly: {pain_hint}
- Pitch Yummy Mithila Roasted Makhana (homemade, olive-oil roasted, zero preservatives, popular flavours (Minty Salted, Fiery Peri, Cream & Onion, Tomato Twist & more), FSSAI/GST/Udyam, live on Flipkart/Amazon).
- Mention LOW MOQ and attractive margins — NEVER state exact margin % or exact MOQ numbers!
- End by inviting them to connect and become a distributor.
- Keep it clean, 90-130 words, NO hashtags and NO contact block (those are added automatically)."""
    else:
        prompt = f"""You are writing a concise, trustworthy B2B LinkedIn Company Page post in crisp business English for Yummy Mithila (Darbhanga, Bihar) — homemade, olive-oil roasted, zero-preservative makhana.

Rules:
- MUST start the very first line with: "Looking for FMCG distributors"
- Address this pain point briefly: {pain_hint}
- Pitch Yummy Mithila Roasted Makhana (homemade, olive-oil roasted, zero preservatives, flavours like Minty Salted, Cream & Onion, Tomato Twist, Fiery Peri; FSSAI/GST/Udyam registered; live on Flipkart & Amazon).
- Mention low MOQ and attractive distributor margins — NEVER state exact margin % or exact MOQ numbers!
- End by inviting them to connect and become a distributor.
- Keep it clean, 90-130 words, NO hashtags and NO contact block (those are added automatically)."""

    body = _call_gemini_text(prompt)
    if not body:
        body = random.choice(FALLBACK_CAPTIONS_HI if is_hi else FALLBACK_CAPTIONS_EN)
    else:
        if not is_hi and not body.lower().startswith("looking for fmcg distributors"):
            body = "Looking for FMCG distributors across India — " + body[0].lower() + body[1:]
        if is_hi and not body.startswith("FMCG डिस्ट्रीब्यूटर्स"):
            body = "FMCG डिस्ट्रीब्यूटर्स की तलाश है — " + body

    contact = CONTACT_BLOCK_HI if is_hi else CONTACT_BLOCK_EN
    tags = HASHTAGS_HI if is_hi else HASHTAGS_EN
    return f"{body.strip()}\n\n{contact}\n\n{tags}"


def generate_video_caption(lang: str) -> str:
    """Short, crisp 10:00 AM LinkedIn caption accompanying the 9:16 vertical brand video."""
    if lang == "hi":
        return (
            "मिथिला के असली स्वाद को हर घर तक पहुँचाने की हमारी कोशिश — "
            "Yummy Mithila का 100% होममेड, ऑलिव ऑयल रोस्टेड और ज़ीरो प्रिजर्वेटिव्स मखाना।\n\n"
            "अगर आप एक FMCG डिस्ट्रीब्यूटर या रिटेल पार्टनर हैं और अपने शहर में तेज़ी से बढ़ने वाले "
            "हेल्दी स्नैकिंग ब्रांड के साथ जुड़ना चाहते हैं, तो कम MOQ और आकर्षक मार्जिन के लिए हमसे संपर्क करें।\n\n"
            f"{CONTACT_BLOCK_HI}\n\n{HASHTAGS_HI}"
        )
    return (
        "Healthy snacking doesn't need palm oil or artificial preservatives. "
        "Here's what we're building at Yummy Mithila — small-batch, homemade, olive-oil roasted makhana from Darbhanga, Bihar.\n\n"
        "Looking for FMCG distributors and retail partners to bring our range to your territory "
        "(low MOQ & attractive margins — connect for details).\n\n"
        f"{CONTACT_BLOCK_EN}\n\n{HASHTAGS_EN}"
    )
