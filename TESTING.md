# Testing JobMatch

## 1. Automated tests
```bash
python manage.py makemigrations --check   # must say "No changes detected"
python manage.py migrate
python manage.py test -v 2
```
Expected: every test passes (the original 9 tests plus the new company, approval, permission, API and end-to-end tests).

## 2. Manual workflow (5 minutes)
1. `python manage.py runserver`
2. `/company/register/` -> register "Test Co" (note the success message about approval)
3. `/company/login/` -> dashboard shows the **Pending** banner and a disabled *Post New Job* button
4. Try `/company/post-job/` directly -> redirected back to the dashboard with a warning
5. `/admin/` -> Companies -> select Test Co -> action **Approve selected companies** (an email is printed in the runserver console)
6. Back on the company dashboard (refresh) -> status **Approved**; post a job
7. Log out, sign up as a job seeker at `/register/`, log in, fill in `/profile/`
8. `/recommendations/` -> the new job appears with a match score; click **Apply Now**
9. Log in as the company -> Dashboard -> **Applicants** -> change status to Accepted
10. Log in as the seeker -> **My Applications** shows *Accepted*

## 3. Postman
1. Import `postman/JobMatch.postman_collection.json`
2. Open the collection -> **Variables** and fill in `company_username` / `company_password` (an **approved** company) and `seeker_username` / `seeker_password` (a normal job seeker). `base_url` defaults to `http://127.0.0.1:8000`.
3. Run the collection with the **Runner** (folders in order). Each request has assertions:

| Request | Expected |
|---|---|
| Login company / seeker | 200 + token (saved automatically) |
| Login wrong password | 400 |
| GET /api/jobs/ | 200, array |
| POST /api/jobs/ | 201 (saves `job_id`) |
| GET /api/jobs/{id}/ | 200 |
| PUT /api/jobs/{id}/ | 200 |
| PATCH /api/jobs/{id}/ | 200 |
| DELETE /api/jobs/{id}/ | 200, then GET -> 404 |
| GET without token | 401 |
| POST as job seeker | 403 |
| POST invalid body | 400 with field errors |
| Logout then reuse token | 200 then 401 |
