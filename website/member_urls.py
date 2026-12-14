from django.urls import path

from .member_views import profile_edit, project_edit

app_name = "member"

urlpatterns = [
    path("profile/", profile_edit, name="profile-edit"),
    path("projects/<int:pk>/edit/", project_edit, name="member-project-edit"),
]
