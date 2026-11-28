
from django.db.models import Count, Q

from rest_framework import generics, filters
from rest_framework.permissions import AllowAny
from rest_framework.pagination import PageNumberPagination

from .models import Document, Exemplaire
from .serializers import DocumentSerializer


class CataloguePagination(PageNumberPagination):
    page_size = 10
    page_size_query_param = "page_size"
    max_page_size = 50


class DocumentListAPIView(generics.ListAPIView):

    serializer_class = DocumentSerializer
    permission_classes = [AllowAny]
    pagination_class = CataloguePagination

    filter_backends = [
        filters.SearchFilter,
        filters.OrderingFilter,
    ]

    search_fields = [
        "titre",
        "auteur",
        "isbn",
        "categorie__nom",
    ]

    ordering_fields = [
        "titre",
        "annee_publication",
    ]

    ordering = ["id"]

    def get_queryset(self):

        queryset = Document.objects.select_related(
            "categorie"
        ).annotate(
            nombre_exemplaires=Count("exemplaires"),
            exemplaires_disponibles=Count(
                "exemplaires",
                filter=Q(
                    exemplaires__etat=Exemplaire.Etat.DISPONIBLE
                )
            )
        )

        # Recherche générale avec le paramètre q
        recherche = self.request.query_params.get("q")

        if recherche:
            queryset = queryset.filter(
                Q(titre__icontains=recherche)
                | Q(auteur__icontains=recherche)
                | Q(isbn__icontains=recherche)
                | Q(categorie__nom__icontains=recherche)
            )

        # Filtrage par auteur
        auteur = self.request.query_params.get("auteur")

        if auteur:
            queryset = queryset.filter(
                auteur__icontains=auteur
            )

        # Filtrage par catégorie
        categorie = self.request.query_params.get("categorie")

        if categorie:
            queryset = queryset.filter(
                categorie__nom__icontains=categorie
            )

        # Filtrage par identifiant de catégorie
        categorie_id = self.request.query_params.get("categorie_id")

        if categorie_id and categorie_id.isdigit():
            queryset = queryset.filter(
                categorie_id=int(categorie_id)
            )

        # Filtrage par année de publication
        annee = self.request.query_params.get("annee")

        if annee and annee.isdigit():
            queryset = queryset.filter(
                annee_publication=int(annee)
            )

        # Filtrage par type de document
        type_document = self.request.query_params.get(
            "type_document"
        )

        if type_document:
            queryset = queryset.filter(
                type_document__iexact=type_document
            )

        return queryset.distinct()


class DocumentDetailAPIView(generics.RetrieveAPIView):

    queryset = Document.objects.select_related(
        "categorie"
    ).annotate(
        nombre_exemplaires=Count("exemplaires"),
        exemplaires_disponibles=Count(
            "exemplaires",
            filter=Q(
                exemplaires__etat=Exemplaire.Etat.DISPONIBLE
            )
        )
    )

    serializer_class = DocumentSerializer
    permission_classes = [AllowAny]
