import json
from datetime import timedelta

from django.contrib.auth import get_user_model
from django.core.exceptions import ValidationError as ModelValidationError
from django.db import transaction
from django.db.models import Count, Prefetch, Q
from django.http import HttpResponse
from django.middleware.csrf import get_token
from django.utils import timezone
from django.utils.decorators import method_decorator
from django.utils.http import content_disposition_header
from django.views.decorators.cache import never_cache
from rest_framework import mixins, serializers, viewsets
from rest_framework.decorators import action, api_view
from rest_framework.exceptions import PermissionDenied
from rest_framework.filters import SearchFilter
from rest_framework.generics import get_object_or_404
from rest_framework.pagination import PageNumberPagination
from rest_framework.response import Response

from action_plans.models import FINAL_STATUSES, ImprovementPlan, PlanAction, PlanEvidenceAttachment, PlanMetric, PlanReview
from action_plans.concurrency import check_revision, lock_plan, previous_request, request_identity
from action_plans.serializers import MetricInputSerializer, PlanActionSerializer, PlanDetailSerializer, PlanReviewSerializer, PlanSummarySerializer, PlanWriteSerializer, model_error
from action_plans.services import close_plan, plans_with_history, visible_plans
from quality.serializers import QualityMetricSerializer
from quality.services import classify
from quality.views import latest_metrics
from sellers.models import ProfilePhoto
from sellers.models import visible_sellers, is_workspace_admin
from sellers.permissions import has_plan_permissions


class WorkspacePagination(PageNumberPagination):
    page_size = 20


def require(user, *permissions):
    if not has_plan_permissions(user, *permissions):
        raise PermissionDenied("No tienes permiso para realizar esta operación.")


def plan_request_data(request):
    if not request.content_type.startswith("multipart/form-data"):
        return request.data
    if "plan" not in request.data and not request.FILES:
        return request.data
    try:
        data = json.loads(request.data.get("plan", ""))
    except (TypeError, ValueError):
        data = None
    if not isinstance(data, dict):
        raise serializers.ValidationError("Los datos del plan deben enviarse como un objeto JSON.")
    return {**data, "evidence_files": request.FILES.getlist("evidence_files")}


def summary_plans(user):
    return visible_plans(user).select_related("seller", "responsible").annotate(
        pending_actions=Count("actions", filter=Q(actions__status__in=["pending", "in_progress"])),
    ).order_by("-created_at", "-id").prefetch_related(
        Prefetch("metrics", queryset=PlanMetric.objects.select_related("baseline__policy", "baseline__seller")),
        Prefetch("actions", queryset=PlanAction.objects.filter(status__in=["pending", "in_progress"]).order_by("due_date", "id")[:1], to_attr="pending_action_list"),
    )


