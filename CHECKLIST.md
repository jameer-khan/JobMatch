# JobMatch - Task Checklist

Legend: [x] implemented and statically checked - [ ] pending
**Status of verification: code written and statically checked; the automated tests and Postman collection have NOT been executed yet (the build sandbox had no Django installation and no network). Run `python manage.py test` locally first.**

## Requested tasks
- [x] 1. Analysed existing project (models, views, URLs, templates, DB contents) before editing
- [x] 2. Company registration, admin approval, company login, dashboard
- [x] 3. Only approved companies can post / edit / delete jobs (web + API, ownership enforced)
- [x] 4. Company registration on homepage (hero area, employer CTA band, navbar, footer)
- [x] 5. Responsive, modern UI (new design system, shared base template, all pages converted)
- [x] 6. REST API token auth with GET / POST / PUT / PATCH / DELETE + Postman collection
- [ ] 6b. Run the Postman collection against a live server (needs your machine)
- [x] 7. End-to-end workflow test written (company registration -> approval -> job -> application -> status)
- [ ] 7b. Execute the test-suite (`python manage.py test`) and fix anything it reports
- [x] 8. Extra improvements (below)

## Extra improvements
- [x] Applicant review page with match score + status updates (company side)
- [x] Jobs of unapproved/rejected companies hidden from seekers and API
- [x] Server-side validation shared by forms and API (skills normalisation, experience 0-50, duplicate email / company name)
- [x] Atomic user + company creation; company accounts cannot apply for jobs
- [x] Pagination, `select_related`, annotated counts (no N+1), DB index on status / created_at
- [x] Safe `next` redirects, throttled token login, token revoke endpoint, env-based settings, HTTPS hardening switch
- [x] Admin bulk approve / reject with approval email
- [x] README, requirements.txt, .gitignore, .env.example, TESTING.md

## Left untouched on purpose
- `CompanyProfile` model (unused duplicate of `Company`, 0 rows) - kept to avoid a destructive migration; safe to remove later
- Logout via GET (existing behaviour and tests)
- Existing data: your company `jameerTechpark` is auto-approved by the migration; the 4 old jobs without a company still show

## Ideas for later
- [ ] Resume upload, job detail page, email notification on status change
- [ ] Docker + PostgreSQL + deployment (Render / Railway)
