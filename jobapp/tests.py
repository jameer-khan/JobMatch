
from django.core import mail
from django.core.cache import cache
from django.test import TestCase
from django.contrib.auth.models import User
from django.urls import reverse
from rest_framework.authtoken.models import Token
from rest_framework.test import APIClient

from .models import (
    UserProfile,
    Company,
    Job,
    SavedJob,
    Application
)


class JobMatchTesting(TestCase):

    def setUp(self):

        self.user = User.objects.create_user(
            username="testuser",
            password="test12345"
        )

        self.profile = UserProfile.objects.create(
            user=self.user,
            name="Test User",
            skills="Python, Django, SQL",
            qualification="B.Tech",
            experience=1,
            preferred_role="Python Developer"
        )

        self.job = Job.objects.create(
            title="Python Developer",
            required_skills="Python, Django, SQL",
            qualification="B.Tech",
            experience=1,
            location="Chennai"
        )

    # HOME PAGE TEST
    def test_home_page(self):

        response = self.client.get(reverse('home'))

        self.assertEqual(response.status_code, 200)

    # LOGIN TEST
    def test_user_login(self):

        response = self.client.post(
            reverse('login'),
            {
                'username': 'testuser',
                'password': 'test12345'
            }
        )

        self.assertRedirects(response, reverse('home'))

    # PROFILE TEST
    def test_profile_page(self):

        self.client.force_login(self.user)

        response = self.client.get(reverse('profile'))

        self.assertEqual(response.status_code, 200)

    # JOB RECOMMENDATION TEST
    def test_job_recommendation(self):

        self.client.force_login(self.user)

        response = self.client.get(
            reverse('recommend_jobs')
        )

        self.assertEqual(response.status_code, 200)

        self.assertEqual(
            response.context['recommended_jobs'][0].match_percentage,
            100
        )

    # SAVE JOB TEST
    def test_save_job(self):

        self.client.force_login(self.user)

        response = self.client.post(
            reverse('save_job', args=[self.job.id])
        )

        self.assertEqual(SavedJob.objects.count(), 1)

    # APPLY JOB TEST
    def test_apply_job(self):

        self.client.force_login(self.user)

        response = self.client.post(
            reverse('apply_job', args=[self.job.id])
        )

        self.assertEqual(Application.objects.count(), 1)

    # DUPLICATE APPLICATION TEST
    def test_duplicate_application(self):

        self.client.force_login(self.user)

        self.client.post(
            reverse('apply_job', args=[self.job.id])
        )

        self.client.post(
            reverse('apply_job', args=[self.job.id])
        )

        self.assertEqual(Application.objects.count(), 1)

    # SAVED JOB PAGE TEST
    def test_saved_jobs_page(self):

        self.client.force_login(self.user)

        response = self.client.get(
            reverse('saved_jobs')
        )

        self.assertEqual(response.status_code, 200)

    # MY APPLICATIONS TEST
    def test_my_applications_page(self):

        self.client.force_login(self.user)

        response = self.client.get(
            reverse('my_applications')
        )

        self.assertEqual(response.status_code, 200)

    # LOGOUT TEST
    def test_user_logout(self):

        self.client.force_login(self.user)

        response = self.client.get(
            reverse('logout')
        )

        self.assertRedirects(
            response,
            reverse('login')
        )


# =====================================================================
# HELPERS
# =====================================================================

STRONG_PASSWORD = "Str0ng-Pass!234"

JOB_PAYLOAD = {
    "title": "Django Developer",
    "required_skills": "Python, Django, SQL",
    "qualification": "B.Tech",
    "experience": 1,
    "location": "Chennai",
}


def make_company(username, status=Company.STATUS_APPROVED, name=None):
    user = User.objects.create_user(
        username=username,
        email=f"{username}@example.com",
        password=STRONG_PASSWORD
    )
    company = Company.objects.create(
        user=user,
        company_name=name or f"{username} Pvt Ltd",
        email=user.email,
        location="Chennai",
        status=status
    )
    return company


