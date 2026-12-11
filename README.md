# Kumon Flow Tracker (v1.2)

Mobile-friendly Django site for teachers at BRAC Kumon Baridhara J Block to record
each student's Kumon class flow (one universal 13-step flow) and view flow reports. No login, roles or admin (V1 rule).

## Quick start (local, PostgreSQL)

```bash
python -m venv .venv
source .venv/bin/activate          # Windows: .venv\Scripts\activate
pip install -r requirements.txt
cp .env.example .env               # then set DB_PASSWORD etc.
createdb kumon                     # or create the database in pgAdmin
python manage.py migrate
python manage.py seed_demo         # activity templates + demo students + ~6 weeks of sessions
python manage.py runserver
```

Open http://127.0.0.1:8000/

No PostgreSQL yet? Put `USE_SQLITE=1` in `.env` (only allowed when `DEBUG=True`) to look around.

## Demo data

`python manage.py seed_demo` creates 8 students with a mix of N/A conditional steps,
deliberately missing sessions (to see "1 of 2 sessions recorded"), and a missed-step pattern.
`python manage.py seed_demo --reset` wipes all students/sessions first.
Try searching "ayman" or "sadik".

Production data: run only `python manage.py seed_activities` (creates the 13 activity
templates) and do **not** run `seed_demo`. The tracker also creates them automatically the
first time it opens, so a fresh deploy works even before this command is run.

## Remove demo data / import real students

Both commands show a preview first and change nothing until you add `--yes`.
Run them from your machine with the production `DATABASE_URL` in `.env`.

```bash
python manage.py remove_demo_students          # preview the 8 seed_demo students
python manage.py remove_demo_students --yes    # delete them and their sessions

pip install openpyxl                           # only needed for Excel files
python manage.py import_students students.xlsx         # preview names
python manage.py import_students students.xlsx --yes   # add them
```

`import_students` finds the column whose header contains "name" (else column A); use
`--column B` or `--column "Student Name"` and `--sheet Sheet2` to choose. Blank cells, numbers,
names repeated in the file and names already on the site are skipped, so re-running is safe.

## Activity names / flows

Edit `tracking/flows.py`, then `python manage.py seed_activities`. Old sessions keep the
name they were saved with.

Since v1.2 there is one universal flow per student (no Math/EFL split) and students are added
by name only. Required steps (3, 5, 6, 10) can be marked N/A and are then left out of the score.
Records saved before v1.2 under Math or EFL are kept in the database and in the CSV export,
but reports show only the Kumon flow.

## Settings worth knowing

| Variable | Purpose |
|---|---|
| `DJANGO_SECRET_KEY` | required when `DEBUG` is off |
| `DEBUG` | `True` locally, `False` in production |
| `DATABASE_URL` | production PostgreSQL (Neon), takes priority over `DB_*` |
| `DB_NAME/USER/PASSWORD/HOST/PORT` | local PostgreSQL |
| `ALLOWED_HOSTS`, `CSRF_TRUSTED_ORIGINS` | set to your Vercel domain |
| `WEEK_START_DAY` | 0 = Monday (default) … 5 = Saturday, 6 = Sunday |

Weekly reports expect 2 sessions per week (`EXPECTED_SESSIONS_PER_WEEK` in `config/settings.py`).

## Deploy to Vercel (short version)

1. Push to GitHub (`.env` is git-ignored).
2. Create a hosted PostgreSQL (e.g. Neon). In Vercel Environment Variables set
   `DJANGO_SECRET_KEY`, `DATABASE_URL`, `DEBUG=False`, `ALLOWED_HOSTS`, `CSRF_TRUSTED_ORIGINS`.
3. Static files: `STATIC_ROOT` is set and WhiteNoise serves them; `collectstatic` must run at
   build time. Follow the current Vercel Django guide for the exact build command.
4. Run migrations deliberately from your machine against the production `DATABASE_URL`:
   `python manage.py migrate && python manage.py seed_activities`
5. Test add, search, save and report on the live site.
6. **Privacy:** there is no login. Turn on Vercel deployment protection before entering real data.
7. Plan regular database backups. CSV export: `/export/sessions.csv` (or per student from the report page).

## Run tests

```bash
python manage.py test
```


## Design notes (v1.1)

- Home page with the centre name, a "How it works" section (hover or focus a step for more detail) and quick actions.
- Navbar: Home, How it works, Add student, Track student, Student report. "Track student" and "Student report" open the student search (`/students/?go=track` and `?go=report`) and each result links straight to the tracker or report.
- No Bootstrap dependency: all styling is in `static/css/app.css` (fonts load from Google Fonts and fall back to system fonts offline).
