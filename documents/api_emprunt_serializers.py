
from drf_spectacular.utils import extend_schema_field
from django.db import transaction

from rest_framework import serializers

from .models import Emprunt, Exemplaire, Penalite
from .notifications import notifier_nouvelle_demande


class PenaliteSerializer(serializers.ModelSerializer):

    class Meta:
        model = Penalite
        fields = [
            "jours_retard",
            "montant",
            "date_creation",
        ]
        read_only_fields = fields


class EmpruntSerializer(serializers.ModelSerializer):

    statut_display = serializers.CharField(
        source="get_statut_display",
        read_only=True,
    )

    document_titre = serializers.CharField(
        source="exemplaire.document.titre",
        read_only=True,
    )

    code_inventaire = serializers.CharField(
        source="exemplaire.code_inventaire",
        read_only=True,
    )

    abonne_username = serializers.CharField(
        source="abonne.username",
        read_only=True,
    )

    bibliothecaire_username = serializers.CharField(
        source="bibliothecaire.username",
        read_only=True,
        allow_null=True,
    )

    penalite = serializers.SerializerMethodField()

    class Meta:
        model = Emprunt
        fields = [
            "id",
            "abonne_username",
            "document_titre",
            "code_inventaire",
            "statut",
            "statut_display",
            "date_demande",
            "date_emprunt",
            "date_limite",
            "date_retour",
            "duree_appliquee",
            "bibliothecaire_username",
            "penalite",
        ]
        read_only_fields = fields

    @extend_schema_field(PenaliteSerializer(allow_null=True))
    def get_penalite(self, obj):
        try:
            return PenaliteSerializer(obj.penalite).data
        except Penalite.DoesNotExist:
            return None


class EmpruntCreateSerializer(serializers.Serializer):

    exemplaire_id = serializers.IntegerField(
        min_value=1
    )

    def validate_exemplaire_id(self, value):

        if not Exemplaire.objects.filter(
            pk=value,
            etat=Exemplaire.Etat.DISPONIBLE,
        ).exists():
            raise serializers.ValidationError(
                "Cet exemplaire est introuvable ou indisponible."
            )

        return value

    def create(self, validated_data):

        with transaction.atomic():

            exemplaire = Exemplaire.objects.select_for_update().filter(
                pk=validated_data["exemplaire_id"]
            ).first()

            if (
                exemplaire is None
                or exemplaire.etat != Exemplaire.Etat.DISPONIBLE
            ):
                raise serializers.ValidationError({
                    "exemplaire_id": (
                        "Cet exemplaire n'est plus disponible."
                    )
                })

            emprunt = Emprunt.objects.create(
                abonne=self.context["request"].user,
                exemplaire=exemplaire,
                statut=Emprunt.Statut.DEMANDEE,
            )

            notifier_nouvelle_demande(emprunt)

            return emprunt
