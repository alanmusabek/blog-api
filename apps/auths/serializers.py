from typing import Any

from django.contrib.auth.password_validation import validate_password
from django.core.exceptions import ValidationError as DjangoValidationError
from rest_framework import serializers

from apps.auths.constants import EMAIL_TAKEN_MESSAGE, INVALID_CREDENTIALS_MESSAGE
from apps.auths.models import User

EMAIL_MAX_LENGTH = 254


class UserSerializer(serializers.ModelSerializer):
    """Profile"""

    # My model has second_name field, so I change it to last_name
    last_name = serializers.CharField(source="second_name", max_length=User.NAME_MAX_LENGTH)

    class Meta:
        model = User
        fields = ("id", "email", "first_name", "last_name")
        read_only_fields = ("id", "email")


class RegisterSerializer(serializers.ModelSerializer):
    last_name = serializers.CharField(source="second_name", max_length=User.NAME_MAX_LENGTH)

    email = serializers.EmailField(max_length=EMAIL_MAX_LENGTH)

    class Meta:
        model = User
        fields = ("id", "email", "first_name", "last_name", "password")
        read_only_fields = ("id",)
        extra_kwargs = {
            "password": {"write_only": True, "style": {"input_type": "password"}},
        }

    def validate_email(self, value: str) -> str:
        email = User.objects.normalize_email(value)
        if User.objects.filter(email=email).exists():
            raise serializers.ValidationError(EMAIL_TAKEN_MESSAGE)
        return email

    def validate(self, attrs: dict[str, Any]) -> dict[str, Any]:
        user = User(
            email=attrs["email"],
            first_name=attrs["first_name"],
            second_name=attrs["second_name"],
        )
        try:
            validate_password(attrs["password"], user=user)
        except DjangoValidationError as error:
            raise serializers.ValidationError({"password": list(error.messages)}) from error
        return attrs

    def create(self, validated_data: dict[str, Any]) -> User:
        return User.objects.create_user(**validated_data)


class LoginSerializer(serializers.Serializer):
    email = serializers.CharField()
    password = serializers.CharField(write_only=True, trim_whitespace=False)

    def validate(self, attrs: dict[str, Any]) -> dict[str, Any]:
        email = User.objects.normalize_email(attrs["email"])
        user = User.objects.filter(email=email).first()

        if user is None or not user.is_active or not user.check_password(attrs["password"]):
            raise serializers.ValidationError(INVALID_CREDENTIALS_MESSAGE)

        attrs["user"] = user
        return attrs