def make_job(company, title="Python Developer", **extra):
    data = dict(
        title=title,
        required_skills="Python, Django, SQL",
        qualification="B.Tech",
        experience=1,
        location="Chennai"
    )
    data.update(extra)
    return Job.objects.create(company=company, **data)


def make_seeker(username="seeker"):
    user = User.objects.create_user(
        username=username,
        password=STRONG_PASSWORD
    )
    UserProfile.objects.create(
        user=user,
        name=username.title(),
        skills="Python, Django, SQL",
        qualification="B.Tech",
        experience=1,
        preferred_role="Python Developer"
    )
    return user


COMPANY_REGISTRATION = {
    "company_name": "Acme Technologies",
    "username": "acme",
    "email": "hr@acme.com",
    "location": "Chennai",
    "password1": STRONG_PASSWORD,
    "password2": STRONG_PASSWORD,
}


# =====================================================================
# COMPANY REGISTRATION + ADMIN APPROVAL
# =====================================================================

class CompanyRegistrationTests(TestCase):

    def test_registration_page_loads(self):
        response = self.client.get(reverse('company_register'))
        self.assertEqual(response.status_code, 200)

    def test_home_page_links_to_company_registration(self):
        response = self.client.get(reverse('home'))
        self.assertContains(response, reverse('company_register'))

    def test_registration_creates_pending_company(self):
        response = self.client.post(
            reverse('company_register'),
            COMPANY_REGISTRATION
        )

        self.assertRedirects(response, reverse('company_login'))

        company = Company.objects.get(user__username="acme")
        self.assertEqual(company.status, Company.STATUS_PENDING)
        self.assertFalse(company.is_approved)
        self.assertEqual(company.email, "hr@acme.com")

    def test_duplicate_email_rejected(self):
        make_company("existing")
        data = dict(COMPANY_REGISTRATION, email="EXISTING@example.com")

        response = self.client.post(reverse('company_register'), data)

        self.assertEqual(response.status_code, 200)
        self.assertEqual(Company.objects.count(), 1)

    def test_duplicate_company_name_rejected(self):
        make_company("existing", name="Acme Technologies")

        response = self.client.post(
            reverse('company_register'),
            COMPANY_REGISTRATION
        )

        self.assertEqual(response.status_code, 200)
        self.assertEqual(Company.objects.count(), 1)

    def test_password_mismatch_rejected(self):
        data = dict(COMPANY_REGISTRATION, password2="different-Pass-999")

        response = self.client.post(reverse('company_register'), data)

        self.assertEqual(response.status_code, 200)
        self.assertEqual(Company.objects.count(), 0)
        self.assertFalse(User.objects.filter(username="acme").exists())


class CompanyLoginTests(TestCase):

    def test_company_can_login(self):
        make_company("acme")

        response = self.client.post(reverse('company_login'), {
            "username": "acme",
            "password": STRONG_PASSWORD
        })

        self.assertRedirects(response, reverse('company_dashboard'))

    def test_wrong_password_rejected(self):
        make_company("acme")

        response = self.client.post(reverse('company_login'), {
            "username": "acme",
            "password": "wrong"
        })

        self.assertEqual(response.status_code, 200)
        self.assertNotIn('_auth_user_id', self.client.session)

    def test_job_seeker_cannot_use_company_login(self):
        make_seeker("seeker")

        response = self.client.post(reverse('company_login'), {
            "username": "seeker",
            "password": STRONG_PASSWORD
        })

        self.assertEqual(response.status_code, 200)
        self.assertNotIn('_auth_user_id', self.client.session)

    def test_dashboard_requires_login(self):
        response = self.client.get(reverse('company_dashboard'))
        self.assertEqual(response.status_code, 302)

    def test_job_seeker_cannot_open_dashboard(self):
        seeker = make_seeker("seeker")
        self.client.force_login(seeker)

        response = self.client.get(reverse('company_dashboard'))

        self.assertRedirects(
            response,
            reverse('home'),
            fetch_redirect_response=False
        )


