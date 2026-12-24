from django.db import IntegrityError, transaction
from django.db.models import Count, Q
from django.db.models.deletion import ProtectedError
from django.utils import timezone
from django.utils.decorators import method_decorator
from django.views.decorators.cache import never_cache
from rest_framework import serializers, viewsets
from rest_framework.exceptions import PermissionDenied
from rest_framework.filters import SearchFilter
from rest_framework.generics import get_object_or_404
from rest_framework.response import Response

from quality.models import MetricCode
from sellers.assignments import assignment_event
from sellers.models import is_workspace_admin, visible_sellers
from sellers.permissions import lock_account_users
from sellers.serializers import SellerSerializer


@method_decorator(never_cache, name="dispatch")
class SellerViewSet(viewsets.ModelViewSet):
    serializer_class = SellerSerializer
    filter_backends = [SearchFilter]
    search_fields = ["name", "reference"]

    def get_queryset(self):
        qs = visible_sellers(self.request.user).select_related("owner").annotate(
            open_plans=Count("plans", filter=~Q(plans__status__in=["closed", "cancelled"])))
        if self.request.query_params.get("active_plans") == "1":
            qs = qs.filter(open_plans__gt=0)
        elif self.request.query_params.get("active_plans") == "0":
            qs = qs.filter(open_plans=0)
        return qs.order_by("name", "id")

    @transaction.atomic
    def create(self, request, *args, **kwargs):
        if not is_workspace_admin(request.user):
            raise PermissionDenied("Crear y asignar tiendas requiere administración.")
        lock_account_users(request.user, None)
        return super().create(request, *args, **kwargs)

    def perform_create(self, serializer):
        try:
            with transaction.atomic():
                seller = serializer.save(owner=self.request.user)
        except IntegrityError:
            # Otra transacción puede registrar la referencia después de validarla.
            if serializer.Meta.model.objects.filter(reference=serializer.validated_data["reference"]).exists():
                raise serializers.ValidationError({"reference": ["Ya existe un vendedor con esta referencia."]})
            raise
        assignment_event(seller, None, self.request.user).save()

    def lock_for_management(self, request, pk):
        if not is_workspace_admin(request.user):
            get_object_or_404(visible_sellers(request.user), pk=pk)
            raise PermissionDenied("Gestionar vendedores requiere administración.")
        lock_account_users(request.user, None)
        return get_object_or_404(visible_sellers(request.user).select_for_update(), pk=pk)

    @transaction.atomic
    def update(self, request, *args, **kwargs):
        seller = self.lock_for_management(request, kwargs["pk"])
        serializer = self.get_serializer(seller, data=request.data, partial=kwargs.get("partial", False))
        serializer.is_valid(raise_exception=True)
        serializer.save()
        return Response(self.get_serializer(self.get_queryset().get(pk=seller.pk)).data)

    def retrieve(self, request, *args, **kwargs):
        seller = self.get_object()
        data = self.get_serializer(seller).data
        recorded = set(seller.metrics.filter(period_start__lte=timezone.localdate(), period_end__lte=timezone.localdate()).values_list("policy__code", flat=True).distinct())
        data["missing_indicators"] = [{"code": code, "label": label} for code, label in MetricCode.choices if code not in recorded]
        return Response(data)

    @transaction.atomic
    def destroy(self, request, *args, **kwargs):
        try:
            seller = self.lock_for_management(request, kwargs["pk"])
            seller.delete()
            return Response(status=204)
        except ProtectedError:
            return Response({"detail": "El vendedor tiene indicadores o planes históricos y no puede eliminarse."}, status=409)
