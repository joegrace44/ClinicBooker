# ClinicBooker
 
A minimal clinic appointment booker built with Python Flask and SQLite, made to demonstrate common web vulnerabilities and how to fix them. Released under the MIT License.
 
## Branches
 
- `main` – project setup and documentation (README, licence, requirements, .gitignore)
- `insecure` – the working app with the vulnerabilities deliberately included
- `secure` – created from `insecure`, with one commit per group of fixes
 
Features: register, log in, search doctors, book an appointment with a reason, view your appointments, and an admin page listing every appointment.
 
## Running it (Windows, PowerShell)
 
```
git clone https://github.com/joegrace44/ClinicBooker.git
cd ClinicBooker
git checkout secure          (or: git checkout insecure)
python -m venv venv
venv\Scripts\Activate.ps1
pip install -r requirements.txt
python app.py
```
 
Open http://127.0.0.1:5000. The SQLite database (`clinic.db`) is created on first run.
 
Admin login: `admin` / `admin123` (on `secure`, this can be changed with the `ADMIN_PASSWORD` environment variable).
 
## Running the tests
 
```
playwright install chromium
pytest -v
```
 
If the Chromium download fails, point the tests at an installed browser instead:
 
```
$env:BROWSER_PATH = "C:\Program Files (x86)\Microsoft\Edge\Application\msedge.exe"
pytest -v
```
 
The same tests are on both branches. On `secure` all 11 pass. On `insecure` only the normal booking test passes and every security test fails, which shows the vulnerabilities are real.
 
## Vulnerabilities and fixes
 
| Vulnerability | Demo on `insecure` | Fix on `secure` |
|---|---|---|
| SQL injection | Search `zzz' OR 1=1 --` → all doctors listed | Parameterised query + allow-list validation |
| Reflected XSS | Search `<script>alert("XSS")</script>` → pop-up | Jinja auto-escaping + CSP header |
| Stored XSS | Book with a script as the reason; admin opens Admin → pop-up | Auto-escaping + CSP header |
| DOM-based XSS | Open `/appointments#<img src=x onerror=alert("XSS")>` → pop-up | `textContent` instead of `innerHTML` |
| Sensitive data exposure | Plain-text passwords; `/appointment/1` shows another patient's booking; stack traces | scrypt password hashing, ownership check (404), debug off |
| Logging | Nothing logged | `security.log` records logins, failed logins, rejected input and denied access |
