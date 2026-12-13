from django.conf import settings
from django.contrib import admin, messages
from django.core.mail import send_mail
from django.db.models import Count
from django.utils import timezone

from .models import UserProfile, Job, SavedJob, Application, Company


@admin.register(Company)
class CompanyAdmin(admin.ModelAdmin):
    list_display = (
        'id',
        'company_name',
        'email',
        'location',
        'status',
        'job_count',
        'created_at',
        'reviewed_at'
    )
    list_filter = ('status', 'location')
    search_fields = ('company_name', 'email', 'location', 'user__username')
    readonly_fields = ('created_at', 'reviewed_at')
    actions = [
        'approve_companies',
        'reject_companies',
        'mark_pending'
    ]

    def get_queryset(self, request):
        return super().get_queryset(request).annotate(
            _job_count=Count('jobs')
        )

    @admin.display(description='Jobs', ordering='_job_count')
    def job_count(self, obj):
        return obj._job_count

    def _set_status(self, request, queryset, status, label):

        # plain queryset: the admin queryset carries a Count() annotation
        selected_ids = list(queryset.values_list('pk', flat=True))

        updated = Company.objects.filter(
            pk__in=selected_ids
        ).exclude(status=status).update(
            status=status,
            reviewed_at=timezone.now()
        )

        self.message_user(
            request,
            f"{updated} company account(s) marked as {label}.",
            messages.SUCCESS
        )

    @admin.action(description="Approve selected companies")
    def approve_companies(self, request, queryset):

        to_notify = list(
            queryset.exclude(status=Company.STATUS_APPROVED)
        )

        self._set_status(
            request,
            queryset,
            Company.STATUS_APPROVED,
            'approved'
        )

        for company in to_notify:
            send_mail(
                subject="Your JobMatch company account is approved",
                message=(
                    f"Hello {company.company_name},\n\n"
                    "Your company account has been approved. "
                    "You can now log in and post jobs on JobMatch.\n"
                ),
                from_email=getattr(
                    settings,
                    'DEFAULT_FROM_EMAIL',
                    None
                ),
                recipient_list=[company.email],
                fail_silently=True
            )

    @admin.action(description="Reject selected companies")
    def reject_companies(self, request, queryset):
        self._set_status(
            request,
            queryset,
            Company.STATUS_REJECTED,
            'rejected'
        )

    @admin.action(description="Move selected companies back to pending")
    def mark_pending(self, request, queryset):
        self._set_status(
            request,
            queryset,
            Company.STATUS_PENDING,
            'pending'
        )


@admin.register(Job)
class JobAdmin(admin.ModelAdmin):
    list_display = (
        'id',
        'title',
        'company',
        'location',
        'experience',
        'created_at'
    )
    list_filter = ('location', 'company')
    list_select_related = ('company',)
    search_fields = ('title', 'required_skills', 'location')


@admin.register(UserProfile)
class UserProfileAdmin(admin.ModelAdmin):
    list_display = ('id', 'name', 'qualification', 'experience', 'preferred_role')
    search_fields = ('name', 'preferred_role')


@admin.register(Application)
class ApplicationAdmin(admin.ModelAdmin):
    list_display = ('id', 'user', 'job', 'status', 'applied_at')
    list_editable = ('status',)
    list_filter = ('status',)
    list_select_related = ('user', 'job')


@admin.register(SavedJob)
class SavedJobAdmin(admin.ModelAdmin):
    list_display = ('id', 'user', 'job')
    list_select_related = ('user', 'job')
