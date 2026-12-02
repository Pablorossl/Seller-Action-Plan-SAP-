from django.contrib import admin
from django.contrib.auth.admin import GroupAdmin, UserAdmin
from django.contrib.auth.models import Group, User
from django.urls import reverse
from django.utils.html import format_html

from sellers.models import Seller
from sellers.sessions import revoke_workspace_sessions


class SuperuserOnly:
    def has_module_permission(self, request):
        return request.user.is_superuser

    def has_view_permission(self, request, obj=None):
        return request.user.is_superuser

    has_add_permission = has_view_permission
    has_change_permission = has_view_permission
    has_delete_permission = has_view_permission


class SuperuserOnlyAdmin(SuperuserOnly, admin.ModelAdmin):
    pass


admin.site.unregister(User)
admin.site.unregister(Group)


@admin.register(User)
class WorkspaceUserAdmin(SuperuserOnly, UserAdmin):
    def save_model(self, request, obj, form, change):
        deactivated = change and not obj.is_active and User.objects.select_for_update(no_key=True).get(pk=obj.pk).is_active
        super().save_model(request, obj, form, change)
        if deactivated:
            revoke_workspace_sessions(obj)


@admin.register(Group)
class WorkspaceGroupAdmin(SuperuserOnly, GroupAdmin):
    pass


@admin.register(Seller)
class SellerAdmin(SuperuserOnlyAdmin):
    list_display = ["name", "reference", "owner"]
    search_fields = ["name", "reference"]
    readonly_fields = ["owner", "manage_assignments"]

    @admin.display(description="Asignación")
    def manage_assignments(self, obj):
        return format_html('<a href="{}#/users">Gestionar asignaciones en SAP</a>', reverse("dashboard"))

    def save_model(self, request, obj, form, change):
        if change:
            obj.save(update_fields=["name", "reference"])
        else:
            super().save_model(request, obj, form, change)
