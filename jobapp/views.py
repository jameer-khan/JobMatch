from functools import wraps

from django.shortcuts import render, redirect, get_object_or_404
from django.contrib.auth.forms import UserCreationForm, AuthenticationForm
from django.contrib.auth import login, logout, authenticate
from django.contrib.auth.decorators import login_required
from django.contrib import messages
from django.core.paginator import Paginator
from django.db import transaction
from django.db.models import Count, Q
from django.urls import reverse
from django.utils.http import url_has_allowed_host_and_scheme
from django.views.decorators.http import require_POST

from rest_framework.decorators import (
    api_view,
    authentication_classes,
    permission_classes,
    throttle_classes
)
from rest_framework.authentication import TokenAuthentication
from rest_framework.permissions import IsAuthenticated, AllowAny
from rest_framework.authtoken.models import Token
from rest_framework.response import Response

from .models import Job, UserProfile, SavedJob, Application, Company

from .forms import (
    UserProfileForm,
    CompanyRegistrationForm,
    CompanyProfileForm,
    JobForm
)

from .serializers import JobSerializer
from .throttles import LoginRateThrottle


# =====================================
# HELPERS
# =====================================

def _safe_next(request, default):
    """Return a safe redirect target from ?next= / hidden 'next' field."""
    target = request.POST.get('next') or request.GET.get('next')

    if target and url_has_allowed_host_and_scheme(
        target,
        allowed_hosts={request.get_host()},
        require_https=request.is_secure()
    ):
        return target

    return reverse(default)


def _parse_skills(text):
    return set(
        skill.strip().lower()
        for skill in (text or '').split(',')
        if skill.strip()
    )


def calculate_match(user_profile, job, user_skills=None):
    """
    Match score out of 100:
    60% skills + 20% qualification + 20% experience.
    """
    if user_skills is None:
        user_skills = _parse_skills(user_profile.skills)

    job_skills = _parse_skills(job.required_skills)
    matched_skills = user_skills & job_skills

    if job_skills:
        skill_score = (len(matched_skills) / len(job_skills)) * 60
    else:
        skill_score = 0

    qualification_match = (
        user_profile.qualification.strip().lower()
        == job.qualification.strip().lower()
    )

    qualification_score = 20 if qualification_match else 0

    if job.experience == 0:
        experience_score = 20
    else:
        experience_score = min(
            user_profile.experience / job.experience,
            1
        ) * 20

    return round(skill_score + qualification_score + experience_score)


def _user_job_state(user):
    """IDs of jobs the user already applied to / saved (for card buttons)."""
    if not user.is_authenticated:
        return set(), set()

    applied_ids = set(
        Application.objects.filter(user=user).values_list('job_id', flat=True)
    )
    saved_ids = set(
        SavedJob.objects.filter(user=user).values_list('job_id', flat=True)
    )

    return applied_ids, saved_ids


def company_required(view_func):
    """Logged-in company account required (pending / rejected allowed)."""

    @login_required(login_url='company_login')
    @wraps(view_func)
    def _wrapped(request, *args, **kwargs):

        company = Company.objects.filter(user=request.user).first()

        if company is None:
            messages.error(
                request,
                "This area is only available to company accounts."
            )
            return redirect('home')

        request.company = company

        return view_func(request, *args, **kwargs)

    return _wrapped


def approved_company_required(view_func):
    """Company account that has been approved by an admin."""

    @company_required
    @wraps(view_func)
    def _wrapped(request, *args, **kwargs):

        if not request.company.is_approved:
            messages.warning(
                request,
                "Your company account must be approved by an admin "
                "before you can manage jobs."
            )
            return redirect('company_dashboard')

        return view_func(request, *args, **kwargs)

    return _wrapped


# =====================================
# HOME PAGE
# =====================================

def home(request):

    visible_jobs = Job.objects.visible()

    latest_jobs = visible_jobs.select_related(
        'company'
    ).order_by('-created_at', '-id')[:6]

    applied_ids, saved_ids = _user_job_state(request.user)

    return render(request, 'home.html', {
        'latest_jobs': latest_jobs,
        'applied_ids': applied_ids,
        'saved_ids': saved_ids,
        'stats': {
            'jobs': visible_jobs.count(),
            'companies': Company.objects.filter(
                status=Company.STATUS_APPROVED
            ).count(),
            'candidates': UserProfile.objects.count(),
        },
    })


