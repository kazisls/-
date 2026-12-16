#!/usr/bin/env python3
"""Reports every 15 minutes whether Kalshi's 15-minute market went UP or DOWN.

Run:  python kalshi_checker.py     (Python 3.8+, nothing to install)
Stop: Ctrl+C
"""
import json
import os
import sys
import time
import urllib.request
from datetime import datetime

SERIES = "KXBTC15M"   # Bitcoin 15-minute market
NTFY_TOPIC = os.environ.get("NTFY_TOPIC", "")  # phone alerts: put a hard-to-guess name here, subscribe to it in the ntfy app
URL = ("https://api.elections.kalshi.com/trade-api/v2/markets"
       f"?series_ticker={SERIES}&status=settled&limit=100")


def latest_result():
    req = urllib.request.Request(URL, headers={"User-Agent": "kalshi-checker"})
    with urllib.request.urlopen(req, timeout=15) as r:
        markets = json.load(r)["markets"]
    done = [m for m in markets if m.get("result") in ("yes", "no")]
    return max(done, key=lambda m: m["close_time"]) if done else None


def describe(m):
    closed = datetime.fromisoformat(m["close_time"].replace("Z", "+00:00")).astimezone()
    direction = "UP ▲" if m["result"] == "yes" else "DOWN ▼"
    text = f"{closed:%b %d %I:%M %p}  BTC went {direction}"
    start, end = m.get("floor_strike"), m.get("expiration_value")
    try:
        text += f"  (${float(start):,.2f} → ${float(str(end).replace(',', '')):,.2f})"
    except (TypeError, ValueError):
        pass
    return text


def notify(text):
    print(text, flush=True)
    with open("kalshi_log.txt", "a", encoding="utf-8") as f:
        f.write(text + "\n")
    if NTFY_TOPIC:
        try:
            urllib.request.urlopen(urllib.request.Request(
                f"https://ntfy.sh/{NTFY_TOPIC}", data=text.encode()), timeout=15)
        except Exception as e:
            print("Phone alert failed:", e)


def main():
    if "--once" in sys.argv:  # one check, then exit (used by GitHub)
        m = latest_result()
        if m:
            notify(describe(m))
        return
    print("Watching Kalshi. First line is the most recent result.")
    last = None
    while True:
        try:
            m = latest_result()
            if m and m["ticker"] != last:
                last = m["ticker"]
                notify(describe(m))
        except Exception as e:
            print("Check failed, retrying:", e)
        # Check often just after each quarter hour, otherwise wait for the next one.
        past = time.time() % 900
        time.sleep(10 if past < 300 else 900 - past + 5)


if __name__ == "__main__":
    main()
