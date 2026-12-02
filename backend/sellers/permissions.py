from django.contrib.auth import get_user_model
from django.contrib.auth.models import Group, Permission
from django.core.management.base import CommandError
from django.db.models import Q
from rest_framework.exceptions import PermissionDenied
from rest_framework.permissions import BasePermission
from sellers.models import AGENT_GROUP, is_workspace_admin


class IsMarketplaceAgent(BasePermission):
    def has_permission(self, request, view):
        user = request.user
        return bool(user.is_authenticated and user.is_active and (
            is_workspace_admin(user) or user.groups.filter(name=AGENT_GROUP).exists()
        ))


def has_plan_permissions(user, *codenames):
    return user.is_active and (
        is_workspace_admin(user) or user.has_perms([f"action_plans.{name}" for name in codenames])
    )


def workspace_users():
    return get_user_model().objects.filter(
        Q(groups__name=AGENT_GROUP) | Q(workspace_profile__is_admin=True) | Q(is_superuser=True)
    ).distinct()


def lock_account_users(actor, target_id):
    users = get_user_model().objects.select_for_update(no_key=True).filter(
        pk__in=[actor.pk, target_id],
    ).order_by("pk")
    locked = {user.pk: user for user in users}
    current_actor = locked.get(actor.pk)
    if not current_actor or not current_actor.is_active or not is_workspace_admin(current_actor):
        raise PermissionDenied("Esta operación requiere permisos de administración.")
    return locked


def grant_plan_permissions(user):
    codenames = [f"{operation}_{model}" for model in ["improvementplan", "planmetric", "planaction"]
        for operation in ["add", "change", "view"]] + ["add_planreview", "view_planreview", "close_improvementplan"]
    permissions = Permission.objects.filter(content_type__app_label="action_plans", codename__in=codenames)
    if permissions.count() != len(codenames):
        raise CommandError("Ejecuta migrate antes de configurar permisos.")
    group, _ = Group.objects.get_or_create(name=AGENT_GROUP)
    user.groups.add(group)
    user.user_permissions.add(*permissions)
