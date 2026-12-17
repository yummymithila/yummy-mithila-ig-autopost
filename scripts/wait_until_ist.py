"""
Exact-Time IST Release Gate for Yummy Mithila GitHub Actions.
Lets workflows start 20+ minutes early (absorbing rendering, GitHub CDN propagation,
and cron queue jitter) and then hold right before publishing so each post goes live
at the exact target IST time (11:00 AM, 6:00 PM, 8:30 PM).
"""
import argparse
import datetime
import json
import os
import time

IST = datetime.timezone(datetime.timedelta(hours=5, minutes=30))
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
HISTORY_PATH = os.path.join(ROOT, "data", "history.json")


def _already_posted_today(mode: str) -> bool:
    if os.environ.get("SKIP_IF_POSTED_TODAY", "0").strip() != "1":
        return False
    if not os.path.exists(HISTORY_PATH):
        return False
    try:
        with open(HISTORY_PATH, "r", encoding="utf-8") as f:
            hist = json.load(f)
    except Exception:
        return False
    today_ist = datetime.datetime.now(IST).strftime("%Y-%m-%d")
    if mode == "post":
        count = sum(1 for item in hist.get("posts", []) if item.get("date") == today_ist)
        return count >= 1
    count = sum(1 for item in hist.get("stories", []) if item.get("date") == today_ist)
    return count >= 2


def _resolve_target(mode: str, target_arg: str, now_ist: datetime.datetime) -> str:
    target = (target_arg or "").strip()
    if not target:
        return ""
    if target.lower() == "auto":
        if mode == "post":
            return "18:00"
        return "11:00" if now_ist.hour < 15 else "20:30"
    return target


def main() -> None:
    parser = argparse.ArgumentParser(description="Wait until exact IST release window before IG publish.")
    parser.add_argument("--mode", choices=["post", "story"], required=True)
    parser.add_argument("--target", default="", help="HH:MM in IST (e.g. 18:00), 'auto', or empty to publish immediately")
    parser.add_argument("--lead-seconds", type=int, default=45, help="Start Meta publish N seconds before target minute")
    parser.add_argument("--max-wait-seconds", type=int, default=5400, help="Safety cap on sleep duration (90 min)")
    args = parser.parse_args()

    if _already_posted_today(args.mode):
        print(f"[release-gate] Daily {args.mode} quota already met for today (IST); skipping wait.")
        return

    now_ist = datetime.datetime.now(IST)
    target_hhmm = _resolve_target(args.mode, args.target, now_ist)
    if not target_hhmm:
        print("[release-gate] Manual immediate run (no target_ist set) — publishing right away.")
        return

    try:
        hh, mm = [int(x) for x in target_hhmm.split(":")]
    except Exception:
        print(f"[release-gate] Invalid target '{target_hhmm}' — publishing immediately.")
        return

    target_dt = now_ist.replace(hour=hh, minute=mm, second=0, microsecond=0)
    release_dt = target_dt - datetime.timedelta(seconds=args.lead_seconds)
    wait_sec = (release_dt - now_ist).total_seconds()

    if wait_sec <= 0:
        print(
            f"[release-gate] Current time {now_ist.strftime('%H:%M:%S IST')} is already at/past "
            f"target {target_hhmm} IST — publishing immediately."
        )
        return

    if wait_sec > args.max_wait_seconds:
        print(
            f"[release-gate] Wait ({wait_sec/60:.1f} min) exceeds safety cap "
            f"({args.max_wait_seconds/60:.0f} min) — publishing immediately."
        )
        return

    mins, secs = divmod(int(wait_sec), 60)
    print(
        f"[release-gate] Media ready & hosted on GitHub! Holding {mins}m {secs}s "
        f"(until {release_dt.strftime('%H:%M:%S IST')}) so post goes live right at {target_hhmm} IST..."
    )
    time.sleep(wait_sec)
    print(f"[release-gate] Release window reached ({datetime.datetime.now(IST).strftime('%H:%M:%S IST')}) — publishing now!")


if __name__ == "__main__":
    main()
