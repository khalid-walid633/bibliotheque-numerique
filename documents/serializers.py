
from rest_framework import serializers

from .models import Document


class DocumentSerializer(serializers.ModelSerializer):

    categorie = serializers.CharField(
        source="categorie.nom",
        read_only=True
    )

    type_document_display = serializers.CharField(
        source="get_type_document_display",
        read_only=True
    )

    image = serializers.ImageField(
        read_only=True
    )

    nombre_exemplaires = serializers.IntegerField(
        read_only=True
    )

    exemplaires_disponibles = serializers.IntegerField(
        read_only=True
    )

    class Meta:
        model = Document

        fields = [
            "id",
            "titre",
            "auteur",
            "isbn",
            "annee_publication",
            "type_document",
            "type_document_display",
            "description",
            "categorie",
            "image",
            "nombre_exemplaires",
            "exemplaires_disponibles",
        ]
