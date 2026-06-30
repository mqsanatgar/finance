# apps/core/serializers.py
from rest_framework import serializers

from .utils import mask_sensitive_data


class BaseSerializer(serializers.ModelSerializer):
    """
    Base serializer with common functionality
    """

    created_at = serializers.DateTimeField(read_only=True)
    updated_at = serializers.DateTimeField(read_only=True)

    def validate(self, data):
        # Add common validations here
        return data


class SensitiveDataSerializer(serializers.ModelSerializer):
    """
    Serializer that automatically masks sensitive fields
    """

    def to_representation(self, instance):
        data = super().to_representation(instance)
        # Mask sensitive fields if needed
        sensitive_fields = getattr(self.Meta, "sensitive_fields", [])
        for field in sensitive_fields:
            if field in data and data[field]:
                data[field] = mask_sensitive_data(data[field])
        return data
