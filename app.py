"""Daily Journal: a notebook-style journal with a Flask + SQLite backend.

Run:  python app.py   then open http://127.0.0.1:5000
"""
import calendar
import os
import re
import secrets
import sqlite3
from datetime import date, timedelta

from flask import (Flask, abort, flash, g, redirect, render_template, request,
                   send_from_directory, session, url_for)

# key -> (sentence shown under the faces, group used by the mood charts)
MOODS = {
    "angry": ("I feel angry.", "negative"),
    "sad": ("I feel sad.", "negative"),
    "okay": ("I feel okay.", "neutral"),
    "happy": ("I feel happy.", "positive"),
    "great": ("I feel great!", "positive"),
}
GROUPS = {"positive": "Happy", "neutral": "Okay", "negative": "Low"}
# key -> (label shown to the reader, icon name in the _macros icon() set)
TIME_SLOTS = {
    "morning": ("Morning", "sunrise"),
    "afternoon": ("Afternoon", "sun"),
    "evening": ("Evening", "sunset"),
    "night": ("Night", "moon"),
    "custom": ("Custom", "clock"),
}
PER_SPREAD = 14  # entries per two-page list (7 on each page)
MAX_TITLE, MAX_BODY, MAX_HIGHLIGHT = 80, 20000, 40
ALLOWED_PHOTO = {"png", "jpg", "jpeg", "gif", "webp"}
TIME_RE = re.compile(r"^([01]\d|2[0-3]):[0-5]\d$")  # HH:MM, 24-hour

SCHEMA = """
CREATE TABLE IF NOT EXISTS entries (
    id          INTEGER PRIMARY KEY AUTOINCREMENT,
    entry_date  TEXT NOT NULL,              -- YYYY-MM-DD
    mood        TEXT NOT NULL,
    title       TEXT NOT NULL,
    body        TEXT NOT NULL,
    highlights  TEXT NOT NULL DEFAULT '',   -- one per line, up to three
    photo       TEXT NOT NULL DEFAULT '',   -- filename in instance/uploads
    time_slot   TEXT NOT NULL DEFAULT 'morning',
    custom_time TEXT NOT NULL DEFAULT '',   -- HH:MM when time_slot is 'custom'
    starred     INTEGER NOT NULL DEFAULT 0
);
CREATE INDEX IF NOT EXISTS idx_entries_date ON entries (entry_date, id);
"""

# Columns added after the first release; ALTER them in on older databases.
NEW_COLUMNS = {
    "photo": "photo TEXT NOT NULL DEFAULT ''",
    "time_slot": "time_slot TEXT NOT NULL DEFAULT 'morning'",
    "custom_time": "custom_time TEXT NOT NULL DEFAULT ''",
}

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
app = Flask(__name__, instance_path=os.path.join(BASE_DIR, "instance"))
os.makedirs(app.instance_path, exist_ok=True)
app.config["DATABASE"] = os.environ.get(
    "JOURNAL_DB", os.path.join(app.instance_path, "journal.db"))
app.config["SESSION_COOKIE_SAMESITE"] = "Lax"
app.config["MAX_CONTENT_LENGTH"] = 8 * 1024 * 1024  # 8 MB cap (covers one photo)
UPLOAD_DIR = os.path.join(app.instance_path, "uploads")
os.makedirs(UPLOAD_DIR, exist_ok=True)


def load_secret_key():
    """Create a random key on first run and reuse it afterwards."""
    path = os.path.join(app.instance_path, "secret_key")
    if not os.path.exists(path):
        with open(path, "w") as f:
            f.write(secrets.token_hex(32))
    with open(path) as f:
        return f.read()


app.secret_key = os.environ.get("SECRET_KEY") or load_secret_key()


# ---------- database ----------

def db():
    if "db" not in g:
        g.db = sqlite3.connect(app.config["DATABASE"])
        g.db.row_factory = sqlite3.Row
        g.db.executescript(SCHEMA)
        have = {r["name"] for r in g.db.execute("PRAGMA table_info(entries)")}
        for col, ddl in NEW_COLUMNS.items():
            if col not in have:
                g.db.execute("ALTER TABLE entries ADD COLUMN " + ddl)
    return g.db


@app.teardown_appcontext
def close_db(_exc):
    conn = g.pop("db", None)
    if conn:
        conn.close()


def rows(sql, *args):
    return db().execute(sql, args).fetchall()


