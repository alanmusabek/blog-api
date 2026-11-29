from typing import Any

from django.db.models import Model
from rest_framework.request import Request
from rest_framework.serializers import BaseSerializer


class ValidatedSerializerMixin:
    """Check the data or answer 400."""

    def get_valid_serializer(
        self,
        serializer_class: type[BaseSerializer],
        request: Request,
        instance: Model | None = None,
        **kwargs: Any,
    ) -> BaseSerializer:
        serializer = serializer_class(
            instance,
            data=request.data,
            context={"request": request},
            **kwargs,
        )
        # Wrong data results in ValidationError
        serializer.is_valid(raise_exception=True)
        return serializer