class AdminApprovalTests(TestCase):

    def setUp(self):
        self.admin = User.objects.create_superuser(
            "admin", "admin@example.com", STRONG_PASSWORD
        )
        self.company = make_company(
            "acme", status=Company.STATUS_PENDING
        )
        self.client.force_login(self.admin)

    def _run_action(self, action):
        return self.client.post(
            reverse('admin:jobapp_company_changelist'),
            {
                'action': action,
                '_selected_action': [self.company.pk],
            },
            follow=True
        )

    def test_admin_can_approve_company_and_email_is_sent(self):
        self._run_action('approve_companies')

        self.company.refresh_from_db()
        self.assertEqual(self.company.status, Company.STATUS_APPROVED)
        self.assertIsNotNone(self.company.reviewed_at)
        self.assertEqual(len(mail.outbox), 1)
        self.assertEqual(mail.outbox[0].to, [self.company.email])

    def test_admin_can_reject_company(self):
        self._run_action('reject_companies')

        self.company.refresh_from_db()
        self.assertEqual(self.company.status, Company.STATUS_REJECTED)


class CompanyJobPermissionTests(TestCase):

    def setUp(self):
        self.pending = make_company("pending_co", Company.STATUS_PENDING)
        self.approved = make_company("approved_co", Company.STATUS_APPROVED)
        self.other = make_company("other_co", Company.STATUS_APPROVED)

    def test_pending_company_dashboard_shows_approval_notice(self):
        self.client.force_login(self.pending.user)

        response = self.client.get(reverse('company_dashboard'))

        self.assertEqual(response.status_code, 200)
        self.assertContains(response, "awaiting admin approval")

    def test_pending_company_cannot_post_job(self):
        self.client.force_login(self.pending.user)

        get_response = self.client.get(reverse('company_post_job'))
        self.assertRedirects(
            get_response,
            reverse('company_dashboard'),
            fetch_redirect_response=False
        )

        self.client.post(reverse('company_post_job'), JOB_PAYLOAD)
        self.assertEqual(Job.objects.count(), 0)

    def test_rejected_company_cannot_post_job(self):
        company = make_company("rejected_co", Company.STATUS_REJECTED)
        self.client.force_login(company.user)

        self.client.post(reverse('company_post_job'), JOB_PAYLOAD)

        self.assertEqual(Job.objects.count(), 0)

    def test_approved_company_can_post_job(self):
        self.client.force_login(self.approved.user)

        response = self.client.post(
            reverse('company_post_job'),
            JOB_PAYLOAD
        )

        self.assertRedirects(response, reverse('company_dashboard'))

        job = Job.objects.get()
        self.assertEqual(job.company, self.approved)
        self.assertEqual(job.title, "Django Developer")

    def test_invalid_job_is_rejected(self):
        self.client.force_login(self.approved.user)

        response = self.client.post(
            reverse('company_post_job'),
            dict(JOB_PAYLOAD, experience=-3)
        )

        self.assertEqual(response.status_code, 200)
        self.assertEqual(Job.objects.count(), 0)

    def test_skills_are_normalised(self):
        self.client.force_login(self.approved.user)

        self.client.post(
            reverse('company_post_job'),
            dict(JOB_PAYLOAD, required_skills="Python,  Django ,python, SQL")
        )

        self.assertEqual(
            Job.objects.get().required_skills,
            "Python, Django, SQL"
        )

    def test_approved_company_can_edit_own_job(self):
        job = make_job(self.approved)
        self.client.force_login(self.approved.user)

        response = self.client.post(
            reverse('company_edit_job', args=[job.id]),
            dict(JOB_PAYLOAD, title="Senior Django Developer", experience=3)
        )

        self.assertRedirects(response, reverse('company_dashboard'))

        job.refresh_from_db()
        self.assertEqual(job.title, "Senior Django Developer")
        self.assertEqual(job.experience, 3)

    def test_company_cannot_edit_another_companys_job(self):
        job = make_job(self.other)
        self.client.force_login(self.approved.user)

        response = self.client.post(
            reverse('company_edit_job', args=[job.id]),
            dict(JOB_PAYLOAD, title="Hacked")
        )

        self.assertEqual(response.status_code, 404)
        job.refresh_from_db()
        self.assertNotEqual(job.title, "Hacked")

    def test_delete_requires_post(self):
        job = make_job(self.approved)
        self.client.force_login(self.approved.user)

        response = self.client.get(
            reverse('company_delete_job', args=[job.id])
        )

        self.assertEqual(response.status_code, 405)
        self.assertTrue(Job.objects.filter(id=job.id).exists())

    def test_approved_company_can_delete_own_job(self):
        job = make_job(self.approved)
        self.client.force_login(self.approved.user)

        self.client.post(reverse('company_delete_job', args=[job.id]))

        self.assertFalse(Job.objects.filter(id=job.id).exists())

    def test_company_cannot_delete_another_companys_job(self):
        job = make_job(self.other)
        self.client.force_login(self.approved.user)

        response = self.client.post(
            reverse('company_delete_job', args=[job.id])
        )

        self.assertEqual(response.status_code, 404)
        self.assertTrue(Job.objects.filter(id=job.id).exists())

    def test_revoked_company_cannot_edit_or_delete(self):
        job = make_job(self.approved)
        self.approved.status = Company.STATUS_REJECTED
        self.approved.save()
        self.client.force_login(self.approved.user)

        self.client.post(
            reverse('company_edit_job', args=[job.id]),
            dict(JOB_PAYLOAD, title="Changed")
        )
        self.client.post(reverse('company_delete_job', args=[job.id]))

        job.refresh_from_db()
        self.assertEqual(job.title, "Python Developer")


