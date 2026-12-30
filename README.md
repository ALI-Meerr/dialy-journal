# Daily Journal

A notebook-style journal: HTML + CSS in front, Flask + SQLite behind.
It looks and turns like a real vintage book on a wooden desk.

## Features

- **Write, read, edit and delete** journal pages (title, body, mood, up to 3 highlights).
- **Favorite** a page with the ⭐ star; the **Favourites** tab collects them.
- **Attach a photo** to a page — it shows as a polaroid clipped to the paper. Add,
  replace or remove it when editing. Photos live in `instance/uploads/` and are
  deleted with their entry.
- **Time of day** per page — Morning / Afternoon / Evening / Night, or a **Custom**
  time (e.g. 21:30, shown as 9:30 PM).
- **Search** your pages by text and/or **filter by time of day** on the My Journal tab.
- **Page-turn animation** — a 3D paper flip when you click the next / previous arrows
  (skipped automatically on small screens or when reduced-motion is requested).
- Mood overview donut, year-in-moods calendar, streaks and stats.
- Fully responsive: two-page spread on wide screens, one page at a time on phones.

## Run it

```bash
python -m venv .venv
source .venv/bin/activate      # Windows: .venv\Scripts\activate
pip install -r requirements.txt
python app.py
```

Open http://127.0.0.1:5000. Run `python seed.py` first if you want sample pages.

## Where things are

| Path | What it does |
|---|---|
| `app.py` | Routes, database, streak and mood calculations |
| `templates/base.html` | Desk, book cover, header, side tabs |
| `templates/journal.html` | The main two-page spread: write, read, edit |
| `templates/list.html`, `year.html`, `stats.html` | The side tabs |
| `templates/_macros.html` | Hand-drawn SVG icons and faces |
| `static/style.css` | All styling. Colours are variables at the top |
| `static/journal.js` | Small optional enhancements: date sync, custom-time toggle, photo preview, page-flip |
| `instance/journal.db` | Your entries (created on first run; back this up) |
| `instance/uploads/` | Attached photos (created on first run; back this up) |

## Sizing

The layout is drawn on a 771 x 570 canvas where `1rem` = 10 canvas pixels, and
the root font size scales that canvas to the window. To move something, change
its `rem` values.

## Before putting it online

There is no login: anyone who can open the site can read the journal. Add
accounts and run it behind a production server such as Waitress or Gunicorn.
