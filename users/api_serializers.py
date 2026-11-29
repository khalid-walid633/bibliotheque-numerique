
from django.contrib.auth.password_validation import validate_password
from rest_framework import serializers

from .models import Utilisateur


class InscriptionSerializer(serializers.ModelSerializer):
    password = serializers.CharField(
        write_only=True,
        required=True,
        validators=[validate_password],
        style={"input_type": "password"},
    )

    class Meta:
        model = Utilisateur
        fields = [
            "id",
            "username",
            "email",
            "password",
            "first_name",
            "last_name",
            "telephone",
        ]
        read_only_fields = ["id"]

    def create(self, validated_data):
        password = validated_data.pop("password")

        utilisateur = Utilisateur.objects.create_user(
            password=password,
            role=Utilisateur.Role.ABONNE,
            **validated_data,
        )

        return utilisateur


class ProfilSerializer(serializers.ModelSerializer):
    class Meta:
        model = Utilisateur
        fields = [
            "id",
            "username",
            "email",
            "first_name",
            "last_name",
            "telephone",
            "role",
        ]
        read_only_fields = [
            "id",
            "username",
            "role",
        ]


class UtilisateurSerializer(serializers.ModelSerializer):
    role_display = serializers.CharField(
        source="get_role_display",
        read_only=True,
    )

    class Meta:
        model = Utilisateur
        fields = [
            "id",
            "username",
            "email",
            "first_name",
            "last_name",
            "telephone",
            "role",
            "role_display",
            "is_active",
            "date_joined",
        ]
        read_only_fields = [
            "id",
            "username",
            "date_joined",
        ]
