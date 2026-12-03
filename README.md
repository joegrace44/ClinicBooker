# ClinicBooker

A minimal clinic appointment booker built with Python Flask and SQLite, made to demonstrate common web vulnerabilities and how to fix them.

Released under the MIT License (see `LICENSE`).

### Branches
- `main` – the shared starting code (the app before any vulnerabilities or fixes were added)
- `insecure` – the vulnerable version (contents of the `insecure/` folder)
- `secure` – the fixed version (contents of the `secure/` folder)

Features: register, log in, search doctors, book an appointment with a reason, view your appointments, and an admin page listing every appointment.

## Running it (Windows)

```
cd secure            (or: cd insecure)
python -m venv venv
venv\Scripts\activate
pip install -r requirements.txt
python app.py
```

Open http://127.0.0.1:5000. The database is created on first run.
Admin login: `admin` / `admin123`

### Running the tests
```
pip install -r requirements.txt
playwright install chromium
pytest
```
The same tests are on both branches. On `secure` all 11 pass. On `insecure` only the normal booking test passes and every security test fails, which shows the vulnerabilities are real.

## Vulnerabilities and fixes

| Vulnerability | Where | How to demo (insecure) | Fix (secure) |
|---|---|---|---|
| SQL injection | Doctor search | Search `zzz' OR 1=1 --` → every doctor is listed | Parameterised query (`?` placeholders) + allow-list input validation |
| Reflected XSS | Search results | Search `<script>alert("XSS")</script>` → pop-up | Jinja auto-escaping (no `\|safe`) + CSP header |
| Stored XSS | Appointment reason shown on admin page | Book with reason `<script>alert("XSS")</script>`, log in as admin, open Admin → pop-up | Auto-escaping + CSP header |
| DOM-based XSS | Appointment filter read from the URL | Open `/appointments#<img src=x onerror=alert("XSS")>` → pop-up | `textContent` instead of `innerHTML`, script moved to `static/filter.js` so CSP can block inline scripts |
| Sensitive data exposure | Passwords, appointment pages, errors | Passwords readable in `clinic.db`; log in as a second user and open `/appointment/1` → another patient's appointment; bad input shows a stack trace | Hashed passwords, ownership check (404), debug off with generic error pages |
| Logging and monitoring | – | Nothing is logged | `security.log` records logins, failed logins, rejected input and denied access (the input itself is never logged) |

Use double quotes in the XSS payloads. In the insecure version, a single quote breaks the SQL query first.

## Tests

| Test | Checks |
|---|---|
| T01 | Passwords are stored hashed |
| T02 | SQL injection in search returns no doctors |
| T03 | Reflected XSS payload is escaped |
| T04 | Stored XSS payload is escaped on the admin page |
| T05 | A patient cannot open another patient's appointment (404) |
| T03b | Output is still escaped if validation is bypassed (defence in depth) |
| T06 | Content Security Policy header is set |
| B01 | Browser: register, search and book an appointment (Playwright) |
| B02 | Browser: reflected XSS pop-up does not fire |
| B03 | Browser: stored XSS pop-up does not fire on the admin page |
| B04 | Browser: DOM-based XSS pop-up does not fire |
