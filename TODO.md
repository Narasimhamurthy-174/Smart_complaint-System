# TODO

- [x] Update Flask app (`backend/app.py`) to serve the HTML pages:
  - [x] `GET /` -> render `templates/index.html`
  - [x] `GET /register.html` -> render `templates/register.html`
  - [x] `GET /dashboard.html` -> render `templates/dashboard.html`
  - [x] `GET /admin.html` -> render `templates/admin.html`
- [x] Update templates (`backend/templates/*.html`) to reference Flask static assets correctly:
  - [x] `href="style.css"` -> `href="/static/style.css"`
  - [x] `src="script.js"` -> `src="/static/script.js"`
- [x] Restart Flask and verify in browser:
  - [x] `/` loads login UI
  - [x] `/api/health` still returns `{ "status": "ok" }`
  - [x] JS calls return JSON (no 404s for JS/CSS)
- [x] Harden security for CCA submission:
  - [x] Remove hardcoded MySQL password from `backend/config.py`
  - [x] Add `.gitignore` and session-based role authorization + admin invite code
  - [x] Add privacy consent checkbox on registration
