from rest_framework import serializers
from .models import Job
from .validators import normalize_skills, validate_experience


class JobSerializer(serializers.ModelSerializer):

    company_name = serializers.CharField(
        source='company.company_name',
        read_only=True,
        allow_null=True
    )

    class Meta:
        model = Job

        fields = [
            'id',
            'company',
            'company_name',
            'title',
            'required_skills',
            'qualification',
            'experience',
            'location',
            'created_at'
        ]

        read_only_fields = ['id', 'company', 'created_at']

    def validate_title(self, value):
        value = value.strip()

        if not value:
            raise serializers.ValidationError("Title cannot be blank.")

        return value

    def validate_required_skills(self, value):
        return normalize_skills(value)

    def validate_experience(self, value):
        return validate_experience(value)
