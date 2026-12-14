from django import forms

from .models import PersonalProject, TeamProfile


class TeamProfileForm(forms.ModelForm):
    class Meta:
        model = TeamProfile
        fields = ["display_name", "position", "bio", "skills", "website", "github", "linkedin", "instagram", "public_email"]


class PersonalProjectForm(forms.ModelForm):
    class Meta:
        model = PersonalProject
        fields = ["name", "description", "link", "technologies", "features", "is_public"]
