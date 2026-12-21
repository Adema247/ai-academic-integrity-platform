# Web interface (skeleton)

React + Vite client for the backend API. It covers the main flow end to end; Ademi extends the
design, the review/contest screens and the contribution view.

| Role | What works |
|---|---|
| Instructor / admin | sign in, upload a DOCX/PDF for a student or a ZIP batch, list of reports with the human / AI / AI + humanizer estimate and the number of reference and link issues, report page with flagged fragments, segment map, reference and link tables, re-run analysis, release to student, PDF download |
| Student | register, give consent (Law of RK No. 94-V), see released reports, download the PDF, request a review |

```bash
# backend on :8000 first (docker compose up), then:
cd frontend && npm install && npm run dev     # http://localhost:5173
```

Requests to `/api/*` are proxied to `http://localhost:8000` (change with `API_URL=...`).
`npm run build` writes a static bundle to `dist/`.