# =====================================
# JOB RECOMMENDATION + SEARCH AND FILTER
# =====================================

@login_required(login_url='login')
def recommend_jobs(request):

    user_profile = UserProfile.objects.filter(
        user=request.user
    ).first()

    if not user_profile:
        return redirect('profile')

    user_skills = _parse_skills(user_profile.skills)

    search_query = request.GET.get('search', '').strip()
    location_filter = request.GET.get('location', '').strip()
    qualification_filter = request.GET.get('qualification', '').strip()

    jobs = Job.objects.visible().select_related('company')

    if search_query:
        jobs = jobs.filter(title__icontains=search_query)

    if location_filter:
        jobs = jobs.filter(location__icontains=location_filter)

    if qualification_filter:
        jobs = jobs.filter(qualification__icontains=qualification_filter)

    recommended_jobs = []

    for job in jobs:

        match_percentage = calculate_match(
            user_profile,
            job,
            user_skills
        )

        if match_percentage > 0:
            job.match_percentage = match_percentage
            recommended_jobs.append(job)

    recommended_jobs.sort(
        key=lambda job: job.match_percentage,
        reverse=True
    )

    paginator = Paginator(recommended_jobs, 9)
    page_obj = paginator.get_page(request.GET.get('page'))

    params = request.GET.copy()
    params.pop('page', None)

    applied_ids, saved_ids = _user_job_state(request.user)

    return render(request, 'home.html', {
        'recommended_mode': True,
        'recommended_jobs': page_obj,
        'page_obj': page_obj,
        'total_matches': paginator.count,
        'querystring': params.urlencode(),
        'applied_ids': applied_ids,
        'saved_ids': saved_ids,
        'search_query': search_query,
        'location_filter': location_filter,
        'qualification_filter': qualification_filter
    })


# =====================================
# SAVE JOB
# =====================================

@login_required(login_url='login')
@require_POST
def save_job(request, job_id):

    job = get_object_or_404(Job.objects.visible(), id=job_id)

    saved_job, created = SavedJob.objects.get_or_create(
        user=request.user,
        job=job
    )

    if created:
        messages.success(request, "Job saved successfully!")
    else:
        messages.info(request, "This job is already saved.")

    return redirect(_safe_next(request, 'recommend_jobs'))


# VIEW SAVED JOBS
@login_required(login_url='login')
def saved_jobs(request):

    saved_jobs_list = SavedJob.objects.filter(
        user=request.user
    ).select_related('job', 'job__company').order_by('-saved_at')

    return render(request, 'saved_jobs.html', {
        'saved_jobs': saved_jobs_list
    })


# REMOVE SAVED JOB
@login_required(login_url='login')
@require_POST
def remove_saved_job(request, saved_job_id):

    saved_job = get_object_or_404(
        SavedJob,
        id=saved_job_id,
        user=request.user
    )

    saved_job.delete()

    messages.success(request, "Job removed from saved jobs.")

    return redirect('saved_jobs')


# =====================================
# APPLY FOR JOB
# =====================================

@login_required(login_url='login')
@require_POST
def apply_job(request, job_id):

    if Company.objects.filter(user=request.user).exists():
        messages.error(
            request,
            "Company accounts cannot apply for jobs."
        )
        return redirect('company_dashboard')

    job = get_object_or_404(Job.objects.visible(), id=job_id)

    application, created = Application.objects.get_or_create(
        user=request.user,
        job=job
    )

    if created:
        messages.success(
            request,
            "Your job application submitted successfully!"
        )
    else:
        messages.info(
            request,
            "You have already applied for this job."
        )

    return redirect('my_applications')


# VIEW MY APPLICATIONS
@login_required(login_url='login')
def my_applications(request):

    applications = Application.objects.filter(
        user=request.user
    ).select_related('job', 'job__company').order_by('-applied_at')

    return render(request, 'my_applications.html', {
        'applications': applications
    })


# =====================================
# USER REGISTRATION / LOGIN / LOGOUT
# =====================================

