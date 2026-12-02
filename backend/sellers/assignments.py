from django.db import transaction
from rest_framework import serializers
from rest_framework.exceptions import APIException

from sellers.models import Seller, SellerAssignment
from sellers.permissions import lock_account_users, workspace_users


class AssignmentConflict(APIException):
    status_code = 409
    default_detail = "Una asignación ha cambiado. Recarga los vendedores antes de volver a guardar."


def assignment_event(seller, previous_owner_id, actor):
    return SellerAssignment(
        seller=seller, seller_reference=seller.reference, previous_owner_id=previous_owner_id,
        owner_id=seller.owner_id, assigned_by=actor,
    )


@transaction.atomic
def assign_sellers(*, actor, owner_id, expected_owners):
    users = lock_account_users(actor, owner_id)
    if owner_id is not None and (
        owner_id not in users or not workspace_users().filter(pk=owner_id, is_active=True).exists()
    ):
        raise serializers.ValidationError({"owner": "Selecciona un usuario activo del espacio de trabajo."})
    sellers = list(Seller.objects.select_for_update().filter(pk__in=expected_owners).order_by("pk"))
    if len(sellers) != len(expected_owners) or any(
        seller.owner_id != expected_owners[seller.pk] for seller in sellers
    ):
        raise AssignmentConflict()

    changed = []
    events = []
    for seller in sellers:
        previous_owner_id = seller.owner_id
        if previous_owner_id != owner_id:
            seller.owner_id = owner_id
            changed.append(seller)
            events.append(assignment_event(seller, previous_owner_id, actor))
    Seller.objects.bulk_update(changed, ["owner"])
    SellerAssignment.objects.bulk_create(events)
    return len(changed)
