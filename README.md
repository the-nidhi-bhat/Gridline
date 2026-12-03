# GRIDLINE

Run the week from one grid.

[Hosted demo](https://gridline-team-workspace.vercel.app) · [Release status](docs/STATE.md)

The public board contains 18 fictional launch tasks. It keeps edits in the current browser tab for up to 24 hours. The separate Django application uses database-backed accounts, sessions, private workspaces, single-use invitations, assignments, evidence and reviews. The live workspace runs Django on Vercel and stores private records in Neon PostgreSQL. See [deployment and Google sign-in](docs/DEPLOYMENT.md).

## Run the full application on Windows

Requires Python 3.11 or later. From the checkout:

```powershell
python -m venv .venv
.\.venv\Scripts\python -m pip install -r requirements.txt
.\.venv\Scripts\python manage.py migrate
.\.venv\Scripts\python manage.py runserver
```

Open http://127.0.0.1:8000/workspace/ to create an account. Create a workspace, enter the registered recipient username and issue a token, then share it privately with the intended teammate. Each teammate signs in from their own session and enters the token. Tokens are bound to that recipient and expire after 48 hours. The owner can designate a lead for a member. The lead assigns work, reviews submitted evidence and requests changes or approves the current submission. Reload to see other users’ updates.

## Verification

```powershell
.\.venv\Scripts\python manage.py test teamwork.tests
.\.venv\Scripts\python -m pip install playwright==1.65.3
.\.venv\Scripts\python manage.py test teamwork.browser_checks
```

The browser check requires Microsoft Edge. Test databases are isolated. Django generates the local signing key and SQLite file on first use. Both are excluded from Git. Production settings read process environment variables directly. The example file is not automatically loaded.

## Recovery

Stop all application processes before copying the SQLite file and any journal files. Keep the signing key and backups in access-controlled storage. To test restoration, point GRIDLINE_DB at a separate copy, run migrations and check the records before routing traffic. Production recovery has not been verified.