def register(request):

    form = UserCreationForm()

    if request.method == 'POST':
        form = UserCreationForm(request.POST)

        if form.is_valid():
            form.save()

            messages.success(
                request,
                "Account created successfully! Please log in."
            )

            return redirect('login')

    return render(request, 'register.html', {
        'form': form
    })


def user_login(request):

    form = AuthenticationForm(
        request,
        data=request.POST or None
    )

    if request.method == 'POST':
        if form.is_valid():
            user = form.get_user()
            login(request, user)

            if Company.objects.filter(user=user).exists():
                return redirect('company_dashboard')

            return redirect(_safe_next(request, 'home'))

    return render(request, 'login.html', {
        'form': form
    })


def user_logout(request):

    logout(request)

    messages.success(
        request,
        "You have successfully logged out."
    )

    return redirect('login')


# USER PROFILE
@login_required(login_url='login')
def profile(request):

    existing_profile = UserProfile.objects.filter(
        user=request.user
    ).first()

    if request.method == 'POST':

        form = UserProfileForm(
            request.POST,
            instance=existing_profile
        )

        if form.is_valid():
            user_profile = form.save(commit=False)
            user_profile.user = request.user
            user_profile.save()

            messages.success(request, "Profile saved successfully!")

            return redirect('home')

    else:
        form = UserProfileForm(
            instance=existing_profile
        )

    return render(request, 'profile.html', {
        'form': form
    })


# =====================================
# COMPANY REGISTRATION
# =====================================

def company_register(request):

    if request.method == 'POST':

        form = CompanyRegistrationForm(request.POST)

        if form.is_valid():

            # user + company are created together or not at all
            with transaction.atomic():

                user = form.save()

                Company.objects.create(
                    user=user,
                    company_name=form.cleaned_data['company_name'],
                    email=user.email,
                    location=form.cleaned_data['location']
                )

            messages.success(
                request,
                "Company registered successfully! Your account is "
                "waiting for admin approval. You can log in now, but "
                "you can post jobs only after approval."
            )

            return redirect('company_login')

    else:
        form = CompanyRegistrationForm()

    return render(request, 'company_register.html', {
        'form': form
    })


# =====================================
# COMPANY LOGIN
# =====================================

def company_login(request):

    if (
        request.user.is_authenticated
        and Company.objects.filter(user=request.user).exists()
    ):
        return redirect('company_dashboard')

    if request.method == 'POST':

        username = request.POST.get('username')
        password = request.POST.get('password')

        user = authenticate(
            request,
            username=username,
            password=password
        )

        if user is not None:

            company = Company.objects.filter(
                user=user
            ).first()

            if company:

                login(request, user)

                return redirect('company_dashboard')

            messages.error(
                request,
                "This account is not a company account."
            )

        else:
            messages.error(
                request,
                "Invalid username or password."
            )

    return render(request, 'company_login.html')


# =====================================
# COMPANY DASHBOARD
# =====================================

@company_required
def company_dashboard(request):

    company = request.company

    company_jobs = list(
        Job.objects.filter(
            company=company
        ).annotate(
            applicant_count=Count('application')
        ).order_by('-id')
    )

    return render(request, 'company_dashboard.html', {
        'company': company,
        'company_jobs': company_jobs,
        'total_jobs': len(company_jobs),
        'total_applicants': sum(
            job.applicant_count for job in company_jobs
        ),
        'pending_reviews': Application.objects.filter(
            job__company=company,
            status='Pending'
        ).count(),
    })


# =====================================
# COMPANY PROFILE
# =====================================

@company_required
def company_profile(request):

    company = request.company

    if request.method == 'POST':

        form = CompanyProfileForm(
            request.POST,
            instance=company
        )

        if form.is_valid():
            form.save()

            messages.success(
                request,
                "Company profile updated successfully!"
            )

            return redirect('company_dashboard')

    else:
        form = CompanyProfileForm(
            instance=company
        )

    return render(request, 'company_profile.html', {
        'form': form,
        'company': company
    })


# =====================================
# COMPANY JOB POSTING (APPROVED COMPANIES ONLY)
# =====================================