@method_decorator(never_cache, name="dispatch")
class PlanViewSet(mixins.ListModelMixin, mixins.RetrieveModelMixin, mixins.CreateModelMixin, mixins.UpdateModelMixin, viewsets.GenericViewSet):
    pagination_class = WorkspacePagination
    filter_backends = [SearchFilter]
    search_fields = ["title", "seller__name", "seller__reference", "responsible__username"]
    http_method_names = ["get", "post", "patch", "delete", "head", "options"]

    def initial(self, request, *args, **kwargs):
        super().initial(request, *args, **kwargs)
        require(request.user, "view_improvementplan")

    def get_queryset(self):
        qs = summary_plans(self.request.user) if self.action == "list" else plans_with_history(visible_plans(self.request.user))
        for key in ["seller", "responsible"]:
            value = self.request.query_params.get(key)
            if value:
                if not value.isdecimal():
                    raise serializers.ValidationError({key: "Identificador inválido."})
                qs = qs.filter(**{f"{key}_id": value})
        status = self.request.query_params.get("status")
        if status == "open":
            qs = qs.exclude(status__in=FINAL_STATUSES)
        elif status == "final":
            qs = qs.filter(status__in=FINAL_STATUSES)
        elif status:
            qs = qs.filter(status=status)
        if self.request.query_params.get("review") == "due":
            qs = qs.exclude(status__in=FINAL_STATUSES).filter(Q(status="in_review") | Q(next_review_on__lte=timezone.localdate()))
        return qs

    def get_serializer_class(self):
        return PlanSummarySerializer if self.action == "list" else PlanDetailSerializer

    def render_plan(self, plan_id, status=200):
        plan = plans_with_history(visible_plans(self.request.user)).get(pk=plan_id)
        return Response(PlanDetailSerializer(plan).data, status=status)

    def check_revision(self, instance, data=None):
        try:
            check_revision(instance, (self.request.data if data is None else data).get("revision"))
        except ModelValidationError as exc:
            raise model_error(exc) from exc

    @transaction.atomic
    def create(self, request, *args, **kwargs):
        require(request.user, "add_improvementplan", "add_planmetric")
        data = plan_request_data(request)
        serializer = PlanWriteSerializer(data=data, context={"request": request})
        serializer.is_valid(raise_exception=True)
        get_object_or_404(visible_sellers(request.user).select_for_update(), pk=serializer.validated_data["seller"].pk)
        identity = request_identity(request, data=data, evidence_files=serializer.validated_data.get("evidence_files"))
        previous = previous_request(ImprovementPlan, identity)
        if previous:
            return self.render_plan(previous.pk)
        plan = serializer.save(created_by=request.user, **identity)
        return self.render_plan(plan.pk, 201)

    @transaction.atomic
    def partial_update(self, request, *args, **kwargs):
        require(request.user, "change_improvementplan")
        plan = lock_plan(request.user, kwargs["pk"])
        data = plan_request_data(request)
        self.check_revision(plan, data)
        serializer = PlanWriteSerializer(plan, data=data, partial=True, context={"request": request})
        serializer.is_valid(raise_exception=True)
        serializer.save()
        return self.render_plan(plan.pk)

    @transaction.atomic
    def destroy(self, request, pk=None):
        require(request.user, "change_improvementplan", "close_improvementplan")
        plan = lock_plan(request.user, pk)
        if plan.created_by_id != request.user.pk and not is_workspace_admin(request.user):
            raise PermissionDenied("Solo el autor o un administrador puede eliminar este plan.")
        if plan.status not in FINAL_STATUSES:
            raise serializers.ValidationError("Finaliza el plan antes de eliminarlo.")

        # Las rectificaciones protegen la revisión anterior. Borrar desde
        # la última permite conservar esa protección en las demás operaciones.
        reviews = PlanReview.objects.filter(plan_metric__plan=plan)
        while reviews.filter(rectification__isnull=True).delete()[0]:
            pass
        plan.metrics.all().delete()
        plan.actions.all().delete()
        plan.delete()  # Las capturas y los demás adjuntos se eliminan en cascada.
        return Response(status=204)

    @action(detail=True, methods=["get"], url_path=r"evidence/(?P<attachment_id>[0-9]+)")
    def evidence_attachment(self, request, pk=None, attachment_id=None):
        attachment = get_object_or_404(
            PlanEvidenceAttachment, pk=attachment_id, plan_id=pk, plan__in=visible_plans(request.user),
        )
        preview = request.query_params.get("preview") == "1" and bool(attachment.image_type)
        content_type = attachment.image_type if preview else "application/octet-stream"
        response = HttpResponse(bytes(attachment.content), content_type=content_type)
        response["Content-Disposition"] = content_disposition_header(not preview, attachment.name)
        response["Content-Length"] = attachment.size
        response["Content-Security-Policy"] = "sandbox; default-src 'none'"
        return response

    @action(detail=True, methods=["post"], url_path="actions")
    @transaction.atomic
    def add_action(self, request, pk=None):
        require(request.user, "add_planaction")
        plan = lock_plan(request.user, pk)
        identity = request_identity(request)
        previous = previous_request(PlanAction, identity)
        if previous:
            return self.render_plan(plan.pk)
        serializer = PlanActionSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        serializer.save(plan=plan, **identity)
        return self.render_plan(plan.pk, 201)

    @action(detail=True, methods=["patch"], url_path=r"actions/(?P<action_id>[0-9]+)")
    @transaction.atomic
    def edit_action(self, request, pk=None, action_id=None):
        require(request.user, "change_planaction")
        plan = lock_plan(request.user, pk)
        instance = get_object_or_404(PlanAction, plan=plan, pk=action_id)
        self.check_revision(instance)
        serializer = PlanActionSerializer(instance, data=request.data, partial=True)
        serializer.is_valid(raise_exception=True)
        serializer.save()
        return self.render_plan(plan.pk)

    @action(detail=True, methods=["post"], url_path="reviews")
    @transaction.atomic
    def add_review(self, request, pk=None):
        require(request.user, "add_planreview")
        plan = lock_plan(request.user, pk)
        serializer = PlanReviewSerializer(data=request.data, context={"plan": plan})
        serializer.is_valid(raise_exception=True)
        serializer.save(recorded_by=request.user)
        return self.render_plan(plan.pk, 201)

    @action(detail=True, methods=["post"], url_path="metrics")
    @transaction.atomic
    def add_metric(self, request, pk=None):
        require(request.user, "add_planmetric")
        plan = lock_plan(request.user, pk)
        serializer = MetricInputSerializer(data=request.data, context={"request": request})
        serializer.is_valid(raise_exception=True)
        try:
            PlanMetric.objects.create(plan=plan, **serializer.validated_data)
        except ModelValidationError as exc:
            raise model_error(exc) from exc
        return self.render_plan(plan.pk, 201)

    @action(detail=True, methods=["patch"], url_path=r"metrics/(?P<metric_id>[0-9]+)")
    @transaction.atomic
    def edit_metric(self, request, pk=None, metric_id=None):
        require(request.user, "change_planmetric")
        plan = lock_plan(request.user, pk)
        metric = get_object_or_404(PlanMetric, plan=plan, pk=metric_id)
        self.check_revision(metric)
        metric.target_value = serializers.DecimalField(max_digits=8, decimal_places=2).run_validation(request.data.get("target_value"))
        try:
            metric.save()
        except ModelValidationError as exc:
            raise model_error(exc) from exc
        return self.render_plan(plan.pk)

    @action(detail=True, methods=["post"], url_path="close")
    @transaction.atomic
    def close(self, request, pk=None):
        require(request.user, "change_improvementplan", "close_improvementplan")
        plan = lock_plan(request.user, pk)
        if request.data.get("confirm") is not True:
            raise serializers.ValidationError({"confirm": "Confirma el cierre después de revisar los resultados."})
        notes = serializers.CharField().run_validation(request.data.get("notes", ""))
        try:
            close_plan(plan_id=plan.pk, actor=request.user, notes=notes, status=request.data.get("status", "closed"), expected_revision=request.data.get("revision"))
        except ModelValidationError as exc:
            raise model_error(exc) from exc
        return self.render_plan(plan.pk)


