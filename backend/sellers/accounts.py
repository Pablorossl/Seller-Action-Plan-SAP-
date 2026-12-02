from hashlib import sha256

from django.contrib.auth import get_user_model
from django.contrib.auth.password_validation import validate_password
from django.core.exceptions import ValidationError as DjangoValidationError
from django.db import IntegrityError, transaction
from django.db.models import Count, F
from django.http import Http404
from django.shortcuts import get_object_or_404
from django.utils.text import slugify
from django.views.decorators.cache import never_cache
from django.views.decorators.debug import sensitive_post_parameters, sensitive_variables
from rest_framework import serializers
from rest_framework.decorators import api_view, permission_classes
from rest_framework.exceptions import PermissionDenied
from rest_framework.pagination import PageNumberPagination
from rest_framework.permissions import BasePermission
from rest_framework.response import Response

from sellers.assignments import assign_sellers
from sellers.models import Seller, SellerAssignment, WorkspaceProfile, is_workspace_admin
from sellers.permissions import grant_plan_permissions, lock_account_users, workspace_users
from sellers.sessions import revoke_workspace_sessions


User = get_user_model()


class WorkspaceAdmin(BasePermission):
    def has_permission(self, request, view):
        return is_workspace_admin(request.user) and request.user.is_active


class AccountSerializer(serializers.ModelSerializer):
    password = serializers.CharField(write_only=True, trim_whitespace=False, max_length=128)
    role = serializers.SerializerMethodField()
    seller_count = serializers.IntegerField(read_only=True)

    class Meta:
        model = User
        fields = ["id", "username", "first_name", "last_name", "email", "is_active", "role", "seller_count", "password"]
        extra_kwargs = {
            "username": {"required": False},
            **{name: {"required": True, "allow_blank": False} for name in ("first_name", "last_name", "email")},
        }

    def get_role(self, user):
        return "ADMIN" if is_workspace_admin(user) else "AGENT"

    @sensitive_variables()
    def validate(self, attrs):
        writable = {"first_name", "last_name", "email", "is_active"}
        if not self.instance:
            writable.update({"username", "password"})
        if set(self.initial_data) - writable:
            raise serializers.ValidationError("La petición contiene campos que no se pueden modificar.")
        if not self.instance:
            if "username" not in attrs:
                email = attrs["email"].casefold()
                name = slugify(email.split("@", 1)[0])[:130].rstrip("-") or "usuario"
                attrs["username"] = f"{name}-{sha256(email.encode()).hexdigest()[:16]}"
            try:
                candidate = User(**{key: value for key, value in attrs.items() if key != "password"})
                validate_password(attrs["password"], candidate)
            except DjangoValidationError as exc:
                raise serializers.ValidationError({"password": exc.messages}) from exc
        return attrs

    @sensitive_variables()
    def create(self, validated_data):
        user = User.objects.create_user(**validated_data)
        grant_plan_permissions(user)
        WorkspaceProfile.objects.create(user=user, password_change_required=True)
        return user

    def update(self, instance, validated_data):
        deactivated = instance.is_active and validated_data.get("is_active") is False
        for field, value in validated_data.items():
            setattr(instance, field, value)
        if validated_data:
            instance.save(update_fields=validated_data)
        if deactivated:
            revoke_workspace_sessions(instance)
        return instance


def account_catalog():
    return workspace_users().select_related("workspace_profile").annotate(seller_count=Count("sellers", distinct=True))


@never_cache
@sensitive_post_parameters()
@api_view(["GET", "POST"])
@permission_classes([WorkspaceAdmin])
def accounts(request):
    if request.method == "GET":
        return Response({
            "users": AccountSerializer(account_catalog().order_by("username"), many=True).data,
            "sellers": list(Seller.objects.values("id", "name", "reference", "owner_id", owner_name=F("owner__username"))),
        })
    return save_account(request)


