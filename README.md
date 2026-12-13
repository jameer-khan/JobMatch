# JobMatch - Job Recommendation Portal

A Django job portal that **recommends jobs by matching a candidate's skills, qualification and experience**, with a company side (registration -> admin approval -> job posting -> applicant review) and a token-authenticated REST API.

## Features

**Job seekers**
- Register / login, build a profile (skills, qualification, experience)
- Recommended jobs ranked by match score (60% skills, 20% qualification, 20% experience), with search, filters and pagination
- Save jobs, apply with one click, track application status (Pending / Reviewed / Accepted / Rejected)

**Companies**
- Company registration (validated, unique email and name) -> **admin approval required**
- Company login and dashboard (jobs, applicants, awaiting-review counts)
- Only **approved** companies can post, edit and delete jobs - and only their own
- Review applicants ranked by match score and update their status

**Admin**
- Approve / reject / reset companies from the Django admin (bulk actions); approval sends an email
- Manage jobs, applications (status editable in the list), profiles

**REST API (token authentication)**
- `POST /api/login/` -> token, `POST /api/logout/` -> revoke token
- `GET/POST /api/jobs/`, `GET/PUT/PATCH/DELETE /api/jobs/<id>/`
- Original routes (`/api/jobs/create/`, `/update/<id>/`, ...) still work

## Tech stack
Python, Django, Django REST Framework (TokenAuthentication), SQLite, HTML/CSS (no framework, responsive).

## Setup
```bash
python -m venv .venv
.venv\Scripts\activate          # Windows   (source .venv/bin/activate on macOS/Linux)
pip install -r requirements.txt
python manage.py migrate
python manage.py createsuperuser   # skip if you already have one
python manage.py runserver
```
Open http://127.0.0.1:8000/ - admin at `/admin/`.

Optional environment variables are listed in `.env.example` (`DJANGO_SECRET_KEY`, `DJANGO_DEBUG`, `DJANGO_ALLOWED_HOSTS`).

## Typical workflow
1. A company registers at `/company/register/` (status: **Pending**).
2. An admin opens `/admin/` -> Companies -> selects it -> **Approve selected companies**.
3. The company logs in at `/company/login/` and posts jobs from its dashboard.
4. A job seeker signs up, completes their profile and sees the job in **Recommended**.
5. The seeker applies; the company opens **Applicants**, reviews and updates the status.
6. The seeker sees the new status under **My Applications**.

## REST API quick reference
| Method | URL | Who | Notes |
|---|---|---|---|
| POST | `/api/login/` | anyone | body: `username`, `password` -> `token`, `role` |
| POST | `/api/logout/` | token | revokes the token |
| GET | `/api/jobs/` | token | `?search=` `?location=` `?qualification=` |
| POST | `/api/jobs/` | approved company | creates job for that company |
| GET | `/api/jobs/<id>/` | token | |
| PUT / PATCH | `/api/jobs/<id>/` | owner (approved) | full / partial update |
| DELETE | `/api/jobs/<id>/` | owner (approved) | |

Send the token as `Authorization: Token <key>`. A ready-made Postman collection is in `postman/`.

## Tests
```bash
python manage.py test
```
Covers registration, approval, permissions, applicants, the REST API and the full end-to-end workflow. See `TESTING.md` for Postman steps.

## Security notes
- Job posting / editing / deleting is gated by admin approval (web **and** API) and by ownership
- CSRF on all forms, POST-only state changes, safe `next` redirects, password validators
- Login-API throttling and global DRF throttles; tokens can be revoked with `/api/logout/`
- Secret key, debug flag and allowed hosts read from the environment; HTTPS hardening switches on when `DJANGO_DEBUG=False`

## Project structure
```
jobrecommendation/   project settings and root URLs
jobapp/              models, forms, views, serializers, admin, tests
templates/           base.html + pages + partials/
static/css/          design system (style.css)
postman/             API collection
```