def one(sql, *args):
    return db().execute(sql, args).fetchone()


def get_entry(entry_id):
    return one("SELECT * FROM entries WHERE id = ?", entry_id) or abort(404)


# ---------- helpers ----------

def pretty_date(value):
    d = date.fromisoformat(value) if isinstance(value, str) else value
    return f"{d:%a, %b} {d.day}, {d.year}"


def pretty_time(hhmm):
    """'21:30' -> '9:30 PM'; anything odd is returned unchanged."""
    if not TIME_RE.match(hhmm or ""):
        return hhmm or ""
    h, m = (int(x) for x in hhmm.split(":"))
    return f"{h % 12 or 12}:{m:02d} {'AM' if h < 12 else 'PM'}"


def slot_text(entry):
    """What to show the reader for an entry's time of day."""
    slot = entry["time_slot"] if entry["time_slot"] in TIME_SLOTS else "morning"
    if slot == "custom" and entry["custom_time"]:
        return pretty_time(entry["custom_time"])
    return TIME_SLOTS[slot][0]


app.jinja_env.filters["pretty_date"] = pretty_date
app.jinja_env.filters["pretty_time"] = pretty_time
app.jinja_env.filters["slot_text"] = slot_text


def save_photo(file):
    """Validate an uploaded image and store it; return the new filename or None."""
    if not file or not file.filename:
        return None
    ext = file.filename.rsplit(".", 1)[-1].lower() if "." in file.filename else ""
    if ext not in ALLOWED_PHOTO:
        return None
    name = secrets.token_hex(16) + "." + ("jpg" if ext == "jpeg" else ext)
    file.save(os.path.join(UPLOAD_DIR, name))
    return name


def drop_photo(name):
    if name:
        try:
            os.remove(os.path.join(UPLOAD_DIR, name))
        except OSError:
            pass


def mood_overview(where="1=1", *args):
    """Counts and percentages per mood group, ready for the CSS donut."""
    counts = dict.fromkeys(GROUPS, 0)
    for r in rows(f"SELECT mood, COUNT(*) n FROM entries WHERE {where} GROUP BY mood", *args):
        counts[MOODS[r["mood"]][1]] += r["n"]
    total = sum(counts.values())
    pct = {k: (100 * v / total if total else 0) for k, v in counts.items()}
    top = max(counts, key=counts.get)
    return {"counts": counts, "total": total, "pct": pct,
            "top_pct": round(pct[top]), "top_label": GROUPS[top] if total else "No pages yet"}


def read_form():
    """Return (cleaned form data, error message or None)."""
    f = request.form
    slot = f.get("time_slot", "morning")
    ct = f.get("custom_time", "").strip()
    data = {
        "entry_date": f.get("entry_date", ""),
        "mood": f.get("mood", ""),
        "title": f.get("title", "").strip(),
        "body": f.get("body", "").replace("\r\n", "\n").strip(),
        "highlights": "\n".join(
            h.strip()[:MAX_HIGHLIGHT] for h in f.getlist("highlight")[:3] if h.strip()),
        "time_slot": slot if slot in TIME_SLOTS else "morning",
        "custom_time": ct if slot == "custom" and TIME_RE.match(ct) else "",
    }
    try:
        d = date.fromisoformat(data["entry_date"])
        data["entry_date"] = d.isoformat()
    except ValueError:
        data["entry_date"] = date.today().isoformat()
        return data, "Please pick a valid date."
    if data["mood"] not in MOODS:
        data["mood"] = "happy"
        return data, "Pick how you feel first."
    if data["time_slot"] == "custom" and not data["custom_time"]:
        return data, "Type a custom time like 21:30, or pick a part of the day."
    if not data["title"] or not data["body"]:
        return data, "Add a title and a few words."
    if len(data["title"]) > MAX_TITLE or len(data["body"]) > MAX_BODY:
        return data, "That page is too long to save."
    return data, None


@app.before_request
def check_csrf():
    session.setdefault("csrf", secrets.token_hex(16))
    if request.method == "POST":
        sent = request.form.get("csrf", "")
        if not secrets.compare_digest(sent.encode(), session["csrf"].encode()):
            abort(400, "This form expired. Go back, refresh and try again.")


@app.context_processor
def shared():
    return {"MOODS": MOODS, "TIME_SLOTS": TIME_SLOTS,
            "today": date.today(), "csrf": session.get("csrf", "")}


