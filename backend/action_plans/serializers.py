"""API de planes: permisos de relaciones y validación del dominio en los modelos."""
from django.contrib.auth import get_user_model
from django.core.exceptions import ValidationError as ModelValidationError
from django.db import transaction
from django.db.models import Q
from django.urls import reverse
from rest_framework import serializers
from rest_framework.exceptions import APIException

from action_plans.models import ImprovementPlan, PlanAction, PlanEvidenceAttachment, PlanMetric, PlanReview
from action_plans.services import evaluate_plan
from quality.models import QualityMetric
from quality.serializers import QualityMetricSerializer
from sellers.models import is_workspace_admin, visible_sellers


def model_error(exc):
    from action_plans.concurrency import RevisionConflict
    if isinstance(exc, RevisionConflict):
        error = APIException(exc.messages[0])
        error.status_code = 409
        return error
    return serializers.ValidationError(getattr(exc, "message_dict", {"non_field_errors": exc.messages}))


class ValidatedModelSerializer(serializers.ModelSerializer):
    def create(self, validated_data):
        try:
            return super().create(validated_data)
        except ModelValidationError as exc:
            raise model_error(exc) from exc

    def update(self, instance, validated_data):
        try:
            return super().update(instance, validated_data)
        except ModelValidationError as exc:
            raise model_error(exc) from exc


class PlanActionSerializer(ValidatedModelSerializer):
    is_overdue = serializers.BooleanField(read_only=True)

    class Meta:
        model = PlanAction
        fields = ["id", "revision", "description", "kind", "responsible", "due_date", "status", "completed_on", "notes", "evidence", "is_overdue"]
        read_only_fields = ["id", "revision"]


class PlanReviewSerializer(ValidatedModelSerializer):
    recorded_by_name = serializers.CharField(source="recorded_by.username", read_only=True)

    class Meta:
        model = PlanReview
        fields = ["id", "supersedes", "correction_reason", "plan_metric", "reviewed_on", "recorded_by_name", "recorded_at", "value", "period_start", "period_end", "order_count", "comments", "assessment", "next_steps"]
        read_only_fields = ["id", "recorded_at"]
        # full_clean() aplica unicidad una vez resueltas las relaciones autorizadas.
        validators = []

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields["plan_metric"].queryset = PlanMetric.objects.filter(plan=self.context["plan"])
        self.fields["supersedes"].validators = []  # El modelo informa cómo recuperar una rectificación concurrente.
        self.fields["supersedes"].queryset = PlanReview.objects.filter(plan_metric__plan=self.context["plan"])


class MetricInputSerializer(serializers.Serializer):
    baseline = serializers.PrimaryKeyRelatedField(queryset=QualityMetric.objects.none())
    target_value = serializers.DecimalField(max_digits=8, decimal_places=2)

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        if "request" in self.context:
            self.fields["baseline"].queryset = QualityMetric.objects.filter(seller__in=visible_sellers(self.context["request"].user))


class PlanMetricSerializer(serializers.ModelSerializer):
    baseline = QualityMetricSerializer(read_only=True)

    class Meta:
        model = PlanMetric
        fields = ["id", "revision", "baseline", "target_value"]


class PlanSummarySerializer(serializers.ModelSerializer):
    seller_name = serializers.CharField(source="seller.name", read_only=True)
    seller_reference = serializers.CharField(source="seller.reference", read_only=True)
    responsible_name = serializers.CharField(source="responsible.username", read_only=True)
    metrics = PlanMetricSerializer(many=True, read_only=True)
    needs_review = serializers.BooleanField(read_only=True)
    next_action = serializers.SerializerMethodField()
    pending_actions = serializers.IntegerField(read_only=True)

    class Meta:
        model = ImprovementPlan
        fields = ["id", "revision", "seller", "seller_name", "seller_reference", "title", "objective", "status", "responsible", "responsible_name", "created_at", "due_date", "next_review_on", "needs_review", "metrics", "next_action", "pending_actions", "closure_evaluation"]

    def get_next_action(self, obj):
        actions = getattr(obj, "pending_action_list", [])
        return PlanActionSerializer(actions[0]).data if actions else None


class PlanEvidenceAttachmentSerializer(serializers.ModelSerializer):
    url = serializers.SerializerMethodField()

    class Meta:
        model = PlanEvidenceAttachment
        fields = ["id", "name", "size", "image_type", "url"]

    def get_url(self, obj):
        return reverse("plan-evidence-attachment", kwargs={"pk": obj.plan_id, "attachment_id": obj.pk})


class PlanDetailSerializer(PlanSummarySerializer):
    evidence_attachments = serializers.SerializerMethodField()
    actions = PlanActionSerializer(many=True, read_only=True)
    reviews = serializers.SerializerMethodField()
    evaluation = serializers.SerializerMethodField()

    class Meta(PlanSummarySerializer.Meta):
        fields = PlanSummarySerializer.Meta.fields + ["created_by", "problem", "root_cause", "evidence", "evidence_attachments", "period_start", "period_end", "closed_at", "closure_notes", "actions", "reviews", "evaluation"]

    def get_evidence_attachments(self, obj):
        return PlanEvidenceAttachmentSerializer(obj.evidence_attachments.defer("content"), many=True).data

    def get_evaluation(self, obj):
        return evaluate_plan(obj)

    def get_reviews(self, obj):
        reviews = [review for metric in obj.metrics.all() for review in metric.reviews.all()]
        reviews.sort(key=lambda r: (r.period_end, r.reviewed_on, r.pk), reverse=True)
        return PlanReviewSerializer(reviews, many=True, context={"plan": obj}).data


