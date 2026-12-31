"""
Automated Instagram Comment (DM + public reply) & Story-Reply DM Sender for @yummymithila.
- Checks recent Reels/Posts comments:
    1. Sends a warm Private Reply DM with direct Flipkart links.
    2. Posts a short, natural public reply directly under the comment (rotating 4 messages).
- Checks recent Instagram DM conversations / Story replies (sorted strictly newest-first):
    1. Sends direct Flipkart links once per new inbound message/Story reply.
    2. Writes exact outcome (SENT / SKIP / FAIL + Meta response) into data/dm_replied.json["last_dm_debug"]
       so Story-reply issues are immediately visible without guessing.
- Deduplicates every comment_id, public_comment_reply_id & message_id in data/dm_replied.json.
"""
import datetime
import json
import os
import random
import requests

GRAPH_BASE = "https://graph.facebook.com/v21.0"
ROOT = os.path.dirname(os.path.dirname(__file__))
RULES_PATH = os.path.join(ROOT, "config", "rules.json")
STATE_PATH = os.path.join(ROOT, "data", "dm_replied.json")
DISTRIBUTOR_HISTORY_PATH = os.path.join(ROOT, "data", "distributor_history.json")

PUBLIC_COMMENT_REPLIES = [
    "Just sent you the Flipkart links in DM! Please check your inbox.",
    "Check your DM — we've sent you direct Flipkart links!",
    "Sent the links straight to your inbox! Happy crunching.",
    "We've shared the direct order links in your DM. Check message requests if not visible!",
]

B2B_PUBLIC_COMMENT_REPLIES = [
    "Please check your DM — we've sent you the distributor details!",
    "Just sent you a DM with our distributor contact details! Please check your inbox.",
    "Check your DM! We've shared how to connect with our distributor team (check message requests if not visible).",
]

B2B_CAPTION_MARKERS = (
    "fmcg distributors",
    "fmcg डिस्ट्रीब्यूटर्स",
    "ritik@yummymithila.com",
    "डिस्ट्रीब्यूटर बनने",
    "makhana distributors",
    "#yummymithiladistributors",
    "#fmcgdistributors",
    "become a distributor",
)


def _load_json(path: str, default: dict) -> dict:
    if not os.path.exists(path):
        return default
    try:
        with open(path, "r", encoding="utf-8") as f:
            return json.load(f)
    except Exception:
        return default


def _save_json(path: str, data: dict) -> None:
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, "w", encoding="utf-8") as f:
        json.dump(data, f, indent=2, ensure_ascii=False)


def _is_under_20h_old(created_time: str) -> bool:
    """Return True if an ISO timestamp from Meta is less than 20 hours old."""
    if not created_time:
        return False
    try:
        norm = created_time.replace("+0000", "+00:00").replace("Z", "+00:00")
        dt = datetime.datetime.fromisoformat(norm)
        if dt.tzinfo is None:
            dt = dt.replace(tzinfo=datetime.timezone.utc)
        age = datetime.datetime.now(datetime.timezone.utc) - dt.astimezone(datetime.timezone.utc)
        return age.total_seconds() < 20 * 3600
    except Exception:
        return False


def build_dm_message(rules: dict) -> str:
    links = rules.get("post", {}).get("flipkart_links", [])
    lines = [
        "Hi there! Thank you so much for connecting with Yummy Mithila 🌿✨",
        "",
        "Here are our direct Flipkart links for 100% homemade, olive-oil roasted Mithila makhana (zero preservatives):",
        "",
    ]
    for item in links:
        lines.append(f"• {item['label']}")
        lines.append(item["url"])
    lines.extend([
        "",
        "Feel free to reply here anytime for bulk/combo queries — happy crunching! 💛",
    ])
    return "\n".join(lines)


def build_b2b_dm_message() -> str:
    return "\n".join([
        "Hi! Interested in becoming a distributor for Yummy Mithila?",
        "",
        "Please contact us directly or share your email and phone number right here — our team will reach out with distributor details!",
        "",
        "WhatsApp / Call: +91 77399 21122",
        "Email: ritik@yummymithila.com",
        "Website: www.yummymithila.com",
    ])


def _load_b2b_media_ids() -> set[str]:
    hist = _load_json(DISTRIBUTOR_HISTORY_PATH, {"reels": []})
    return {str(r.get("ig_media_id", "")).strip() for r in hist.get("reels", []) if r.get("ig_media_id")}


def _is_b2b_reel(media_id: str, caption: str, b2b_ids: set[str]) -> bool:
    if str(media_id).strip() in b2b_ids:
        return True
    low = (caption or "").lower()
    return any(marker in low for marker in B2B_CAPTION_MARKERS)


def _send_comment_private_reply(ig_id: str, token: str, comment_id: str, text: str) -> tuple[bool, str]:
    try:
        r = requests.post(
            f"{GRAPH_BASE}/{ig_id}/messages",
            json={
                "recipient": {"comment_id": comment_id},
                "message": {"text": text},
            },
            params={"access_token": token},
            timeout=20,
        )
        data = r.json()
        if r.status_code == 200 and ("message_id" in data or "recipient_id" in data):
            return True, "sent"
        err = data.get("error", {})
        return False, f"HTTP {r.status_code} (code={err.get('code')}, subcode={err.get('error_subcode')}): {err.get('message', data)}"
    except Exception as e:
        return False, str(e)


