from django.http import Http404
from django.shortcuts import get_object_or_404, render
from django.views.generic import DetailView, ListView, TemplateView

from .models import (
    OrganizationContact,
    PersonalProject,
    Project,
    ProjectContributor,
    SliderPoster,
    TeamProfile,
)


class HomeView(TemplateView):
    template_name = "home.html"

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context["sliders"] = SliderPoster.objects.filter(status="active")
        context["featured_projects"] = Project.objects.filter(is_public=True).prefetch_related("images")[:3]
        context["featured_team"] = TeamProfile.objects.filter(is_public=True)[:4]
        return context


class AboutView(TemplateView):
    template_name = "about.html"


class ProjectListView(ListView):
    template_name = "projects.html"
    context_object_name = "projects"
    paginate_by = 12

    def get_queryset(self):
        queryset = Project.objects.filter(is_public=True).prefetch_related("images", "contributors__profile")
        category = self.request.GET.get("category", "").strip()
        status = self.request.GET.get("status", "").strip()
        sort = self.request.GET.get("sort", "newest")
        if category:
            queryset = queryset.filter(category=category)
        if status:
            queryset = queryset.filter(status=status)
        if sort == "oldest":
            return queryset.order_by("start_date", "name")
        if sort == "name":
            return queryset.order_by("name")
        return queryset.order_by("-start_date", "name")

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context["categories"] = Project.objects.filter(is_public=True).values_list("category", flat=True).distinct().order_by("category")
        context["statuses"] = Project.Status.choices
        context["selected_category"] = self.request.GET.get("category", "")
        context["selected_status"] = self.request.GET.get("status", "")
        context["selected_sort"] = self.request.GET.get("sort", "newest")
        return context


class ProjectDetailView(DetailView):
    template_name = "view_projects.html"
    context_object_name = "project"

    def get_queryset(self):
        return Project.objects.filter(is_public=True).prefetch_related(
            "images", "contributors__profile"
        )


class TeamListView(ListView):
    template_name = "team.html"
    context_object_name = "profiles"

    def get_queryset(self):
        return TeamProfile.objects.filter(is_public=True).select_related("user").prefetch_related("personal_projects")

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        profiles = list(context["profiles"])
        context["profiles"] = profiles
        context["teams"] = profiles
        context["has_profiles"] = bool(profiles)
        context["role_groups"] = [
            (label, [profile for profile in profiles if profile.get_role_display() == label])
            for label in ["Founder", "Co-founder", "External expert", "Member", "Alumni"]
        ]
        context["team_sections"] = [
            {"id": "members-section", "title": "Team Members", "tab": "Members", "role": TeamProfile.Role.MEMBER, "copy": "Our core team of dedicated professionals who work together to bring innovative solutions to life. Each member brings unique skills and perspectives to our projects."},
            {"id": "founders-section", "title": "Founders", "tab": "Founders", "role": TeamProfile.Role.FOUNDER, "copy": "The visionaries who established DiD with a mission to create a collaborative technology community."},
            {"id": "experts-section", "title": "Industry Experts", "tab": "Experts", "role": TeamProfile.Role.EXTERNAL_EXPERT, "copy": "Specialized consultants and advisors who bring domain knowledge and experience to our projects."},
            {"id": "cofounders-section", "title": "Co-founders", "tab": "Co-founders", "role": TeamProfile.Role.CO_FOUNDER, "copy": "The people helping steward DiD and its project-based learning culture."},
            {"id": "alumni-section", "title": "Alumni", "tab": "Alumni", "role": TeamProfile.Role.ALUMNI, "copy": "Former contributors whose learning and work remain part of the DiD story."},
        ]
        for section in context["team_sections"]:
            section["profiles"] = [profile for profile in profiles if profile.role == section["role"]]
        return context


class PortfolioView(TemplateView):
    template_name = "portfolio.html"

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        profile = get_object_or_404(
            TeamProfile.objects.filter(is_public=True).select_related("user").prefetch_related(
                "education", "experience", "personal_projects", "project_contributions__project"
            ),
            user__username=kwargs["username"],
        )
        context["profile"] = profile
        context["personal_projects"] = profile.personal_projects.filter(is_public=True)
        context["contributions"] = [item for item in profile.project_contributions.all() if item.project.is_public]
        context["projects"] = context["personal_projects"]
        context["experience"] = profile.experience.all()
        context["involved_projects"] = [item.project for item in context["contributions"]]
        return context


class JoinView(TemplateView):
    template_name = "how_to_join.html"

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context["contact"] = OrganizationContact.objects.first()
        context["contacts"] = OrganizationContact.objects.all()
        return context


def error_404(request, exception=None):
    return render(request, "404.html", status=404)
