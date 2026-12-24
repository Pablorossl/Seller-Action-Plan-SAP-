from rest_framework import serializers
from sellers.models import Seller


class SellerSerializer(serializers.ModelSerializer):
    owner_name = serializers.CharField(source="owner.username", read_only=True, default=None)
    open_plans = serializers.IntegerField(read_only=True)

    class Meta:
        model = Seller
        fields = ["id", "name", "reference", "created_at", "owner_name", "open_plans"]
        extra_kwargs = {
            "reference": {"error_messages": {"unique": "Ya existe un vendedor con esta referencia."}},
        }
        read_only_fields = ["id", "created_at"]
