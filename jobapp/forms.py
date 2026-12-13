from django import forms
from django.contrib.auth.forms import UserCreationForm
from django.contrib.auth.models import User

from .models import UserProfile, Company, Job
from .validators import (
    normalize_skills,
    validate_experience,
    MAX_EXPERIENCE_YEARS
)


# USER PROFILE FORM
class UserProfileForm(forms.ModelForm):

    class Meta:
        model = UserProfile
        fields = [
            'name',
            'skills',
            'qualification',
            'experience',
            'preferred_role'
        ]
        widgets = {
            'skills': forms.Textarea(attrs={
                'rows': 3,
                'placeholder': 'Python, Django, SQL, HTML'
            }),
        }
        help_texts = {
            'skills': 'Separate skills with commas - they are used to match you with jobs.',
        }

    def clean_skills(self):
        return normalize_skills(self.cleaned_data['skills'])

    def clean_experience(self):
        return validate_experience(self.cleaned_data['experience'])


# COMPANY REGISTRATION FORM
class CompanyRegistrationForm(UserCreationForm):

    company_name = forms.CharField(max_length=150)
    email = forms.EmailField()
    location = forms.CharField(max_length=100)

    field_order = [
        'company_name',
        'username',
        'email',
        'location',
        'password1',
        'password2',
    ]

    class Meta:
        model = User
        fields = [
            'username',
            'email',
            'password1',
            'password2'
        ]

    def clean_email(self):
        email = self.cleaned_data['email'].strip().lower()

        if User.objects.filter(email__iexact=email).exists():
            raise forms.ValidationError(
                "An account with this email already exists."
            )

        return email

    def clean_company_name(self):
        company_name = ' '.join(
            self.cleaned_data['company_name'].split()
        )

        if Company.objects.filter(
            company_name__iexact=company_name
        ).exists():
            raise forms.ValidationError(
                "A company with this name is already registered."
            )

        return company_name


# COMPANY PROFILE FORM
class CompanyProfileForm(forms.ModelForm):

    class Meta:
        model = Company
        fields = [
            'company_name',
            'email',
            'website',
            'description',
            'location'
        ]
        widgets = {
            'description': forms.Textarea(attrs={'rows': 4}),
            'website': forms.URLInput(attrs={
                'placeholder': 'https://www.example.com'
            }),
        }


# JOB FORM (used by company post / edit pages)
class JobForm(forms.ModelForm):

    experience = forms.IntegerField(
        min_value=0,
        max_value=MAX_EXPERIENCE_YEARS,
        label='Experience required (years)'
    )

    class Meta:
        model = Job
        fields = [
            'title',
            'required_skills',
            'qualification',
            'experience',
            'location'
        ]
        widgets = {
            'title': forms.TextInput(attrs={
                'placeholder': 'e.g. Python Developer'
            }),
            'required_skills': forms.Textarea(attrs={
                'rows': 3,
                'placeholder': 'Python, Django, SQL, REST API'
            }),
            'qualification': forms.TextInput(attrs={
                'placeholder': 'e.g. B.Tech'
            }),
            'location': forms.TextInput(attrs={
                'placeholder': 'e.g. Chennai'
            }),
        }
        help_texts = {
            'required_skills': 'Separate skills with commas.',
        }

    def clean_required_skills(self):
        return normalize_skills(self.cleaned_data['required_skills'])
