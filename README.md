# ClinicBooker

A minimal clinic appointment booker built with Python Flask and SQLite, made to demonstrate common web vulnerabilities and how to fix them.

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