class PlanWriteSerializer(ValidatedModelSerializer):
    max_evidence_files = 5
    max_evidence_size = 4 * 1024 * 1024
    # Compatibilidad con los clientes que todavía envían el objetivo descriptivo.
    objective = serializers.CharField(required=False, allow_blank=True)
    evidence_files = serializers.ListField(
        child=serializers.FileField(max_length=255), max_length=max_evidence_files, required=False, write_only=True,
    )
    remove_evidence_ids = serializers.ListField(
        child=serializers.IntegerField(min_value=1), max_length=max_evidence_files, required=False, write_only=True,
    )
    metrics = serializers.ListField(
        child=serializers.DictField(), write_only=True, required=True, allow_empty=False,
        error_messages={"empty": "Selecciona al menos un indicador inicial para crear el plan."},
    )

    class Meta:
        model = ImprovementPlan
        fields = ["seller", "title", "problem", "period_start", "period_end", "root_cause", "evidence", "evidence_files", "remove_evidence_ids", "objective", "responsible", "due_date", "next_review_on", "status", "metrics"]
        extra_kwargs = {"period_start": {"required": False}, "period_end": {"required": False}}

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        user = self.context["request"].user
        self.fields["seller"].queryset = visible_sellers(user)
        eligible = Q(is_active=True)
        if not is_workspace_admin(user):
            eligible &= Q(pk=user.pk)
        if self.instance:
            eligible |= Q(pk=self.instance.responsible_id)
        self.fields["responsible"].queryset = get_user_model().objects.filter(eligible)

    def validate_metrics(self, values):
        serializer = MetricInputSerializer(data=values, many=True, context=self.context)
        serializer.is_valid(raise_exception=True)
        return serializer.validated_data

    def validate(self, attrs):
        if self.instance and "metrics" in attrs:
            raise serializers.ValidationError({"metrics": "Los indicadores iniciales se conservan. Crea otro plan para un nuevo diagnóstico."})
        if attrs.get("status") in ("closed", "cancelled"):
            raise serializers.ValidationError({"status": "Utiliza el cierre documentado del plan."})
        if not self.instance or {"evidence", "evidence_files", "remove_evidence_ids"}.intersection(attrs):
            self.validate_evidence_attachments(attrs)
        return attrs

    def validate_evidence_attachments(self, attrs):
        existing = dict(self.instance.evidence_attachments.values_list("id", "size")) if self.instance else {}
        removed = set(attrs.get("remove_evidence_ids", []))
        if removed.difference(existing):
            raise serializers.ValidationError({"remove_evidence_ids": "Solo puedes quitar adjuntos de este plan."})
        sizes = [size for pk, size in existing.items() if pk not in removed]
        sizes.extend(file.size for file in attrs.get("evidence_files", []))
        if len(sizes) > self.max_evidence_files:
            raise serializers.ValidationError({"evidence_files": "Puedes adjuntar hasta 5 archivos por plan."})
        if sum(sizes) > self.max_evidence_size:
            raise serializers.ValidationError({"evidence_files": "Los adjuntos del plan pueden ocupar hasta 4 MB en total."})
        evidence = attrs.get("evidence", self.instance.evidence if self.instance else "")
        if not evidence.strip() and not sizes:
            raise serializers.ValidationError({"evidence": "Describe la evidencia o adjunta al menos un archivo."})

    def save_evidence_files(self, plan, files):
        attachments = []
        for file in files:
            content = file.read()
            attachments.append(PlanEvidenceAttachment(
                plan=plan, name=file.name, size=file.size, content=content,
                image_type=PlanEvidenceAttachment.image_type_for(content),
            ))
        PlanEvidenceAttachment.objects.bulk_create(attachments)

    @transaction.atomic
    def create(self, validated_data):
        metrics = validated_data.pop("metrics")
        files = validated_data.pop("evidence_files", [])
        validated_data.pop("remove_evidence_ids", None)
        baseline = metrics[0]["baseline"]
        validated_data.setdefault("period_start", baseline.period_start)
        validated_data.setdefault("period_end", baseline.period_end)
        plan = super().create(validated_data)
        for index, metric in enumerate(metrics):
            try:
                PlanMetric.objects.create(plan=plan, **metric)
            except ModelValidationError as exc:
                raise serializers.ValidationError({"metrics": {str(index): getattr(exc, "message_dict", {"non_field_errors": exc.messages})}}) from exc
        self.save_evidence_files(plan, files)
        return plan

    @transaction.atomic
    def update(self, instance, validated_data):
        files = validated_data.pop("evidence_files", [])
        removed = validated_data.pop("remove_evidence_ids", [])
        plan = super().update(instance, validated_data)
        if removed:
            plan.evidence_attachments.filter(pk__in=removed).delete()
        self.save_evidence_files(plan, files)
        return plan
