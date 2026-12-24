from django.conf import settings
from django.db import models

AGENT_GROUP = "Marketplace Agent"


class Seller(models.Model):
    name = models.CharField("nombre", max_length=160)
    reference = models.CharField("referencia ficticia", max_length=40, unique=True)
    owner = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.PROTECT, related_name="sellers", null=True, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["name", "id"]

    def __str__(self):
        return self.name


class WorkspaceProfile(models.Model):
    user = models.OneToOneField(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="workspace_profile")
    is_admin = models.BooleanField(default=False)
    onboarding_pending = models.BooleanField(default=True)
    password_change_required = models.BooleanField(default=False)
    session_version = models.PositiveIntegerField(default=0)


class SellerAssignment(models.Model):
    seller = models.ForeignKey(Seller, on_delete=models.SET_NULL, null=True, related_name="assignment_history")
    seller_reference = models.CharField(max_length=40)
    previous_owner = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.PROTECT, null=True, related_name="+")
    owner = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.PROTECT, null=True, related_name="+")
    assigned_by = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.PROTECT, related_name="+")
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["-created_at", "-id"]


def is_workspace_admin(user):
    if not user.is_authenticated:
        return False
    if user.is_superuser:
        return True
    profile = getattr(user, "workspace_profile", None)
    return bool(profile and profile.is_admin)


def visible_sellers(user):
    if not user.is_authenticated or not user.is_active:
        return Seller.objects.none()
    if is_workspace_admin(user):
        return Seller.objects.all()
    if user.groups.filter(name=AGENT_GROUP).exists():
        return Seller.objects.filter(owner=user)
    return Seller.objects.none()


class ProfilePhoto(models.Model):
    user = models.OneToOneField(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, primary_key=True)
    image = models.BinaryField()