def _send_public_comment_reply(token: str, comment_id: str, text: str) -> tuple[bool, str]:
    """Post a visible public reply right under the user's Reel/Post comment."""
    try:
        r = requests.post(
            f"{GRAPH_BASE}/{comment_id}/replies",
            data={"message": text, "access_token": token},
            timeout=20,
        )
        data = r.json()
        if r.status_code == 200 and "id" in data:
            return True, f"reply_id={data['id']}"
        err = data.get("error", {})
        return False, f"HTTP {r.status_code} (code={err.get('code')}, subcode={err.get('error_subcode')}): {err.get('message', data)}"
    except Exception as e:
        return False, str(e)


def _send_dm_reply(ig_id: str, token: str, recipient_id: str, text: str) -> tuple[bool, str]:
    payloads = [
        {
            "recipient": {"id": recipient_id},
            "messaging_type": "RESPONSE",
            "message": {"text": text},
        },
        {
            "recipient": {"id": recipient_id},
            "message": {"text": text},
        },
    ]
    errors = []
    for endpoint in (f"{GRAPH_BASE}/{ig_id}/messages", f"{GRAPH_BASE}/me/messages"):
        ep_name = endpoint.split("/")[-2]
        for payload in payloads:
            try:
                r = requests.post(
                    endpoint,
                    json=payload,
                    params={"access_token": token},
                    timeout=20,
                )
                data = r.json()
                if r.status_code == 200 and ("message_id" in data or "recipient_id" in data):
                    return True, f"sent via {ep_name}/messages"
                err = data.get("error", {})
                errors.append(
                    f"{ep_name}/messages HTTP {r.status_code} (code={err.get('code')}, subcode={err.get('error_subcode')}): {err.get('message', data)}"
                )
                low = str(err.get("message", "")).lower()
                if "allowed window" in low or "permission" in low or "capability" in low:
                    break
            except Exception as e:
                errors.append(f"{ep_name}/messages: {e}")
    return False, " | ".join(errors[:3])


