# TODO

- [ ] Update Flask app (`backend/app.py`) to serve the HTML pages:
  - [ ] `GET /` -> render `templates/index.html`
  - [ ] `GET /register.html` -> render `templates/register.html`
  - [ ] `GET /dashboard.html` -> render `templates/dashboard.html`
  - [ ] `GET /admin.html` -> render `templates/admin.html`
- [ ] Update templates (`backend/templates/*.html`) to reference Flask static assets correctly:
  - [ ] `href="style.css"` -> `href="/static/style.css"`
  - [ ] `src="script.js"` -> `src="/static/script.js"`
- [ ] Restart Flask and verify in browser:
  - [ ] `/` loads login UI
  - [ ] `/api/health` still returns `{ "status": "ok" }`
  - [ ] JS calls return JSON (no 404s for JS/CSS)

