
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

        return Utilisateur.objects.create_user(
            password=password,
            role=Utilisateur.Role.ABONNE,
            **validated_data,
        )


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

    def validate_role(self, value):
        request = self.context.get("request")

        if request and request.user.pk == self.instance.pk:
            if value != Utilisateur.Role.ADMIN:
                raise serializers.ValidationError(
                    "Vous ne pouvez pas modifier votre propre rôle."
                )

        return value

    def validate_is_active(self, value):
        request = self.context.get("request")

        if request and request.user.pk == self.instance.pk and not value:
            raise serializers.ValidationError(
                "Vous ne pouvez pas désactiver votre propre compte."
            )

        return value


class ChangementMotDePasseSerializer(serializers.Serializer):
    ancien_mot_de_passe = serializers.CharField(
        write_only=True,
        required=True,
        style={"input_type": "password"},
    )

    nouveau_mot_de_passe = serializers.CharField(
        write_only=True,
        required=True,
        validators=[validate_password],
        style={"input_type": "password"},
    )

    confirmation_mot_de_passe = serializers.CharField(
        write_only=True,
        required=True,
        style={"input_type": "password"},
    )

    def validate_ancien_mot_de_passe(self, value):
        user = self.context["request"].user

        if not user.check_password(value):
            raise serializers.ValidationError(
                "L'ancien mot de passe est incorrect."
            )

        return value

    def validate(self, attrs):
        nouveau = attrs["nouveau_mot_de_passe"]
        confirmation = attrs["confirmation_mot_de_passe"]

        if nouveau != confirmation:
            raise serializers.ValidationError({
                "confirmation_mot_de_passe":
                    "Les deux mots de passe ne correspondent pas."
            })

        validate_password(nouveau, user=self.context["request"].user)

        return attrs

    def save(self, **kwargs):
        user = self.context["request"].user

        user.set_password(self.validated_data["nouveau_mot_de_passe"])
        user.save(update_fields=["password"])

        return user