def journal_page(mode, entry, error=None):
    """The main spread: mode is 'new', 'view' or 'edit'."""
    year = date.today().year
    if mode == "new":
        older = one("SELECT id FROM entries ORDER BY entry_date DESC, id DESC LIMIT 1")
        newer = None
        position = None
    else:
        key = (entry["entry_date"], entry["id"])
        older = one("SELECT id FROM entries WHERE (entry_date, id) < (?, ?) "
                    "ORDER BY entry_date DESC, id DESC LIMIT 1", *key)
        newer = one("SELECT id FROM entries WHERE (entry_date, id) > (?, ?) "
                    "ORDER BY entry_date, id LIMIT 1", *key)
        position = one("SELECT COUNT(*) n FROM entries WHERE (entry_date, id) <= (?, ?)", *key)["n"]
    highlights = (entry["highlights"].split("\n") if entry["highlights"] else [])
    return render_template(
        "journal.html", mode=mode, entry=entry, error=error,
        tab="write" if mode == "new" else None,
        highlights=highlights + [""] * (3 - len(highlights)),
        year_count=one("SELECT COUNT(*) n FROM entries WHERE entry_date LIKE ?", f"{year}-%")["n"],
        recent=rows("SELECT id, mood, title FROM entries ORDER BY entry_date DESC, id DESC LIMIT 3"),
        overview=mood_overview(), older=older, newer=newer, position=position,
        total=one("SELECT COUNT(*) n FROM entries")["n"]), (400 if error else 200)


# ---------- writing and reading ----------

@app.get("/")
def new():
    return journal_page("new", {
        "entry_date": date.today().isoformat(), "mood": "happy",
        "title": "", "body": "", "highlights": "",
        "photo": "", "time_slot": "morning", "custom_time": ""})


@app.post("/entries")
def create():
    data, error = read_form()
    if error:
        data["photo"] = ""
        return journal_page("new", data, error)
    data["photo"] = save_photo(request.files.get("photo")) or ""
    db().execute(
        "INSERT INTO entries (entry_date, mood, title, body, highlights, photo, time_slot, custom_time) "
        "VALUES (:entry_date, :mood, :title, :body, :highlights, :photo, :time_slot, :custom_time)", data)
    db().commit()
    # Land on a fresh, blank page (not the saved entry, which looks like the
    # page just written) so creating a journal visibly opens a new one.
    flash("Page saved to your journal!")
    return redirect(url_for("new"))


@app.get("/entries/<int:entry_id>")
def view(entry_id):
    return journal_page("view", get_entry(entry_id))


@app.route("/entries/<int:entry_id>/edit", methods=["GET", "POST"])
def edit(entry_id):
    entry = get_entry(entry_id)
    if request.method == "GET":
        return journal_page("edit", entry)
    data, error = read_form()
    data["id"] = entry_id
    if error:
        data["photo"] = entry["photo"]  # keep the current photo while re-showing the form
        return journal_page("edit", data, error)
    new_photo = save_photo(request.files.get("photo"))
    if new_photo:                               # a replacement was uploaded
        drop_photo(entry["photo"])
        data["photo"] = new_photo
    elif request.form.get("remove_photo"):      # user asked to remove it
        drop_photo(entry["photo"])
        data["photo"] = ""
    else:                                       # leave it as it was
        data["photo"] = entry["photo"]
    db().execute(
        "UPDATE entries SET entry_date = :entry_date, mood = :mood, title = :title, "
        "body = :body, highlights = :highlights, photo = :photo, "
        "time_slot = :time_slot, custom_time = :custom_time WHERE id = :id", data)
    db().commit()
    flash("Changes saved!")
    return redirect(url_for("view", entry_id=entry_id))


@app.post("/entries/<int:entry_id>/star")
def star(entry_id):
    get_entry(entry_id)
    db().execute("UPDATE entries SET starred = 1 - starred WHERE id = ?", (entry_id,))
    db().commit()
    return redirect(url_for("view", entry_id=entry_id))


@app.post("/entries/<int:entry_id>/delete")
def delete(entry_id):
    entry = get_entry(entry_id)
    drop_photo(entry["photo"])
    db().execute("DELETE FROM entries WHERE id = ?", (entry_id,))
    db().commit()
    return redirect(url_for("entries"))


