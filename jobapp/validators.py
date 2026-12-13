"""Shared validation helpers used by both the web forms and the REST API."""

from django.core.exceptions import ValidationError

MAX_EXPERIENCE_YEARS = 50


def normalize_skills(value):
    """
    Turn "Python,  django ,Python\nSQL" into "Python, django, SQL".

    The recommendation engine splits skills on commas and compares them
    case-insensitively, so we store a clean, de-duplicated, comma-separated list.
    """
    seen = set()
    cleaned = []

    for raw in (value or '').replace('\n', ',').split(','):
        skill = ' '.join(raw.split())
        if skill and skill.lower() not in seen:
            seen.add(skill.lower())
            cleaned.append(skill)

    if not cleaned:
        raise ValidationError(
            "Enter at least one skill, separated by commas."
        )

    return ', '.join(cleaned)


def validate_experience(value):
    if value is None:
        return value

    if value < 0:
        raise ValidationError("Experience cannot be negative.")

    if value > MAX_EXPERIENCE_YEARS:
        raise ValidationError(
            f"Experience cannot be more than {MAX_EXPERIENCE_YEARS} years."
        )

    return value