@sensitive_variables()
def save_account(request, instance=None):
    serializer = AccountSerializer(instance, data=request.data, partial=instance is not None)
    serializer.is_valid(raise_exception=True)
    if instance and instance.pk == request.user.pk and serializer.validated_data.get("is_active") is False:
        raise PermissionDenied("Tu propia cuenta debe permanecer activa.")
    try:
        with transaction.atomic():
            if instance is None:
                lock_account_users(request.user, None)
            user = serializer.save()
    except IntegrityError:
        username = serializer.validated_data.get("username")
        if not username or not User.objects.filter(username=User.normalize_username(username)).exists():
            raise
        if "username" not in request.data:
            raise serializers.ValidationError({"email": "Ya se generó un nombre de usuario para este correo."})
        raise serializers.ValidationError({"username": "El nombre de usuario ya está ocupado."})
    return Response(AccountSerializer(account_catalog().get(pk=user.pk)).data, status=200 if instance else 201)


@never_cache
@api_view(["PATCH"])
@permission_classes([WorkspaceAdmin])
@transaction.atomic
def account(request, pk):
    user = lock_account_users(request.user, pk).get(pk)
    if not user or not workspace_users().filter(pk=pk).exists():
        raise Http404
    return save_account(request, user)


class AssignmentSerializer(serializers.Serializer):
    owner = serializers.IntegerField(min_value=1, allow_null=True)
    previous_owner = serializers.IntegerField(min_value=1, allow_null=True)


class SellerSelectionSerializer(serializers.Serializer):
    id = serializers.IntegerField(min_value=1)
    previous_owner = serializers.IntegerField(min_value=1, allow_null=True)


class BulkAssignmentSerializer(serializers.Serializer):
    owner = serializers.IntegerField(min_value=1, allow_null=True)
    sellers = SellerSelectionSerializer(many=True, allow_empty=False)

    def validate_sellers(self, rows):
        expected = {row["id"]: row["previous_owner"] for row in rows}
        if len(expected) != len(rows):
            raise serializers.ValidationError("Cada vendedor puede aparecer una sola vez.")
        return expected


@never_cache
@api_view(["PATCH"])
@permission_classes([WorkspaceAdmin])
@transaction.atomic
def assignment(request, pk):
    get_object_or_404(Seller.objects.only("id"), pk=pk)
    form = AssignmentSerializer(data=request.data)
    form.is_valid(raise_exception=True)
    owner_id = form.validated_data["owner"]
    assign_sellers(actor=request.user, owner_id=owner_id, expected_owners={pk: form.validated_data["previous_owner"]})
    return Response({"owner_id": owner_id})


@never_cache
@api_view(["PATCH"])
@permission_classes([WorkspaceAdmin])
def bulk_assignment(request):
    form = BulkAssignmentSerializer(data=request.data)
    form.is_valid(raise_exception=True)
    changed = assign_sellers(
        actor=request.user, owner_id=form.validated_data["owner"], expected_owners=form.validated_data["sellers"],
    )
    return Response({"updated_count": changed})


class AssignmentHistorySerializer(serializers.ModelSerializer):
    previous_owner = serializers.CharField(source="previous_owner.username", default=None)
    owner = serializers.CharField(source="owner.username", default=None)
    assigned_by = serializers.CharField(source="assigned_by.username")

    class Meta:
        model = SellerAssignment
        fields = ["id", "previous_owner", "owner", "assigned_by", "created_at"]


@never_cache
@api_view(["GET"])
@permission_classes([WorkspaceAdmin])
def assignment_history(request, pk):
    seller = get_object_or_404(Seller, pk=pk)
    history = seller.assignment_history.select_related("previous_owner", "owner", "assigned_by")
    paginator = PageNumberPagination()
    page = paginator.paginate_queryset(history, request)
    return paginator.get_paginated_response(AssignmentHistorySerializer(page, many=True).data)


@never_cache
@api_view(["POST"])
def finish_onboarding(request):
    WorkspaceProfile.objects.filter(user=request.user).update(onboarding_pending=False)
    return Response(status=204)
