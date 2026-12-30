"""Optional: fill the journal with sample pages so every tab has something to show.

Run:  python seed.py     (only works while the journal is empty)
"""
import random
from datetime import date, timedelta

from app import app, db, one

SAMPLES = {
    "great": [("Best day in weeks", "Everything clicked today.\nI want to remember this feeling.", "Big win\nCalled a friend")],
    "happy": [("Feeling Good Today", "Today was a really good day.\nI got a lot done, felt motivated,\nand finally had some peace of mind.\nI'm grateful for the little things:\ngood health, supportive family,\nand another day to improve myself.", "Felt productive\nStayed positive\nLearned something new"),
              ("A slow, sunny morning", "Tea on the balcony, then a long walk.\nNo rush at all.", "Walked 5 km")],
    "okay": [("Just a normal day", "Work, food, sleep.\nNothing special, nothing bad.", "Cleared my inbox")],
    "sad": [("Missing home a little", "Quiet evening. Tomorrow will be lighter.", "")],
    "angry": [("Traffic, again", "Two hours in the car.\nWriting this down so I can let it go.", "")],
}

with app.app_context():
    if one("SELECT 1 FROM entries LIMIT 1"):
        raise SystemExit("Your journal already has pages, so nothing was added.")
    rng = random.Random(7)
    for back in range(150, -1, -1):
        if back > 4 and rng.random() < 0.6:
            continue
        mood = "happy" if back == 0 else rng.choices(list(SAMPLES), [3, 5, 3, 1.5, 1])[0]
        title, body, highlights = SAMPLES[mood][0] if back == 0 else rng.choice(SAMPLES[mood])
        db().execute(
            "INSERT INTO entries (entry_date, mood, title, body, highlights, starred) VALUES (?,?,?,?,?,?)",
            ((date.today() - timedelta(back)).isoformat(), mood, title, body, highlights, rng.random() < 0.15))
    db().commit()
    print("Added sample pages.")
