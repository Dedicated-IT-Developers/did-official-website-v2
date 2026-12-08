from django.contrib.auth import get_user_model
from django.contrib.auth.decorators import login_required
from django.core.paginator import Paginator
from django.db.models import Q
from django.shortcuts import get_object_or_404, redirect, render
from django.views.decorators.http import require_POST

from abouts.models import Project, SliderPoster, Team


def staff_required(view):
    @login_required(login_url="/user/login/")
    def protected_view(request, *args, **kwargs):
        if not request.user.is_staff:
            from django.core.exceptions import PermissionDenied

            raise PermissionDenied
        return view(request, *args, **kwargs)

    return protected_view


@staff_required
def index(request):
    context = {
        "project_count": Project.objects.count(),
        "team_count": Team.objects.count(),
        "user_count": get_user_model().objects.count(),
        "active_slider_count": SliderPoster.objects.filter(status="active").count(),
        "recent_projects": Project.objects.order_by("-created")[:5],
        "recent_team": Team.objects.select_related("user").order_by("-created")[:5],
    }
    return render(request, "dashboard/index.html", context)


@staff_required
def projects(request):
    query = request.GET.get("q", "").strip()
    rows = Project.objects.order_by("-created")
    if query:
        rows = rows.filter(
            Q(project_name__icontains=query) | Q(project_type__icontains=query)
        )
    page = Paginator(rows, 15).get_page(request.GET.get("page"))
    return render(request, "dashboard/list.html", {
        "page": page, "query": query, "heading": "Projects",
        "description": "Browse published and in-progress website projects.",
        "columns": ["Project", "Type", "Status", "Created"],
        "kind": "projects", "searchable": True,
    })


@staff_required
def team(request):
    query = request.GET.get("q", "").strip()
    rows = Team.objects.select_related("user").order_by("name")
    if query:
        rows = rows.filter(Q(name__icontains=query) | Q(position__icontains=query))
    page = Paginator(rows, 15).get_page(request.GET.get("page"))
    return render(request, "dashboard/list.html", {
        "page": page, "query": query, "heading": "Team",
        "description": "Website member and team profiles.",
        "columns": ["Name", "Position", "Role", "Account"],
        "kind": "team", "searchable": True,
    })


@staff_required
def users(request):
    query = request.GET.get("q", "").strip()
    rows = get_user_model().objects.order_by("username")
    if query:
        rows = rows.filter(Q(username__icontains=query) | Q(email__icontains=query))
    page = Paginator(rows, 15).get_page(request.GET.get("page"))
    return render(request, "dashboard/list.html", {
        "page": page, "query": query, "heading": "Users",
        "description": "Account directory. Manage permissions in Django admin.",
        "columns": ["Username", "Email", "Access", "Verification"],
        "kind": "users", "searchable": True,
    })


@staff_required
def slider_posts(request):
    rows = SliderPoster.objects.order_by("-created")
    page = Paginator(rows, 15).get_page(request.GET.get("page"))
    return render(request, "dashboard/list.html", {
        "page": page, "heading": "Home slides",
        "description": "Control which existing slider images appear on the homepage.",
        "columns": ["ID", "Status", "Created", "Action"],
        "kind": "sliders", "searchable": False,
    })


@require_POST
@staff_required
def toggle_slider(request, pk):
    slider = get_object_or_404(SliderPoster, pk=pk)
    slider.status = "inactive" if slider.status == "active" else "active"
    slider.save(update_fields=["status", "updated"])
    return redirect("dashboard:sliders")
