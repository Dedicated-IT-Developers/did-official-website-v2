from django.conf import settings
from django.core.exceptions import ValidationError
from django.core.validators import FileExtensionValidator
from django.db import models


def validate_image_size(value):
    if value.size > 5 * 1024 * 1024:
        raise ValidationError("Images must be 5 MB or smaller.")


def upload_image(instance, filename):
    """Keep the historical migration import path and current asset folders."""
    folders = {
        "sliderposter": "slider_images",
        "projectimage": "project_images",
        "teamprofile": "team_photos",
    }
    folder = folders.get(instance._meta.model_name, "uploads")
    return f"{folder}/{filename}"


IMAGE_VALIDATORS = [FileExtensionValidator(["jpg", "jpeg", "png", "webp"]), validate_image_size]


class SliderPoster(models.Model):
    image = models.ImageField(
        db_column="slider_image",
        upload_to=upload_image,
        validators=IMAGE_VALIDATORS,
    )
    status = models.CharField(max_length=10, choices=(("active", "Active"), ("inactive", "Inactive")), default="active")
    created = models.DateTimeField(auto_now_add=True)
    updated = models.DateTimeField(auto_now=True)

    class Meta:
        db_table = "abouts_sliderposter"
        ordering = ["-created", "id"]

    def __str__(self):
        return self.title

    @property
    def title(self):
        return f"Slider {self.pk}" if self.pk else "New slider"

    @property
    def alt_text(self):
        return self.title

    @property
    def is_active(self):
        return self.status == "active"

    @property
    def sort_order(self):
        return self.pk or 0

    @property
    def updated_at(self):
        return self.updated

    @property
    def slider_image(self):
        return self.image


class TeamProfile(models.Model):
    class Role(models.TextChoices):
        FOUNDER = "founder", "Founder"
        CO_FOUNDER = "co-founder", "Co-founder"
        EXTERNAL_EXPERT = "external-expert", "External expert"
        MEMBER = "member", "Member"
        ALUMNI = "alumni", "Alumni"

    user = models.OneToOneField(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="team_profile")
    display_name = models.CharField(max_length=191, db_column="name")
    position = models.CharField(max_length=191)
    role = models.CharField(max_length=50, choices=Role.choices, default=Role.MEMBER)
    bio = models.TextField(db_column="objectives")
    skills = models.JSONField(default=list, blank=True)
    photo = models.ImageField(upload_to=upload_image, validators=IMAGE_VALIDATORS, blank=True, null=True)
    website = models.URLField(max_length=191, blank=True, null=True)
    github = models.URLField(max_length=191, blank=True, null=True)
    linkedin = models.URLField(max_length=191, blank=True, null=True)
    twitter = models.URLField(max_length=191, blank=True, null=True)
    facebook = models.URLField(max_length=191, blank=True, null=True)
    instagram = models.URLField(max_length=191, blank=True, null=True)
    youtube = models.URLField(max_length=191, blank=True, null=True)
    public_email = models.EmailField(max_length=191, blank=True, null=True, db_column="email")
    phone = models.CharField(max_length=20, blank=True, null=True)
    address = models.TextField(blank=True, null=True)
    is_public = models.BooleanField(default=False)
    created = models.DateTimeField(auto_now_add=True)
    updated = models.DateTimeField(auto_now=True)

    class Meta:
        db_table = "abouts_team"
        ordering = ["role", "display_name"]

    def __str__(self):
        return self.display_name

    # Read-only aliases used by the copied public templates. They keep the
    # original template structure intact while exposing only current model
    # data, including the intentionally public contact field.
    @property
    def name(self):
        return self.display_name

    @property
    def username(self):
        return self.user.username

    @property
    def objectives(self):
        return self.bio

    @property
    def email(self):
        return self.public_email

    @property
    def get_photo_url(self):
        if self.photo and self.photo.storage.exists(self.photo.name):
            return self.photo.url
        return f"{settings.MEDIA_URL}default-user.jpg"

    @property
    def project_developers(self):
        return self.project_contributions


class Education(models.Model):
    profile = models.ForeignKey(TeamProfile, on_delete=models.CASCADE, related_name="education", db_column="team_id")
    school = models.CharField(max_length=191)
    degree = models.CharField(max_length=191)
    field_of_study = models.CharField(max_length=191, blank=True, null=True)
    start_year = models.IntegerField()
    end_year = models.IntegerField(blank=True, null=True)
    description = models.TextField(blank=True, null=True)
    created = models.DateTimeField(auto_now_add=True)
    updated = models.DateTimeField(auto_now=True)

    class Meta:
        db_table = "abouts_education"
        ordering = ["-start_year", "school"]

    def clean(self):
        if self.end_year and self.end_year < self.start_year:
            raise ValidationError("End year cannot be earlier than start year.")

    def __str__(self):
        return f"{self.degree} — {self.school}"