class JobVisibilityTests(TestCase):

    def test_jobs_of_unapproved_companies_are_hidden(self):
        approved = make_company("approved_co", Company.STATUS_APPROVED)
        pending = make_company("pending_co", Company.STATUS_PENDING)
        make_job(approved, title="Visible Job")
        hidden = make_job(pending, title="Hidden Job")

        home = self.client.get(reverse('home'))
        titles = [job.title for job in home.context['latest_jobs']]
        self.assertIn("Visible Job", titles)
        self.assertNotIn("Hidden Job", titles)

        seeker = make_seeker("seeker")
        self.client.force_login(seeker)

        recommended = self.client.get(reverse('recommend_jobs'))
        titles = [job.title for job in recommended.context['recommended_jobs']]
        self.assertIn("Visible Job", titles)
        self.assertNotIn("Hidden Job", titles)

        self.client.post(reverse('apply_job', args=[hidden.id]))
        self.assertEqual(Application.objects.count(), 0)


# =====================================================================
# APPLICATION WORKFLOW (seeker <-> company)
# =====================================================================

class ApplicationWorkflowTests(TestCase):

    def setUp(self):
        self.company = make_company("acme")
        self.job = make_job(self.company)
        self.seeker = make_seeker("seeker")

    def test_company_sees_applicants_with_match_score(self):
        Application.objects.create(user=self.seeker, job=self.job)
        self.client.force_login(self.company.user)

        response = self.client.get(
            reverse('company_job_applicants', args=[self.job.id])
        )

        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.context['rows'][0]['match'], 100)

    def test_company_can_update_application_status(self):
        application = Application.objects.create(
            user=self.seeker, job=self.job
        )
        self.client.force_login(self.company.user)

        self.client.post(
            reverse('company_update_application', args=[application.id]),
            {"status": "Accepted"}
        )

        application.refresh_from_db()
        self.assertEqual(application.status, "Accepted")

    def test_invalid_status_is_ignored(self):
        application = Application.objects.create(
            user=self.seeker, job=self.job
        )
        self.client.force_login(self.company.user)

        self.client.post(
            reverse('company_update_application', args=[application.id]),
            {"status": "Hired-Instantly"}
        )

        application.refresh_from_db()
        self.assertEqual(application.status, "Pending")

    def test_other_company_cannot_see_or_update_applicants(self):
        other = make_company("other_co")
        application = Application.objects.create(
            user=self.seeker, job=self.job
        )
        self.client.force_login(other.user)

        view_response = self.client.get(
            reverse('company_job_applicants', args=[self.job.id])
        )
        update_response = self.client.post(
            reverse('company_update_application', args=[application.id]),
            {"status": "Accepted"}
        )

        self.assertEqual(view_response.status_code, 404)
        self.assertEqual(update_response.status_code, 404)

        application.refresh_from_db()
        self.assertEqual(application.status, "Pending")

    def test_company_account_cannot_apply_for_jobs(self):
        other = make_company("other_co")
        self.client.force_login(other.user)

        self.client.post(reverse('apply_job', args=[self.job.id]))

        self.assertEqual(Application.objects.count(), 0)


