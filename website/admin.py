from django.contrib import admin

from .models import (
    Education,
    Experience,
    OrganizationContact,
    PersonalProject,
    Project,
    ProjectContributor,
    ProjectImage,
    ProjectRole,
    SliderPoster,
    TeamProfile,
)


class EducationInline(admin.TabularInline):
    model = Education
    extra = 0


class ExperienceInline(admin.TabularInline):
    model = Experience
    extra = 0


class PersonalProjectInline(admin.TabularInline):
    model = PersonalProject
    extra = 0


@admin.register(TeamProfile)
class TeamProfileAdmin(admin.ModelAdmin):
    list_display = ("display_name", "role", "position", "is_public")
    list_filter = ("role", "is_public")
    search_fields = ("display_name", "user__username", "user__email")
    inlines = (EducationInline, ExperienceInline, PersonalProjectInline)


@admin.register(Project)
class ProjectAdmin(admin.ModelAdmin):
    list_display = ("name", "category", "status", "is_public", "start_date")
    list_filter = ("status", "category", "is_public")
    search_fields = ("name", "description")


@admin.register(ProjectContributor)
class ProjectContributorAdmin(admin.ModelAdmin):
    list_display = ("project", "profile", "role")
    search_fields = ("project__name", "profile__display_name")


@admin.register(SliderPoster)
class SliderPosterAdmin(admin.ModelAdmin):
    list_display = ("title", "status", "sort_order", "updated_at")
    list_filter = ("status",)


@admin.register(ProjectImage)
class ProjectImageAdmin(admin.ModelAdmin):
    list_display = ("project", "alt_text", "sort_order")
    search_fields = ("project__name",)


@admin.register(ProjectRole)
class ProjectRoleAdmin(admin.ModelAdmin):
    search_fields = ("name", "acronym")


@admin.register(OrganizationContact)
class OrganizationContactAdmin(admin.ModelAdmin):
    list_display = ("email", "phone")
    search_fields = ("email",)


admin.site.register(Education)
admin.site.register(Experience)
admin.site.register(PersonalProject)
