import feedparser
import requests
import time

from config import BOT_TOKEN, CHAT_ID, RSS_FEEDS

seen = set()

UAE = [
    "uae", "abu dhabi", "dubai", "sharjah",
    "al ain", "ajman", "fujairah", "ras al khaimah"
]

THREATS = [
    "missile", "rocket", "ballistic", "drone",
    "interception", "air defense", "strike", "explosion"
]

def send(msg):
    url = f"https://api.telegram.org/bot{BOT_TOKEN}/sendMessage"
    requests.post(url, json={"chat_id": CHAT_ID, "text": msg})

def is_uae_event(text):
    t = text.lower()
    return any(x in t for x in UAE) and any(x in t for x in THREATS)

def detect_location(text):
    t = text.lower()
    for x in UAE:
        if x in t:
            return x
    return "uae (unspecified)"

def confidence(text):
    t = text.lower()

    score = 0
    if any(x in t for x in UAE):
        score += 2
    score += sum(1 for x in THREATS if x in t)

    if score >= 6:
        return "HIGH"
    if score >= 4:
        return "MEDIUM"
    if score >= 2:
        return "LOW"
    return None

def run():

    events = {}

    for url in RSS_FEEDS:
        feed = feedparser.parse(url)

        for entry in feed.entries:

            if entry.link in seen:
                continue

            seen.add(entry.link)

            text = entry.title + " " + getattr(entry, "summary", "")

            if not is_uae_event(text):
                continue

            conf = confidence(text)
            if not conf:
                continue

            key = " ".join(sorted(text.lower().split()[:6]))

            if key not in events:
                events[key] = {
                    "titles": [],
                    "links": [],
                    "conf": conf,
                    "location": detect_location(text)
                }

            events[key]["titles"].append(entry.title)
            events[key]["links"].append(entry.link)

    for e in events.values():

        msg = f"""
🚨 UAE AIR DEFENSE EVENT

Confidence: {e['conf']}
Location: {e['location']}

Headline:
{e['titles'][0]}

Source:
{e['links'][0]}
"""

        send(msg)

while True:
    try:
        run()
    except Exception as e:
        print("ERROR:", e)

    time.sleep(60)