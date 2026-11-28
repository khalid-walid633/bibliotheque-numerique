
from django.urls import reverse

from rest_framework import status
from rest_framework.test import APITestCase

from .models import Categorie, Document, Exemplaire


class DocumentAPITests(APITestCase):

    def setUp(self):

        # Création des catégories
        self.categorie_info = Categorie.objects.create(
            nom="Informatique",
            description="Documents informatiques"
        )

        self.categorie_science = Categorie.objects.create(
            nom="Sciences",
            description="Documents scientifiques"
        )

        # Création des documents
        self.document_python = Document.objects.create(
            titre="Python avance",
            auteur="Alice Martin",
            isbn="TEST-ISBN-001",
            annee_publication=2024,
            type_document=Document.TypeDocument.LIVRE,
            description="Apprentissage de Python",
            categorie=self.categorie_info
        )

        self.document_django = Document.objects.create(
            titre="Introduction Django",
            auteur="Karim Ali",
            isbn="TEST-ISBN-002",
            annee_publication=2023,
            type_document=Document.TypeDocument.ARTICLE,
            description="Développement web avec Django",
            categorie=self.categorie_info
        )

        self.document_reseaux = Document.objects.create(
            titre="Reseaux informatiques",
            auteur="Salma Benali",
            isbn="TEST-ISBN-003",
            annee_publication=2024,
            type_document=Document.TypeDocument.THESE,
            description="Introduction aux réseaux",
            categorie=self.categorie_science
        )

        # Création des exemplaires
        Exemplaire.objects.create(
            code_inventaire="TEST-EX-001",
            etat=Exemplaire.Etat.DISPONIBLE,
            document=self.document_python
        )

        Exemplaire.objects.create(
            code_inventaire="TEST-EX-002",
            etat=Exemplaire.Etat.EMPRUNTE,
            document=self.document_python
        )

        Exemplaire.objects.create(
            code_inventaire="TEST-EX-003",
            etat=Exemplaire.Etat.DISPONIBLE,
            document=self.document_django
        )

        self.url_liste = reverse("api_documents")

    # ---------------------------------
    # TEST 1 : Liste des documents
    # ---------------------------------

    def test_liste_documents(self):

        response = self.client.get(self.url_liste)

        self.assertEqual(
            response.status_code,
            status.HTTP_200_OK
        )

        self.assertEqual(response.data["count"], 3)

    # ---------------------------------
    # TEST 2 : Recherche générale
    # ---------------------------------

    def test_recherche_generale(self):

        response = self.client.get(
            self.url_liste,
            {"q": "Python"}
        )

        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.data["count"], 1)

        self.assertEqual(
            response.data["results"][0]["titre"],
            "Python avance"
        )

    # ---------------------------------
    # TEST 3 : Filtrage par auteur
    # ---------------------------------

    def test_filtrage_par_auteur(self):

        response = self.client.get(
            self.url_liste,
            {"auteur": "Karim"}
        )

        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.data["count"], 1)

    # ---------------------------------
    # TEST 4 : Filtrage par catégorie
    # ---------------------------------

    def test_filtrage_par_categorie(self):

        response = self.client.get(
            self.url_liste,
            {"categorie": "Informatique"}
        )

        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.data["count"], 2)

    # ---------------------------------
    # TEST 5 : Filtrage par année
    # ---------------------------------

    def test_filtrage_par_annee(self):

        response = self.client.get(
            self.url_liste,
            {"annee": "2024"}
        )

        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.data["count"], 2)

    # ---------------------------------
    # TEST 6 : Filtrage par type
    # ---------------------------------

    def test_filtrage_par_type(self):

        response = self.client.get(
            self.url_liste,
            {"type_document": "LIVRE"}
        )

        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.data["count"], 1)

    # ---------------------------------
    # TEST 7 : Recherche DRF
    # ---------------------------------

    def test_recherche_drf(self):

        response = self.client.get(
            self.url_liste,
            {"search": "Django"}
        )

        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.data["count"], 1)

    # ---------------------------------
    # TEST 8 : Pagination
    # ---------------------------------

    def test_pagination(self):

        response = self.client.get(
            self.url_liste,
            {"page_size": 2}
        )

        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.data["count"], 3)
        self.assertEqual(len(response.data["results"]), 2)

        self.assertIsNotNone(response.data["next"])

    # ---------------------------------
    # TEST 9 : Détail d'un document
    # ---------------------------------

    def test_detail_document(self):

        url = reverse(
            "api_document_detail",
            kwargs={"pk": self.document_python.pk}
        )

        response = self.client.get(url)

        self.assertEqual(response.status_code, 200)

        self.assertEqual(
            response.data["titre"],
            "Python avance"
        )

        self.assertEqual(
            response.data["categorie"],
            "Informatique"
        )

        self.assertEqual(
            response.data["nombre_exemplaires"],
            2
        )

        self.assertEqual(
            response.data["exemplaires_disponibles"],
            1
        )

    # ---------------------------------
    # TEST 10 : Document inexistant
    # ---------------------------------

    def test_document_inexistant(self):

        url = reverse(
            "api_document_detail",
            kwargs={"pk": 999999}
        )

        response = self.client.get(url)

        self.assertEqual(
            response.status_code,
            status.HTTP_404_NOT_FOUND
        )