@approved_company_required
def company_post_job(request):

    if request.method == 'POST':

        form = JobForm(request.POST)

        if form.is_valid():
            job = form.save(commit=False)
            job.company = request.company
            job.save()

            messages.success(
                request,
                "Job posted successfully!"
            )

            return redirect('company_dashboard')

    else:
        form = JobForm()

    return render(request, 'company_post_job.html', {
        'form': form
    })


# =====================================
# EDIT COMPANY JOB (APPROVED COMPANIES ONLY)
# =====================================

@approved_company_required
def company_edit_job(request, job_id):

    job = get_object_or_404(
        Job,
        id=job_id,
        company=request.company
    )

    if request.method == 'POST':

        form = JobForm(request.POST, instance=job)

        if form.is_valid():
            form.save()

            messages.success(
                request,
                "Job updated successfully!"
            )

            return redirect('company_dashboard')

    else:
        form = JobForm(instance=job)

    return render(request, 'company_edit_job.html', {
        'form': form,
        'job': job
    })


# =====================================
# DELETE COMPANY JOB (APPROVED COMPANIES ONLY)
# =====================================

@approved_company_required
@require_POST
def company_delete_job(request, job_id):

    job = get_object_or_404(
        Job,
        id=job_id,
        company=request.company
    )

    job.delete()

    messages.success(
        request,
        "Job deleted successfully!"
    )

    return redirect('company_dashboard')


# =====================================
# COMPANY: VIEW APPLICANTS + UPDATE STATUS
# =====================================

@company_required
def company_job_applicants(request, job_id):

    job = get_object_or_404(
        Job,
        id=job_id,
        company=request.company
    )

    applications = Application.objects.filter(
        job=job
    ).select_related(
        'user',
        'user__userprofile'
    ).order_by('-applied_at')

    rows = []

    for application in applications:

        applicant_profile = getattr(
            application.user,
            'userprofile',
            None
        )

        rows.append({
            'application': application,
            'profile': applicant_profile,
            'match': (
                calculate_match(applicant_profile, job)
                if applicant_profile else None
            ),
        })

    # best matches first, applicants without a profile last
    rows.sort(
        key=lambda row: (row['match'] is None, -(row['match'] or 0))
    )

    return render(request, 'company_applicants.html', {
        'job': job,
        'rows': rows,
        'status_choices': Application.STATUS_CHOICES,
    })


@company_required
@require_POST
def company_update_application(request, application_id):

    application = get_object_or_404(
        Application.objects.select_related('job'),
        id=application_id,
        job__company=request.company
    )

    new_status = request.POST.get('status')

    valid_statuses = {
        value for value, label in Application.STATUS_CHOICES
    }

    if new_status in valid_statuses:
        application.status = new_status
        application.save(update_fields=['status'])

        messages.success(
            request,
            f"Application marked as {new_status}."
        )
    else:
        messages.error(request, "Invalid application status.")

    return redirect(
        'company_job_applicants',
        job_id=application.job_id
    )


# =====================================
# REST API HELPERS
# =====================================

def _api_company_for_write(request):
    """
    Returns (company, None) for an approved company, otherwise
    (None, <403 Response>).
    """
    company = Company.objects.filter(user=request.user).first()

    if company is None:
        return None, Response(
            {"error": "Company account required."},
            status=403
        )

    if not company.is_approved:
        return None, Response(
            {
                "error": "Your company account is awaiting admin approval.",
                "status": company.status
            },
            status=403
        )

    return company, None


def _api_visible_jobs(user):
    """Public jobs plus the user's own jobs."""
    return Job.objects.filter(
        Q(company__isnull=True) |
        Q(company__status=Company.STATUS_APPROVED) |
        Q(company__user=user)
    ).select_related('company')


def _api_create_job(request):

    company, error = _api_company_for_write(request)

    if error:
        return error

    serializer = JobSerializer(data=request.data)

    if serializer.is_valid():
        serializer.save(company=company)

        return Response(
            serializer.data,
            status=201
        )

    return Response(serializer.errors, status=400)


def _api_update_job(request, id, partial):

    company, error = _api_company_for_write(request)

    if error:
        return error

    job = get_object_or_404(
        Job,
        id=id,
        company=company
    )

    serializer = JobSerializer(
        job,
        data=request.data,
        partial=partial
    )

    if serializer.is_valid():
        serializer.save(company=company)

        return Response(serializer.data)

    return Response(serializer.errors, status=400)


