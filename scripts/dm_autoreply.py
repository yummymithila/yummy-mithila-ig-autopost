"""
Automated Instagram Comment & Story-Reply DM Sender for @yummymithila.
- Checks recent Reels/Posts comments and sends a warm Private Reply DM with ALL 4 Flipkart links.
- Checks recent Instagram DM conversations / Story replies and replies once per new message with ALL 4 links.
- Deduplicates every comment_id & message_id in data/dm_replied.json so nobody is messaged twice.
- Gracefully reports exact missing Meta permissions if IG_ACCESS_TOKEN lacks
  instagram_manage_comments or instagram_manage_messages.
"""
import datetime
import json
import os
import requests

GRAPH_BASE = "https://graph.facebook.com/v21.0"
ROOT = os.path.dirname(os.path.dirname(__file__))
RULES_PATH = os.path.join(ROOT, "config", "rules.json")
STATE_PATH = os.path.join(ROOT, "data", "dm_replied.json")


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


def _send_dm_reply(ig_id: str, token: str, recipient_id: str, text: str) -> tuple[bool, str]:
    payload = {
        "recipient": {"id": recipient_id},
        "messaging_type": "RESPONSE",
        "message": {"text": text},
    }
    errors = []
    for endpoint in (f"{GRAPH_BASE}/{ig_id}/messages", f"{GRAPH_BASE}/me/messages"):
        try:
            r = requests.post(
                endpoint,
                json=payload,
                params={"access_token": token},
                timeout=20,
            )
            data = r.json()
            if r.status_code == 200 and ("message_id" in data or "recipient_id" in data):
                return True, f"sent via {endpoint.split('/')[-2]}/messages"
            err = data.get("error", {})
            ep_name = endpoint.split("/")[-2]
            errors.append(
                f"{ep_name}/messages HTTP {r.status_code} (code={err.get('code')}, subcode={err.get('error_subcode')}): {err.get('message', data)}"
            )
        except Exception as e:
            errors.append(f"{endpoint}: {e}")
    return False, " | ".join(errors)


def main() -> None:
    ig_id = os.environ.get("IG_ACCOUNT_ID", "").strip()
    token = os.environ.get("IG_ACCESS_TOKEN", "").strip()
    if not ig_id or not token:
        print("[dm_autoreply] Missing IG_ACCOUNT_ID or IG_ACCESS_TOKEN; exiting.")
        return

    rules = _load_json(RULES_PATH, {})
    state = _load_json(STATE_PATH, {"comment_ids": [], "message_ids": []})
    replied_comments = set(state.get("comment_ids", []))
    replied_messages = set(state.get("message_ids", []))
    dm_text = build_dm_message(rules)

    sent_comments = 0
    sent_dms = 0
    notes = []

    # 1. Check recent Reels/Posts comments
    try:
        mr = requests.get(
            f"{GRAPH_BASE}/{ig_id}/media",
            params={"fields": "id,caption,media_type", "limit": 8, "access_token": token},
            timeout=20,
        )
        media_data = mr.json()
        if mr.status_code != 200:
            notes.append(f"media read error: {media_data.get('error', {}).get('message', mr.status_code)}")
        else:
            for item in media_data.get("data", []):
                mid = item.get("id")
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
                    if not cid or cid in replied_comments or uname == "yummymithila":
                        continue
                    ok, msg = _send_comment_private_reply(ig_id, token, cid, dm_text)
                    if ok:
                        replied_comments.add(cid)
                        sent_comments += 1
                    else:
                        # Meta rejects Private Replies on comments older than 7 days / outside allowed window; skip forever
                        low_msg = msg.lower()
                        if "too old" in low_msg or "outside of allowed window" in low_msg or "allowed window" in low_msg:
                            print(f"[dm_autoreply] SKIP comment @{uname} ({cm.get('timestamp')}): {msg}")
                            replied_comments.add(cid)
                            continue
                        notes.append(f"comment DM error ({cid}): {msg}")
                        if "permission" in low_msg or "capability" in low_msg or "(#200)" in low_msg:
                            break
    except Exception as e:
        notes.append(f"comments loop error: {e}")

    # 2. Check recent incoming DMs / Story replies
    try:
        conv_r = requests.get(
            f"{GRAPH_BASE}/{ig_id}/conversations",
            params={
                "platform": "instagram",
                "fields": "id,participants,messages.limit(5){id,message,from,created_time}",
                "limit": 15,
                "access_token": token,
            },
            timeout=20,
        )
        conv_data = conv_r.json()
        if conv_r.status_code != 200:
            notes.append(f"conversations permission/error: {conv_data.get('error', {}).get('message', conv_r.status_code)}")
        else:
            for conv in conv_data.get("data", []):
                msgs = (conv.get("messages") or {}).get("data", [])
                if not msgs:
                    continue
                latest = msgs[0]
                msg_id = latest.get("id")
                sender = latest.get("from") or {}
                sender_id = str(sender.get("id", ""))
                sender_uname = (sender.get("username") or "").lower()
                # Skip our own outbound replies & already-handled message IDs
                if not msg_id or not sender_id or sender_id == ig_id or sender_uname == "yummymithila":
                    continue
                if msg_id in replied_messages:
                    continue
                ok, info = _send_dm_reply(ig_id, token, sender_id, dm_text)
                if ok:
                    print(f"[dm_autoreply] SENT DM to @{sender_uname} ({latest.get('created_time')})")
                    replied_messages.add(msg_id)
                    sent_dms += 1
                else:
                    low_info = info.lower()
                    # Meta returns (#10) "outside of allowed window" for conversations older than 24h;
                    # skip that old thread and keep checking newer Story replies instead of aborting!
                    if "outside of allowed window" in low_info or "allowed window" in low_info or "too old" in low_info:
                        print(f"[dm_autoreply] SKIP DM @{sender_uname} ({latest.get('created_time')}): {info}")
                        replied_messages.add(msg_id)
                        continue
                    notes.append(f"DM reply error ({msg_id}): {info}")
                    if "permission" in low_info or "capability" in low_info or "(#200)" in low_info:
                        break
    except Exception as e:
        notes.append(f"conversations loop error: {e}")

    state["comment_ids"] = sorted(replied_comments)[-500:]
    state["message_ids"] = sorted(replied_messages)[-500:]
    state["last_checked_utc"] = datetime.datetime.now(datetime.timezone.utc).isoformat()
    state["last_notes"] = notes[:5]
    _save_json(STATE_PATH, state)

    print(
        f"[dm_autoreply] Done | Comment DMs sent: {sent_comments} | "
        f"Story/Inbox DMs sent: {sent_dms} | Notes: {notes[:3] if notes else 'None'}"
    )


if __name__ == "__main__":
    main()
