from django.urls import path

from . import views

app_name = "dashboard"

urlpatterns = [
    path("", views.index, name="index"),
    path("projects/", views.projects, name="projects"),
    path("team/", views.team, name="team"),
    path("users/", views.users, name="users"),
    path("sliders/", views.slider_posts, name="sliders"),
    path("sliders/<int:pk>/toggle/", views.toggle_slider, name="toggle_slider"),
]