def _api_delete_job(request, id):

    company, error = _api_company_for_write(request)

    if error:
        return error

    job = get_object_or_404(
        Job,
        id=id,
        company=company
    )

    job.delete()

    return Response({
        "message": "Job deleted successfully"
    })


# =====================================
# PROTECTED REST API (TOKEN AUTHENTICATION)
# =====================================

# GET  /api/jobs/   -> list (supports ?search= ?location= ?qualification=)
# POST /api/jobs/   -> create (approved company only)
@api_view(['GET', 'POST'])
@authentication_classes([TokenAuthentication])
@permission_classes([IsAuthenticated])
def job_list_api(request):

    if request.method == 'POST':
        return _api_create_job(request)

    jobs = _api_visible_jobs(request.user).order_by('-created_at', '-id')

    search = request.query_params.get('search', '').strip()
    location = request.query_params.get('location', '').strip()
    qualification = request.query_params.get('qualification', '').strip()

    if search:
        jobs = jobs.filter(
            Q(title__icontains=search) |
            Q(required_skills__icontains=search)
        )

    if location:
        jobs = jobs.filter(location__icontains=location)

    if qualification:
        jobs = jobs.filter(qualification__icontains=qualification)

    serializer = JobSerializer(jobs, many=True)

    return Response(serializer.data)


# GET / PUT / PATCH / DELETE  /api/jobs/<id>/
@api_view(['GET', 'PUT', 'PATCH', 'DELETE'])
@authentication_classes([TokenAuthentication])
@permission_classes([IsAuthenticated])
def job_detail_api(request, id):

    if request.method == 'GET':
        job = get_object_or_404(_api_visible_jobs(request.user), id=id)

        return Response(JobSerializer(job).data)

    if request.method == 'DELETE':
        return _api_delete_job(request, id)

    return _api_update_job(
        request,
        id,
        partial=(request.method == 'PATCH')
    )


# ---- Original single-purpose endpoints (kept for backward compatibility) ----

# CREATE JOB - COMPANY ONLY
@api_view(['POST'])
@authentication_classes([TokenAuthentication])
@permission_classes([IsAuthenticated])
def create_job_api(request):
    return _api_create_job(request)


# UPDATE JOB - OWNER COMPANY ONLY
@api_view(['PUT'])
@authentication_classes([TokenAuthentication])
@permission_classes([IsAuthenticated])
def update_job_api(request, id):
    return _api_update_job(request, id, partial=False)


# PARTIAL UPDATE - OWNER COMPANY ONLY
@api_view(['PATCH'])
@authentication_classes([TokenAuthentication])
@permission_classes([IsAuthenticated])
def partial_update_job_api(request, id):
    return _api_update_job(request, id, partial=True)


# DELETE JOB - OWNER COMPANY ONLY
@api_view(['DELETE'])
@authentication_classes([TokenAuthentication])
@permission_classes([IsAuthenticated])
def delete_job_api(request, id):
    return _api_delete_job(request, id)


# =====================================
# TOKEN LOGIN / LOGOUT API
# =====================================

@api_view(['POST'])
@authentication_classes([])
@permission_classes([AllowAny])
@throttle_classes([LoginRateThrottle])
def login_api(request):

    username = request.data.get('username')
    password = request.data.get('password')

    if not username or not password:
        return Response({
            'error': 'Username and password are required'
        }, status=400)

    user = authenticate(
        username=username,
        password=password
    )

    if user is not None:

        token, created = Token.objects.get_or_create(
            user=user
        )

        company = Company.objects.filter(user=user).first()

        return Response({
            'message': 'Login successful',
            'token': token.key,
            'role': 'company' if company else 'job_seeker',
            'company_status': company.status if company else None
        })

    return Response({
        'error': 'Invalid username or password'
    }, status=400)


# POST /api/logout/  -> revokes the caller's token
@api_view(['POST'])
@authentication_classes([TokenAuthentication])
@permission_classes([IsAuthenticated])
def logout_api(request):

    Token.objects.filter(user=request.user).delete()

    return Response({'message': 'Logged out. Token revoked.'})
