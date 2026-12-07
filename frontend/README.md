# Praesto AI — Frontend (M4 Coordinator, with shared foundation for M3)

Stack: React + Vite + Tailwind + Axios + Leaflet.

## Run
```
npm install
npm run dev        # http://localhost:5173
```
Backend must be running on http://localhost:8000 (see `.env`, `VITE_API_URL`).

## M4 (done here, branch `frontend-coordinator`)
Login · Requests dashboard (status/priority filters) · Case detail (map, timeline, status update) ·
Inventory · AI suggestions + approve · Role requests (admin).

## M3 — how to start (branch `frontend-citizen`)
Reuse these as-is so both apps match:
- `tailwind.config.js` + `src/index.css` — blue / orange / cream theme and `.btn-primary`, `.field`, `.panel`
- `src/lib/api.js` — Axios client, token header, `errMsg`, `priorityOf`
- `src/lib/auth.jsx` — login state
- `src/components/ui.jsx` — `PriorityBadge`, `ErrorBox`, etc. · `src/components/CaseMap.jsx` — Leaflet map

Add citizen pages in `src/pages/` (signup, report, create case, share with consent, status, nearby facilities)
and swap the routes/nav in `src/App.jsx` and `src/components/Layout.jsx`.
Rules: P1–P4/Unknown · show urgent guidance first if `immediate_action_required` · sharing needs explicit consent.

Response field names are read defensively; if a field looks blank, check `/docs` and adjust the page.
