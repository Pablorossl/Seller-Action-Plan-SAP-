from urllib.parse import urlsplit

from django.conf import settings
from django.contrib.auth import get_user_model
from django.contrib.auth.decorators import login_required
from django.contrib.auth.forms import PasswordChangeForm
from django.contrib.auth.views import LoginView, PasswordChangeView
from django.db import connection, DatabaseError, transaction
from django.http import JsonResponse
from django.shortcuts import redirect, render
from django.urls import reverse_lazy
from django.views.decorators.cache import never_cache
from django.views.decorators.http import require_safe

from sellers.models import WorkspaceProfile, visible_sellers
from sellers.sessions import SESSION_VERSION_KEY, session_version


class WorkspaceLogin(LoginView):
    redirect_authenticated_user = True

    @transaction.atomic
    def form_valid(self, form):
        authenticated = form.get_user()
        current = get_user_model().objects.select_for_update(no_key=True).filter(pk=authenticated.pk).first()
        if not current or not current.is_active or current.password != authenticated.password:
            form.add_error(None, form.get_invalid_login_error())
            return self.form_invalid(form)
        return super().form_valid(form)

    def get_success_url(self):
        profile = getattr(self.request.user, "workspace_profile", None)
        if profile and profile.password_change_required:
            return reverse_lazy("password_change")
        destination = self.get_redirect_url()
        path = urlsplit(destination).path
        if path == "/dashboard/" or (settings.DEBUG and path == "/static/react/"):
            return destination
        if self.request.user.is_staff and path.startswith("/admin/") and path != "/admin/login/":
            return destination
        return "/dashboard/"


class WorkspacePasswordForm(PasswordChangeForm):
    def clean(self):
        data = super().clean()
        if data.get("old_password") and data["old_password"] == data.get("new_password2"):
            self.add_error("new_password2", "Elige una contraseña distinta de la actual.")
        return data


class WorkspacePasswordChange(PasswordChangeView):
    form_class = WorkspacePasswordForm
    success_url = reverse_lazy("dashboard")

    @transaction.atomic
    def form_valid(self, form):
        user = get_user_model().objects.select_for_update(no_key=True).filter(pk=self.request.user.pk).first()
        if (not user or not user.is_active or user.password != self.request.user.password
                or self.request.session.get(SESSION_VERSION_KEY, 0) != session_version(user)):
            form.add_error(None, "La cuenta ha cambiado. Vuelve a iniciar sesión.")
            return self.form_invalid(form)
        response = super().form_valid(form)
        WorkspaceProfile.objects.filter(user=user).update(password_change_required=False)
        return response


@never_cache
@login_required
def home(request):
    return redirect("dashboard")


@never_cache
@login_required
def portal(request):
    return render(request, "home.html", {"sellers": visible_sellers(request.user)})


@never_cache
@login_required
def dashboard(request):
    return render(request, "index.html")


@never_cache
@require_safe
def health(request):
    """Readiness: confirma SQL y esquema, sin exponer configuración ni registros."""
    try:
        with connection.cursor() as cursor:
            cursor.execute("SELECT 1 FROM sellers_seller LIMIT 1")
            cursor.execute("SELECT user_id, image FROM sellers_profilephoto LIMIT 0")
    except DatabaseError:
        return JsonResponse({"status": "unavailable"}, status=503)
    return JsonResponse({"status": "ok"})