@app.get("/uploads/<name>")
def uploads(name):
    return send_from_directory(UPLOAD_DIR, name)


# ---------- the side tabs ----------

def entry_list(tab, heading, where="1=1", *args):
    args = list(args)
    q = request.args.get("q", "").strip()
    tod = request.args.get("tod", "all")
    on = request.args.get("on", "").strip()
    try:
        on = date.fromisoformat(on).isoformat() if on else ""
    except ValueError:
        on = ""
    if q:
        like = "%" + q.replace("\\", "\\\\").replace("%", "\\%").replace("_", "\\_") + "%"
        where += " AND (title LIKE ? ESCAPE '\\' OR body LIKE ? ESCAPE '\\' OR highlights LIKE ? ESCAPE '\\')"
        args += [like, like, like]
    if tod in TIME_SLOTS:
        where += " AND time_slot = ?"
        args.append(tod)
    else:
        tod = "all"
    if on:                       # a single calendar day
        where += " AND entry_date = ?"
        args.append(on)
    total = one(f"SELECT COUNT(*) n FROM entries WHERE {where}", *args)["n"]
    pages = max(1, -(-total // PER_SPREAD))
    page = min(max(request.args.get("page", 1, type=int), 1), pages)
    found = rows(f"SELECT * FROM entries WHERE {where} ORDER BY entry_date DESC, id DESC "
                 "LIMIT ? OFFSET ?", *args, PER_SPREAD, (page - 1) * PER_SPREAD)
    return render_template("list.html", tab=tab, heading=heading, q=q, tod=tod, on=on, total=total,
                           page=page, pages=pages, half=PER_SPREAD // 2, entries=found)


@app.get("/entries")
def entries():
    return entry_list("list", "My Journal")


@app.get("/starred")
def starred():
    return entry_list("starred", "Starred Pages", "starred = 1")


@app.get("/year/<int:year>")
def year(year):
    if not 1900 <= year <= 9998:
        abort(404)
    # Later entries overwrite earlier ones, so each day shows its latest mood.
    days = {r["entry_date"]: r for r in rows(
        "SELECT id, entry_date, mood, title FROM entries WHERE entry_date LIKE ? "
        "ORDER BY entry_date, id", f"{year:04d}-%")}
    cal = calendar.Calendar(firstweekday=0)
    months = [(calendar.month_name[m], [d for w in cal.monthdatescalendar(year, m) for d in w], m)
              for m in range(1, 13)]
    return render_template("year.html", tab="year", year=year, months=months, days=days)


@app.get("/stats")
def stats():
    this_year = date.today().year
    dates = {date.fromisoformat(r["entry_date"])
             for r in rows("SELECT DISTINCT entry_date FROM entries")}
    longest = run = 0
    previous = None
    for d in sorted(dates):
        run = run + 1 if previous and d - previous == timedelta(1) else 1
        longest, previous = max(longest, run), d
    # The current streak survives until a full day has been missed.
    day = date.today()
    if day not in dates:
        day -= timedelta(1)
    current = 0
    while day in dates:
        current += 1
        day -= timedelta(1)

    per_mood = dict.fromkeys(MOODS, 0)
    per_mood.update({r["mood"]: r["n"] for r in
                     rows("SELECT mood, COUNT(*) n FROM entries GROUP BY mood")})
    months = [dict.fromkeys(GROUPS, 0) for _ in range(12)]
    for r in rows("SELECT entry_date, mood FROM entries WHERE entry_date LIKE ?", f"{this_year}-%"):
        months[int(r["entry_date"][5:7]) - 1][MOODS[r["mood"]][1]] += 1
    words = sum(len(r["body"].split()) for r in rows("SELECT body FROM entries"))
    return render_template(
        "stats.html", tab="stats", year=this_year, overview=mood_overview(),
        current=current, longest=longest, words=words, per_mood=per_mood, months=months,
        month_max=max(1, *(sum(m.values()) for m in months)), abbr=calendar.month_abbr)


@app.errorhandler(400)
@app.errorhandler(404)
@app.errorhandler(413)
def error_page(err):
    text = {404: "This page isn't in your journal.",
            413: "That photo is too large — please keep it under 8 MB."
            }.get(err.code, err.description)
    return render_template("error.html", text=text), err.code


if __name__ == "__main__":
    app.run(debug=os.environ.get("FLASK_DEBUG") == "1")
