from django.db import models
from django.db.models import Q
from django.contrib.auth.models import User
from django.utils import timezone


# USER PROFILE
class UserProfile(models.Model):

    user = models.OneToOneField(
        User,
        on_delete=models.CASCADE,
        null=True,
        blank=True
    )

    name = models.CharField(max_length=100)
    skills = models.TextField()
    qualification = models.CharField(max_length=100)
    experience = models.IntegerField()
    preferred_role = models.CharField(max_length=100)

    def __str__(self):
        return self.name


# COMPANY PROFILE
class Company(models.Model):

    STATUS_PENDING = 'pending'
    STATUS_APPROVED = 'approved'
    STATUS_REJECTED = 'rejected'

    STATUS_CHOICES = [
        (STATUS_PENDING, 'Pending approval'),
        (STATUS_APPROVED, 'Approved'),
        (STATUS_REJECTED, 'Rejected'),
    ]

    user = models.OneToOneField(
        User,
        on_delete=models.CASCADE,
        related_name='company'
    )

    company_name = models.CharField(max_length=150)
    email = models.EmailField()
    website = models.URLField(blank=True)
    description = models.TextField(blank=True)
    location = models.CharField(max_length=100)

    created_at = models.DateTimeField(auto_now_add=True)

    # Admin approval workflow: only approved companies may post/edit/delete jobs
    status = models.CharField(
        max_length=10,
        choices=STATUS_CHOICES,
        default=STATUS_PENDING,
        db_index=True
    )
    reviewed_at = models.DateTimeField(null=True, blank=True)

    @property
    def is_approved(self):
        return self.status == self.STATUS_APPROVED

    def __str__(self):
        return self.company_name


# JOB QUERYSET - hides jobs of companies that are not (or no longer) approved
class JobQuerySet(models.QuerySet):

    def visible(self):
        return self.filter(
            Q(company__isnull=True) |
            Q(company__status=Company.STATUS_APPROVED)
        )


# JOB MODEL
class Job(models.Model):

    objects = JobQuerySet.as_manager()

    company = models.ForeignKey(
        Company,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='jobs'
    )

    title = models.CharField(max_length=100)
    required_skills = models.TextField()
    qualification = models.CharField(max_length=100)
    experience = models.IntegerField()
    location = models.CharField(max_length=100)

    created_at = models.DateTimeField(default=timezone.now, db_index=True)

    def skill_list(self):
        return [
            skill.strip()
            for skill in self.required_skills.split(',')
            if skill.strip()
        ]

    def __str__(self):
        return self.title


# SAVED JOB
class SavedJob(models.Model):

    user = models.ForeignKey(
        User,
        on_delete=models.CASCADE
    )

    job = models.ForeignKey(
        Job,
        on_delete=models.CASCADE
    )

    saved_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        unique_together = ('user', 'job')

    def __str__(self):
        return f"{self.user.username} - {self.job.title}"


# JOB APPLICATION
class Application(models.Model):

    STATUS_CHOICES = [
        ('Pending', 'Pending'),
        ('Reviewed', 'Reviewed'),
        ('Accepted', 'Accepted'),
        ('Rejected', 'Rejected'),
    ]

    user = models.ForeignKey(
        User,
        on_delete=models.CASCADE
    )

    job = models.ForeignKey(
        Job,
        on_delete=models.CASCADE
    )

    applied_at = models.DateTimeField(auto_now_add=True)

    status = models.CharField(
        max_length=20,
        choices=STATUS_CHOICES,
        default='Pending'
    )

    class Meta:
        unique_together = ('user', 'job')

    def __str__(self):
        return f"{self.user.username} - {self.job.title}"

class CompanyProfile(models.Model):

    user = models.OneToOneField(
        User,
        on_delete=models.CASCADE
    )

    company_name = models.CharField(max_length=150)

    email = models.EmailField(unique=True)

    def __str__(self):
        return self.company_name