from io import BytesIO

from django.contrib.auth import get_user_model, update_session_auth_hash
from django.contrib.auth.forms import UsernameField
from django.db import IntegrityError, transaction
from django.http import HttpResponse
from django.shortcuts import get_object_or_404
from django.views.decorators.cache import never_cache
from django.views.decorators.debug import sensitive_post_parameters, sensitive_variables
from PIL import Image, ImageOps
from rest_framework import serializers
from rest_framework.decorators import api_view
from rest_framework.exceptions import PermissionDenied, ValidationError
from rest_framework.response import Response

from config.views import WorkspacePasswordForm
from sellers.models import ProfilePhoto
from sellers.sessions import SESSION_VERSION_KEY, session_version

User = get_user_model()


class PersonalData(serializers.ModelSerializer):
    class Meta:
        model = User
        fields = ("first_name", "last_name", "username")
        extra_kwargs = {name: {"allow_blank": False} for name in ("first_name", "last_name")}

    def validate_username(self, value):
        return UsernameField().clean(value)

    def update(self, instance, validated_data):
        for name, value in validated_data.items():
            setattr(instance, name, value)
        instance.save(update_fields=validated_data)
        return instance


def check_fields(data, allowed):
    if not isinstance(data, dict) or not data or set(data) - set(allowed):
        raise ValidationError({"detail": "Envía únicamente los campos editables."})


@never_cache
@api_view(["PATCH"])
def profile(request):
    check_fields(request.data, PersonalData.Meta.fields)
    serializer = PersonalData(request.user, data=request.data, partial=True)
    serializer.is_valid(raise_exception=True)
    try:
        with transaction.atomic():
            user = serializer.save()
    except IntegrityError:
        raise ValidationError({"username": "Ese nombre de usuario ya está registrado."}) from None
    return Response({**serializer.data, "name": user.get_full_name() or user.username})


def thumbnail(upload):
    if not upload or upload.size > 5 * 1024 * 1024:
        raise ValidationError({"photo": "Selecciona una fotografía de hasta 5 MB."})
    try:
        with Image.open(upload, formats=["JPEG", "PNG", "WEBP"]) as image:
            if image.width * image.height > 16_000_000 or getattr(image, "is_animated", False):
                raise ValidationError({"photo": "Usa una imagen fija de hasta 16 megapíxeles."})
            image.thumbnail((384, 384))
            pixels = ImageOps.exif_transpose(image).convert("RGB")
            pixels.info.clear()
            output = BytesIO()
            pixels.save(output, "JPEG", quality=88)
            return output.getvalue()
    except (OSError, ValueError, SyntaxError, Image.DecompressionBombError):
        raise ValidationError({"photo": "Selecciona una imagen JPEG, PNG o WebP válida."}) from None


@never_cache
@api_view(["GET", "POST", "DELETE"])
def photo(request):
    photos = ProfilePhoto.objects.filter(user=request.user)
    if request.method == "GET":
        return HttpResponse(bytes(get_object_or_404(photos).image), content_type="image/jpeg")
    if request.method == "DELETE":
        photos.delete()
    else:
        check_fields(request.data, ["photo"])
        image = thumbnail(request.FILES.get("photo"))
        ProfilePhoto.objects.update_or_create(user=request.user, defaults={"image": image})
    return Response({"has_photo": request.method == "POST"})


@never_cache
@sensitive_post_parameters()
@api_view(["POST"])
@sensitive_variables()
@transaction.atomic
def password(request):
    check_fields(request.data, WorkspacePasswordForm.base_fields)
    if any(not isinstance(value, str) for value in request.data.values()):
        raise ValidationError({"detail": "Las contraseñas deben ser texto."})
    user = User.objects.select_for_update().get(pk=request.user.pk)
    if (not user.is_active or user.password != request.user.password
            or request.session.get(SESSION_VERSION_KEY, 0) != session_version(user)):
        raise PermissionDenied("Vuelve a iniciar sesión.")
    form = WorkspacePasswordForm(user, request.data)
    if not form.is_valid():
        raise ValidationError(dict(form.errors))
    user.set_password(form.cleaned_data["new_password1"])
    user.save(update_fields=["password"])
    update_session_auth_hash(request, user)
    return Response(status=204)