# =====================================================================
# REST API - TOKEN AUTHENTICATION + CRUD
# =====================================================================

class JobApiTests(TestCase):

    def setUp(self):
        cache.clear()  # reset throttling counters between tests

        self.company = make_company("acme")
        self.pending = make_company("pending_co", Company.STATUS_PENDING)
        self.other = make_company("other_co")
        self.seeker = make_seeker("seeker")

        self.api = APIClient()

    def _auth(self, user):
        token, _ = Token.objects.get_or_create(user=user)
        self.api.credentials(HTTP_AUTHORIZATION=f"Token {token.key}")

    # ---- token login / logout ----

    def test_login_returns_token_and_role(self):
        response = self.api.post(reverse('login_api'), {
            "username": "acme",
            "password": STRONG_PASSWORD
        }, format='json')

        self.assertEqual(response.status_code, 200)
        self.assertIn('token', response.data)
        self.assertEqual(response.data['role'], 'company')
        self.assertEqual(response.data['company_status'], 'approved')

    def test_login_with_wrong_password_fails(self):
        response = self.api.post(reverse('login_api'), {
            "username": "acme",
            "password": "nope"
        }, format='json')

        self.assertEqual(response.status_code, 400)

    def test_login_requires_credentials(self):
        response = self.api.post(reverse('login_api'), {}, format='json')
        self.assertEqual(response.status_code, 400)

    def test_logout_revokes_token(self):
        self._auth(self.company.user)

        response = self.api.post(reverse('logout_api'))
        self.assertEqual(response.status_code, 200)

        again = self.api.get(reverse('job_list_api'))
        self.assertEqual(again.status_code, 401)

    # ---- GET ----

    def test_requires_token(self):
        self.assertEqual(
            self.api.get(reverse('job_list_api')).status_code, 401
        )

    def test_invalid_token_rejected(self):
        self.api.credentials(HTTP_AUTHORIZATION="Token not-a-real-token")

        self.assertEqual(
            self.api.get(reverse('job_list_api')).status_code, 401
        )

    def test_get_list_and_detail(self):
        job = make_job(self.company)
        self._auth(self.seeker)

        listing = self.api.get(reverse('job_list_api'))
        self.assertEqual(listing.status_code, 200)
        self.assertEqual(len(listing.data), 1)

        detail = self.api.get(reverse('job_detail_api', args=[job.id]))
        self.assertEqual(detail.status_code, 200)
        self.assertEqual(detail.data['title'], job.title)
        self.assertEqual(detail.data['company_name'], self.company.company_name)

    def test_list_search_filter(self):
        make_job(self.company, title="Python Developer")
        make_job(self.company, title="Java Developer", required_skills="Java")
        self._auth(self.seeker)

        response = self.api.get(reverse('job_list_api'), {"search": "java"})

        self.assertEqual(len(response.data), 1)
        self.assertEqual(response.data[0]['title'], "Java Developer")

    def test_hidden_jobs_not_in_api_list_for_others(self):
        make_job(self.pending, title="Hidden Job")
        self._auth(self.seeker)

        response = self.api.get(reverse('job_list_api'))

        self.assertEqual(len(response.data), 0)

    # ---- POST ----

    def test_approved_company_can_create_job(self):
        self._auth(self.company.user)

        response = self.api.post(
            reverse('job_list_api'), JOB_PAYLOAD, format='json'
        )

        self.assertEqual(response.status_code, 201)
        self.assertEqual(response.data['company'], self.company.id)
        self.assertEqual(Job.objects.count(), 1)

    def test_legacy_create_route_still_works(self):
        self._auth(self.company.user)

        response = self.api.post(
            reverse('create_job_api'), JOB_PAYLOAD, format='json'
        )

        self.assertEqual(response.status_code, 201)

    def test_pending_company_cannot_create_job(self):
        self._auth(self.pending.user)

        response = self.api.post(
            reverse('job_list_api'), JOB_PAYLOAD, format='json'
        )

        self.assertEqual(response.status_code, 403)
        self.assertEqual(Job.objects.count(), 0)

    def test_job_seeker_cannot_create_job(self):
        self._auth(self.seeker)

        response = self.api.post(
            reverse('job_list_api'), JOB_PAYLOAD, format='json'
        )

        self.assertEqual(response.status_code, 403)

    def test_create_validates_input(self):
        self._auth(self.company.user)

        response = self.api.post(
            reverse('job_list_api'),
            dict(JOB_PAYLOAD, experience=-1, required_skills=" , "),
            format='json'
        )

        self.assertEqual(response.status_code, 400)
        self.assertIn('experience', response.data)
        self.assertIn('required_skills', response.data)

    # ---- PUT / PATCH / DELETE ----

    def test_put_updates_whole_job(self):
        job = make_job(self.company)
        self._auth(self.company.user)

        response = self.api.put(
            reverse('job_detail_api', args=[job.id]),
            dict(JOB_PAYLOAD, title="Updated Title", experience=4),
            format='json'
        )

        self.assertEqual(response.status_code, 200)
        job.refresh_from_db()
        self.assertEqual(job.title, "Updated Title")
        self.assertEqual(job.experience, 4)

    def test_put_requires_all_fields(self):
        job = make_job(self.company)
        self._auth(self.company.user)

        response = self.api.put(
            reverse('job_detail_api', args=[job.id]),
            {"title": "Only title"},
            format='json'
        )

        self.assertEqual(response.status_code, 400)

    def test_patch_updates_only_given_fields(self):
        job = make_job(self.company)
        self._auth(self.company.user)

        response = self.api.patch(
            reverse('job_detail_api', args=[job.id]),
            {"location": "Bengaluru"},
            format='json'
        )

        self.assertEqual(response.status_code, 200)
        job.refresh_from_db()
        self.assertEqual(job.location, "Bengaluru")
        self.assertEqual(job.title, "Python Developer")

    def test_delete_removes_job(self):
        job = make_job(self.company)
        self._auth(self.company.user)

        response = self.api.delete(
            reverse('job_detail_api', args=[job.id])
        )

        self.assertEqual(response.status_code, 200)
        self.assertFalse(Job.objects.filter(id=job.id).exists())

    def test_legacy_update_and_delete_routes_still_work(self):
        job = make_job(self.company)
        self._auth(self.company.user)

        put = self.api.put(
            reverse('update_job_api', args=[job.id]),
            dict(JOB_PAYLOAD, title="Via legacy PUT"),
            format='json'
        )
        patch = self.api.patch(
            reverse('partial_update_job_api', args=[job.id]),
            {"location": "Pune"},
            format='json'
        )
        delete = self.api.delete(
            reverse('delete_job_api', args=[job.id])
        )

        self.assertEqual(put.status_code, 200)
        self.assertEqual(patch.status_code, 200)
        self.assertEqual(delete.status_code, 200)

    def test_company_cannot_modify_another_companys_job(self):
        job = make_job(self.other)
        self._auth(self.company.user)
        url = reverse('job_detail_api', args=[job.id])

        self.assertEqual(
            self.api.put(url, JOB_PAYLOAD, format='json').status_code, 404
        )
        self.assertEqual(
            self.api.patch(url, {"title": "x"}, format='json').status_code, 404
        )
        self.assertEqual(self.api.delete(url).status_code, 404)
        self.assertTrue(Job.objects.filter(id=job.id).exists())

    def test_pending_company_cannot_update_or_delete(self):
        job = make_job(self.pending)
        self._auth(self.pending.user)
        url = reverse('job_detail_api', args=[job.id])

        self.assertEqual(
            self.api.patch(url, {"title": "x"}, format='json').status_code, 403
        )
        self.assertEqual(self.api.delete(url).status_code, 403)