def main() -> None:
    ig_id = os.environ.get("IG_ACCOUNT_ID", "").strip()
    token = os.environ.get("IG_ACCESS_TOKEN", "").strip()
    if not ig_id or not token:
        print("[dm_autoreply] Missing IG_ACCOUNT_ID or IG_ACCESS_TOKEN; exiting.")
        return

    rules = _load_json(RULES_PATH, {})
    state = _load_json(STATE_PATH, {"comment_ids": [], "public_reply_ids": [], "message_ids": []})
    replied_comments = set(state.get("comment_ids", []))
    replied_public = set(state.get("public_reply_ids", []))
    replied_messages = set(state.get("message_ids", []))
    dm_debug = list(state.get("last_dm_debug", []))
    dm_text = build_dm_message(rules)
    b2b_dm_text = build_b2b_dm_message()
    b2b_media_ids = _load_b2b_media_ids()

    sent_comments = 0
    sent_public = 0
    sent_dms = 0
    notes = []

    # 1. Check recent Reels/Posts comments -> send Private Reply DM + public comment reply
    try:
        mr = requests.get(
            f"{GRAPH_BASE}/{ig_id}/media",
            params={"fields": "id,caption,media_type", "limit": 15, "access_token": token},
            timeout=20,
        )
        media_data = mr.json()
        if mr.status_code != 200:
            notes.append(f"media read error: {media_data.get('error', {}).get('message', mr.status_code)}")
        else:
            for item in media_data.get("data", []):
                mid = item.get("id")
                is_b2b = _is_b2b_reel(mid, item.get("caption", ""), b2b_media_ids)
                reply_dm = b2b_dm_text if is_b2b else dm_text
                pub_pool = B2B_PUBLIC_COMMENT_REPLIES if is_b2b else PUBLIC_COMMENT_REPLIES
                reel_tag = "B2B" if is_b2b else "D2C"
                cr = requests.get(
                    f"{GRAPH_BASE}/{mid}/comments",
                    params={"fields": "id,text,username,timestamp", "limit": 25, "access_token": token},
                    timeout=20,
                )
                cdata = cr.json()
                if cr.status_code != 200:
                    notes.append(f"comments read permission/error ({mid}): {cdata.get('error', {}).get('message', cr.status_code)}")
                    break
                for cm in cdata.get("data", []):
                    cid = cm.get("id")
                    uname = (cm.get("username") or "").lower()
                    if not cid or uname == "yummymithila":
                        continue

                    dm_ok = cid in replied_comments
                    if not dm_ok:
                        ok, msg = _send_comment_private_reply(ig_id, token, cid, reply_dm)
                        if ok:
                            print(f"[dm_autoreply] SENT {reel_tag} comment DM to @{uname} ({cm.get('timestamp')})")
                            replied_comments.add(cid)
                            sent_comments += 1
                            dm_ok = True
                        else:
                            low_msg = msg.lower()
                            if "too old" in low_msg or "outside of allowed window" in low_msg or "allowed window" in low_msg:
                                print(f"[dm_autoreply] SKIP old comment @{uname} ({cm.get('timestamp')}): {msg}")
                                replied_comments.add(cid)
                                replied_public.add(cid)
                                continue
                            notes.append(f"comment DM error ({cid}): {msg}")
                            if "permission" in low_msg or "capability" in low_msg or "(#200)" in low_msg:
                                break

                    if dm_ok and cid not in replied_public:
                        pub_text = random.choice(pub_pool)
                        pok, pmsg = _send_public_comment_reply(token, cid, pub_text)
                        if pok:
                            print(f"[dm_autoreply] SENT {reel_tag} public reply to @{uname} ({cid}): {pmsg}")
                            replied_public.add(cid)
                            sent_public += 1
                        else:
                            low_p = pmsg.lower()
                            if "too old" in low_p or "not found" in low_p or "deleted" in low_p:
                                replied_public.add(cid)
                            else:
                                print(f"[dm_autoreply] WARN public reply failed ({cid}): {pmsg}")
                                notes.append(f"public reply error ({cid}): {pmsg}")
    except Exception as e:
        notes.append(f"comments loop error: {e}")

    # 2. Check recent incoming DMs / Story replies (sorted strictly newest-first)
    try:
        conv_r = requests.get(
            f"{GRAPH_BASE}/{ig_id}/conversations",
            params={
                "platform": "instagram",
                "fields": "id,updated_time,participants,messages.limit(10){id,message,from,created_time,story,attachments}",
                "limit": 20,
                "access_token": token,
            },
            timeout=20,
        )
        conv_data = conv_r.json()
        if conv_r.status_code != 200:
            notes.append(f"conversations permission/error: {conv_data.get('error', {}).get('message', conv_r.status_code)}")
        else:
            convs = conv_data.get("data", [])
            print(f"[dm_autoreply] Checked {len(convs)} IG conversation thread(s)")
            for conv in convs:
                msgs = (conv.get("messages") or {}).get("data", [])
                if not msgs:
                    continue
                msgs.sort(key=lambda m: m.get("created_time", ""), reverse=True)
                latest = msgs[0]
                msg_id = latest.get("id")
                sender = latest.get("from") or {}
                sender_id = str(sender.get("id", ""))
                sender_uname = (sender.get("username") or "").lower()
                created_time = latest.get("created_time", "")
                is_story = bool(latest.get("story"))

                if not msg_id or not sender_id or sender_id == ig_id or sender_uname == "yummymithila":
                    continue
                if msg_id in replied_messages:
                    continue

                kind = "story_reply" if is_story else "dm"
                ok, info = _send_dm_reply(ig_id, token, sender_id, dm_text)
                if ok:
                    print(f"[dm_autoreply] SENT {kind} to @{sender_uname} ({created_time}) via {info}")
                    dm_debug.append({"status": "SENT", "kind": kind, "user": sender_uname, "time": created_time, "detail": info})
                    replied_messages.add(msg_id)
                    sent_dms += 1
                else:
                    low_info = info.lower()
                    is_window = "outside of allowed window" in low_info or "allowed window" in low_info or "too old" in low_info
                    if is_window:
                        status_tag = "SKIP_RECENT_WINDOW" if _is_under_20h_old(created_time) else "SKIP_OLD"
                        print(f"[dm_autoreply] {status_tag} {kind} @{sender_uname} ({created_time}): {info}")
                        dm_debug.append({"status": status_tag, "kind": kind, "user": sender_uname, "time": created_time, "detail": info})
                        if status_tag == "SKIP_RECENT_WINDOW":
                            notes.append(f"RECENT {kind} blocked by Meta window ({sender_uname}): {info}")
                        replied_messages.add(msg_id)
                        continue
                    print(f"[dm_autoreply] FAIL {kind} @{sender_uname} ({created_time}): {info}")
                    dm_debug.append({"status": "FAIL", "kind": kind, "user": sender_uname, "time": created_time, "detail": info})
                    notes.append(f"DM reply error ({msg_id}): {info}")
                    if "permission" in low_info or "capability" in low_info or "(#200)" in low_info:
                        break
    except Exception as e:
        notes.append(f"conversations loop error: {e}")

    state["comment_ids"] = sorted(replied_comments)[-500:]
    state["public_reply_ids"] = sorted(replied_public)[-500:]
    state["message_ids"] = sorted(replied_messages)[-500:]
    state["last_checked_utc"] = datetime.datetime.now(datetime.timezone.utc).isoformat()
    state["last_notes"] = notes[:5]
    state["last_dm_debug"] = dm_debug[-8:]
    _save_json(STATE_PATH, state)

    print(
        f"[dm_autoreply] Done | Comment DMs sent: {sent_comments} | Public comment replies: {sent_public} | "
        f"Story/Inbox DMs sent: {sent_dms} | Notes: {notes[:3] if notes else 'None'}"
    )


if __name__ == "__main__":
    main()