@never_cache
@api_view(["GET"])
def workspace(request):
    user = request.user
    names = ["view_improvementplan", "add_improvementplan", "change_improvementplan", "close_improvementplan", "add_planmetric", "change_planmetric", "add_planaction", "change_planaction", "add_planreview"]
    return Response({"id": user.pk, "name": user.get_full_name() or user.username,
        "role": "ADMIN" if is_workspace_admin(user) else "AGENT",
        "onboarding_pending": getattr(getattr(user, "workspace_profile", None), "onboarding_pending", False),
        "first_name": user.first_name, "last_name": user.last_name, "email": user.email,
        "has_photo": ProfilePhoto.objects.filter(user=user).exists(),
        "username": user.username, "csrf_token": get_token(request), "today": timezone.localdate(),
        "permissions": {name: has_plan_permissions(user, name) for name in names}})


@never_cache
@api_view(["GET"])
def responsibles(request):
    require(request.user, "view_improvementplan")
    users = get_user_model().objects.filter(is_active=True)
    if not is_workspace_admin(request.user):
        users = users.filter(pk=request.user.pk)
    if request.query_params.get("search"):
        users = users.filter(username__icontains=request.query_params["search"])
    paginator = WorkspacePagination()
    page = paginator.paginate_queryset(users.order_by("username"), request)
    return paginator.get_paginated_response([{"id": user.pk, "name": user.get_full_name() or user.username} for user in page])


@never_cache
@api_view(["GET"])
def overview(request):
    today = timezone.localdate()
    sellers = visible_sellers(request.user)
    plans = visible_plans(request.user) if has_plan_permissions(request.user, "view_improvementplan") else ImprovementPlan.objects.none()
    opened = plans.exclude(status__in=FINAL_STATUSES)
    actions = PlanAction.objects.filter(plan__in=opened, status__in=["pending", "in_progress"])
    reviews = opened.filter(Q(status="in_review") | Q(next_review_on__lte=today))
    urgent = actions.filter(due_date__lte=today + timedelta(days=7)).select_related("plan__seller").order_by("due_date", "id")
    metrics = latest_metrics(sellers).select_related("seller", "policy")
    deviations = []
    affected = set()
    for metric in metrics.iterator():
        if classify(metric) in ["alarm", "suspension_threshold", "below_reference"]:
            affected.add(metric.seller_id)
            if len(deviations) < 10:
                deviations.append(metric)
    return Response({
        "today": today, "counts": {"sellers": sellers.count(), "open_plans": opened.count(), "pending_actions": actions.count(),
            "overdue_actions": actions.filter(due_date__lt=today).count(), "needs_review": reviews.count(),
            "closed_plans": plans.filter(status="closed").count(), "sellers_with_deviations": len(affected)},
        "priorities_count": urgent.count(), "priorities": [{**PlanActionSerializer(item).data,
            "plan": item.plan_id, "plan_title": item.plan.title, "seller": item.plan.seller_id, "seller_name": item.plan.seller.name} for item in urgent[:10]],
        "reviews_count": reviews.count(), "reviews": PlanSummarySerializer(summary_plans(request.user).filter(pk__in=reviews).order_by("next_review_on", "id")[:5], many=True).data,
        "deviations": QualityMetricSerializer(deviations, many=True).data,
        "recent_plans": PlanSummarySerializer(summary_plans(request.user).filter(pk__in=plans)[:5], many=True).data,
    })
