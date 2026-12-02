from django.contrib.auth import logout
from django.db.models import F
from django.http import JsonResponse
from django.shortcuts import redirect
from django.utils.cache import add_never_cache_headers
from django.utils.deprecation import MiddlewareMixin

from sellers.models import WorkspaceProfile

SESSION_VERSION_KEY = "sap_session_version"


def revoke_workspace_sessions(user):
    profile, _ = WorkspaceProfile.objects.get_or_create(user=user, defaults={"onboarding_pending": False})
    WorkspaceProfile.objects.filter(pk=profile.pk).update(session_version=F("session_version") + 1)


def session_version(user):
    profile = getattr(user, "workspace_profile", None)
    return profile.session_version if profile else 0


def store_session_version(sender, request, user, **kwargs):
    request.session[SESSION_VERSION_KEY] = session_version(user)


class WorkspaceSessionMiddleware(MiddlewareMixin):
    def process_view(self, request, view_func, view_args, view_kwargs):
        if not request.user.is_authenticated:
            return None
        profile = getattr(request.user, "workspace_profile", None)
        if profile is None:
            return None
        if request.session.get(SESSION_VERSION_KEY, 0) != profile.session_version:
            logout(request)
            return None
        if not profile.password_change_required or request.resolver_match.view_name in {
            "password_change", "logout", "health",
        }:
            return None
        if request.path_info.startswith("/api/"):
            response = JsonResponse({"detail": "Cambia tu contraseña inicial para continuar."}, status=403)
            response["X-SAP-Session"] = "password-change-required"
        else:
            response = redirect("password_change")
        add_never_cache_headers(response)
        return response