# =====================================================================
# END-TO-END: company registration -> approval -> job -> application
# =====================================================================

class EndToEndWorkflowTest(TestCase):

    def test_full_workflow(self):

        # 1. company registers (pending)
        self.client.post(reverse('company_register'), COMPANY_REGISTRATION)
        company = Company.objects.get(user__username="acme")
        self.assertEqual(company.status, Company.STATUS_PENDING)

        # 2. company logs in but cannot post yet
        self.client.post(reverse('company_login'), {
            "username": "acme", "password": STRONG_PASSWORD
        })
        self.client.post(reverse('company_post_job'), JOB_PAYLOAD)
        self.assertEqual(Job.objects.count(), 0)
        self.client.get(reverse('logout'))

        # 3. admin approves the company
        admin = User.objects.create_superuser(
            "admin", "admin@example.com", STRONG_PASSWORD
        )
        self.client.force_login(admin)
        self.client.post(
            reverse('admin:jobapp_company_changelist'),
            {"action": "approve_companies", "_selected_action": [company.pk]}
        )
        self.client.get(reverse('logout'))

        company.refresh_from_db()
        self.assertTrue(company.is_approved)

        # 4. company logs in and posts a job
        self.client.post(reverse('company_login'), {
            "username": "acme", "password": STRONG_PASSWORD
        })
        self.client.post(reverse('company_post_job'), JOB_PAYLOAD)
        job = Job.objects.get()
        self.assertEqual(job.company, company)
        self.client.get(reverse('logout'))

        # 5. job seeker registers, logs in and builds a profile
        self.client.post(reverse('register'), {
            "username": "jameer",
            "password1": STRONG_PASSWORD,
            "password2": STRONG_PASSWORD,
        })
        self.client.post(reverse('login'), {
            "username": "jameer", "password": STRONG_PASSWORD
        })
        self.client.post(reverse('profile'), {
            "name": "Jameer",
            "skills": "Python, Django, SQL",
            "qualification": "B.Tech",
            "experience": 1,
            "preferred_role": "Python Developer",
        })

        # 6. job appears in recommendations with a 100% match, then apply
        response = self.client.get(reverse('recommend_jobs'))
        self.assertEqual(
            response.context['recommended_jobs'][0].match_percentage, 100
        )

        self.client.post(reverse('apply_job', args=[job.id]))
        application = Application.objects.get()
        self.assertEqual(application.status, "Pending")
        self.client.get(reverse('logout'))

        # 7. company reviews the applicant and accepts
        self.client.post(reverse('company_login'), {
            "username": "acme", "password": STRONG_PASSWORD
        })
        applicants = self.client.get(
            reverse('company_job_applicants', args=[job.id])
        )
        self.assertEqual(len(applicants.context['rows']), 1)

        self.client.post(
            reverse('company_update_application', args=[application.id]),
            {"status": "Accepted"}
        )
        self.client.get(reverse('logout'))

        # 8. job seeker sees the updated status
        self.client.post(reverse('login'), {
            "username": "jameer", "password": STRONG_PASSWORD
        })
        page = self.client.get(reverse('my_applications'))
        self.assertContains(page, "Accepted")