class Experience(models.Model):
    profile = models.ForeignKey(TeamProfile, on_delete=models.CASCADE, related_name="experience", db_column="team_id")
    company = models.CharField(max_length=191)
    position = models.CharField(max_length=191)
    start_date = models.DateField()
    end_date = models.DateField(blank=True, null=True)
    description = models.TextField(blank=True, null=True)
    created = models.DateTimeField(auto_now_add=True)
    updated = models.DateTimeField(auto_now=True)

    class Meta:
        db_table = "abouts_experience"
        ordering = ["-start_date", "company"]

    def clean(self):
        if self.end_date and self.end_date < self.start_date:
            raise ValidationError("End date cannot be earlier than start date.")

    def __str__(self):
        return f"{self.position} — {self.company}"


class PersonalProject(models.Model):
    owner = models.ForeignKey(TeamProfile, on_delete=models.CASCADE, related_name="personal_projects", db_column="team_id")
    name = models.CharField(max_length=191, db_column="project_name")
    description = models.TextField()
    link = models.URLField(max_length=191, blank=True, null=True, db_column="project_link")
    technologies = models.JSONField(default=list, blank=True, db_column="tech_stack")
    features = models.JSONField(default=list, blank=True)
    is_public = models.BooleanField(default=False)
    created = models.DateTimeField(auto_now_add=True)
    updated = models.DateTimeField(auto_now=True)

    class Meta:
        db_table = "abouts_personalproject"
        ordering = ["name"]

    def __str__(self):
        return self.name

    @property
    def project_name(self):
        return self.name

    @property
    def project_link(self):
        return self.link

    @property
    def tech_stack(self):
        return self.technologies


class Project(models.Model):
    class Status(models.TextChoices):
        PLANNING = "planning", "Planning"
        DESIGN = "design", "Design"
        DEVELOPMENT = "development", "Development"
        TESTING = "testing", "Testing"
        PRE_DEPLOYMENT = "pre-deployment", "Pre-deployment"
        IMPLEMENTED = "implemented & maintained", "Implemented & maintained"
        UNDER_MAINTENANCE = "under-maintenance", "Under maintenance"
        IN_PROGRESS = "in-progress", "In progress"
        LIVE = "live", "Live"
        MAINTENANCE = "maintenance", "Maintained"

    name = models.CharField(max_length=191, db_column="project_name")
    category = models.CharField(max_length=191, db_column="project_type")
    description = models.TextField()
    technologies = models.JSONField(default=list, blank=True, db_column="tech_stack")
    features = models.JSONField(default=list, blank=True)
    link = models.URLField(blank=True, null=True)
    start_date = models.DateField(blank=True, null=True, db_column="project_start")
    end_date = models.DateField(blank=True, null=True, db_column="project_end")
    status = models.CharField(max_length=50, choices=Status.choices, default=Status.IMPLEMENTED)
    is_public = models.BooleanField(default=False)
    created_at = models.DateTimeField(auto_now_add=True, db_column="created")
    updated_at = models.DateTimeField(auto_now=True, db_column="updated")

    class Meta:
        db_table = "abouts_project"
        ordering = ["-start_date", "name"]

    def clean(self):
        if self.start_date and self.end_date and self.end_date < self.start_date:
            raise ValidationError("End date cannot be earlier than start date.")

    def __str__(self):
        return self.name

    @property
    def project_name(self):
        return self.name

    @property
    def project_type(self):
        return self.category

    @property
    def project_start(self):
        return self.start_date

    @property
    def project_end(self):
        return self.end_date

    @property
    def tech_stack(self):
        return self.technologies

    @property
    def project_link(self):
        return self.link

    @property
    def projectdeveloper_set(self):
        return self.contributors


class ProjectImage(models.Model):
    project = models.ForeignKey(Project, on_delete=models.CASCADE, related_name="images")
    image = models.ImageField(upload_to=upload_image, validators=IMAGE_VALIDATORS)
    uploaded_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        db_table = "abouts_projectimage"
        ordering = ["uploaded_at", "id"]

    @property
    def alt_text(self):
        return self.project.name

    @property
    def sort_order(self):
        return self.pk or 0


class ProjectRole(models.Model):
    class Category(models.TextChoices):
        CORE_IT = "Core IT", "Core IT Development Team"
        SUPPORT = "Support", "Support & Auxiliary Roles"
        SPECIALIZED = "Specialized", "Specialized Roles"

    name = models.CharField(max_length=191, unique=True)
    acronym = models.CharField(max_length=20, unique=True)
    description = models.TextField()
    category = models.CharField(max_length=20, choices=Category.choices, default=Category.CORE_IT)

    class Meta:
        db_table = "abouts_projectrole"

    def __str__(self):
        return f"{self.name} ({self.acronym})"


class ProjectContributor(models.Model):
    project = models.ForeignKey(Project, on_delete=models.CASCADE, related_name="contributors")
    profile = models.ForeignKey(TeamProfile, on_delete=models.CASCADE, related_name="project_contributions", db_column="team_id")
    role = models.CharField(max_length=191)

    class Meta:
        db_table = "abouts_projectdeveloper"

    def __str__(self):
        return f"{self.profile} — {self.project}"

    @property
    def team(self):
        return self.profile


class OrganizationContact(models.Model):
    email = models.EmailField()
    phone = models.CharField(max_length=15, db_column="number")
    address = models.TextField()
    website = models.URLField(blank=True, null=True)

    class Meta:
        db_table = "abouts_contact"

    def __str__(self):
        return self.email or "Organization contact"


