from django.contrib.auth.decorators import login_required
from django.http import Http404
from django.shortcuts import get_object_or_404, redirect, render
from django.views.decorators.http import require_http_methods

from .forms import PersonalProjectForm, TeamProfileForm
from .models import PersonalProject, TeamProfile


def _profile_for(user):
    try:
        return user.team_profile
    except TeamProfile.DoesNotExist as exc:
        raise Http404("Profile not found") from exc


@login_required
@require_http_methods(["GET", "POST"])
def profile_edit(request):
    try:
        profile = request.user.team_profile
    except TeamProfile.DoesNotExist:
        return render(request, "website/member/profile_missing.html")
    form = TeamProfileForm(request.POST or None, instance=profile)
    if request.method == "POST" and form.is_valid():
        form.save()
        return redirect("website:portfolio", username=request.user.username)
    return render(request, "website/member/profile_form.html", {"form": form})


@login_required
@require_http_methods(["GET", "POST"])
def project_edit(request, pk):
    profile = _profile_for(request.user)
    project = get_object_or_404(PersonalProject, pk=pk, owner=profile)
    form = PersonalProjectForm(request.POST or None, instance=project)
    if request.method == "POST" and form.is_valid():
        form.save()
        return redirect("website:portfolio", username=request.user.username)
    return render(request, "website/member/project_form.html", {"form": form, "project": project})
