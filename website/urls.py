from django.urls import path
from django.shortcuts import redirect
from django.urls import reverse

from .views import AboutView, HomeView, JoinView, PortfolioView, ProjectDetailView, ProjectListView, TeamListView

app_name = "website"


def legacy_project_detail(request, pk):
    return redirect(reverse("website:project-detail", kwargs={"pk": pk}), permanent=True)

urlpatterns = [
    path("", HomeView.as_view(), name="home"),
    path("about/", AboutView.as_view(), name="about"),
    path("projects/", ProjectListView.as_view(), name="projects"),
    path("projects/<int:pk>/", ProjectDetailView.as_view(), name="project-detail"),
    path("view_projects/<int:pk>/", legacy_project_detail, name="legacy-project-detail"),
    path("team/", TeamListView.as_view(), name="team"),
    path("portfolio/<str:username>/", PortfolioView.as_view(), name="portfolio"),
    path("join/", JoinView.as_view(), name="join"),
]
