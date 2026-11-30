from django.test import TestCase
from datetime import timedelta
from decimal import Decimal

from django.contrib.auth import get_user_model
from django.urls import reverse
from django.utils import timezone

from rest_framework import status
from rest_framework.test import APITestCase

from .models import (
    Categorie,
    Document,
    Exemplaire,
    Emprunt,
    Penalite,
    ParametresBibliotheque,
)
from django.core.cache import cache


User = get_user_model()


# ============================================================
# TESTS API DU CATALOGUE
# ============================================================

class DocumentAPITests(APITestCase):

    def setUp(self):

        self.categorie_info = Categorie.objects.create(
            nom="Informatique",
            description="Documents informatiques"
        )

        self.categorie_science = Categorie.objects.create(
            nom="Sciences",
            description="Documents scientifiques"
        )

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

    def test_liste_documents(self):

        response = self.client.get(self.url_liste)

        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.data["count"], 3)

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

    def test_filtrage_par_auteur(self):

        response = self.client.get(
            self.url_liste,
            {"auteur": "Karim"}
        )

        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.data["count"], 1)

    def test_filtrage_par_categorie(self):

        response = self.client.get(
            self.url_liste,
            {"categorie": "Informatique"}
        )

        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.data["count"], 2)

    def test_filtrage_par_annee(self):

        response = self.client.get(
            self.url_liste,
            {"annee": "2024"}
        )

        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.data["count"], 2)

    def test_filtrage_par_type(self):

        response = self.client.get(
            self.url_liste,
            {"type_document": "LIVRE"}
        )

        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.data["count"], 1)

    def test_recherche_drf(self):

        response = self.client.get(
            self.url_liste,
            {"search": "Django"}
        )

        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.data["count"], 1)

    def test_pagination(self):

        response = self.client.get(
            self.url_liste,
            {"page_size": 2}
        )

        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.data["count"], 3)
        self.assertEqual(len(response.data["results"]), 2)
        self.assertIsNotNone(response.data["next"])

    def test_detail_document(self):

        url = reverse(
            "api_document_detail",
            kwargs={"pk": self.document_python.pk}
        )

        response = self.client.get(url)

        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.data["titre"], "Python avance")
        self.assertEqual(response.data["categorie"], "Informatique")
        self.assertEqual(response.data["nombre_exemplaires"], 2)
        self.assertEqual(response.data["exemplaires_disponibles"], 1)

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


# ============================================================
# TESTS API DES EMPRUNTS
# ============================================================

class EmpruntAPITests(APITestCase):

    def setUp(self):

        # ----------------------------------------------------
        # 1. Création des utilisateurs
        # ----------------------------------------------------

        self.abonne = User.objects.create_user(
            username="abonne_test",
            email="abonne_test@example.com",
            password="TestPassword123!",
            role="ABONNE"
        )

        self.autre_abonne = User.objects.create_user(
            username="autre_abonne",
            email="autre_abonne@example.com",
            password="TestPassword123!",
            role="ABONNE"
        )

        self.admin = User.objects.create_user(
            username="admin_test",
            email="admin_test@example.com",
            password="TestPassword123!",
            role="ADMIN"
        )

        self.bibliothecaire = User.objects.create_user(
            username="biblio_test",
            email="biblio_test@example.com",
            password="TestPassword123!",
            role="BIBLIOTHECAIRE"
        )

        # ----------------------------------------------------
        # 2. Création d'une catégorie et d'un document
        # ----------------------------------------------------

        self.categorie = Categorie.objects.create(
            nom="Informatique",
            description="Documents informatiques"
        )

        self.document = Document.objects.create(
            titre="Django pour débutants",
            auteur="Ahmed Karim",
            isbn="TEST-EMPRUNT-001",
            annee_publication=2025,
            type_document=Document.TypeDocument.LIVRE,
            description="Apprentissage de Django",
            categorie=self.categorie
        )

        # ----------------------------------------------------
        # 3. Création des exemplaires
        # ----------------------------------------------------

        self.exemplaire = Exemplaire.objects.create(
            code_inventaire="TEST-EMPRUNT-EX-001",
            etat=Exemplaire.Etat.DISPONIBLE,
            document=self.document
        )

        self.exemplaire_indisponible = Exemplaire.objects.create(
            code_inventaire="TEST-EMPRUNT-EX-002",
            etat=Exemplaire.Etat.EMPRUNTE,
            document=self.document
        )

        # ----------------------------------------------------
        # 4. Configuration de la bibliothèque
        # ----------------------------------------------------

        ParametresBibliotheque.objects.create(
            duree_emprunt=21,
            tarif_penalite=Decimal("3.50")
        )

        # ----------------------------------------------------
        # 5. URLs de l'API
        # ----------------------------------------------------

        self.url_liste = reverse("api_emprunts")

        self.url_demande = reverse("api_demander_emprunt")

    # --------------------------------------------------------
    # TEST 1 : Un abonné peut demander un exemplaire disponible
    # --------------------------------------------------------

    def test_abonne_peut_demander_emprunt(self):

        self.client.force_authenticate(user=self.abonne)

        response = self.client.post(
            self.url_demande,
            {
                "exemplaire_id": self.exemplaire.id
            },
            format="json"
        )

        self.assertEqual(
            response.status_code,
            status.HTTP_201_CREATED
        )

        self.assertEqual(
            response.data["statut"],
            Emprunt.Statut.DEMANDEE
        )

        emprunt = Emprunt.objects.get(
            abonne=self.abonne,
            exemplaire=self.exemplaire
        )

        self.assertEqual(
            emprunt.statut,
            Emprunt.Statut.DEMANDEE
        )

    # --------------------------------------------------------
    # TEST 2 : Impossible de demander un exemplaire indisponible
    # --------------------------------------------------------

    def test_demande_exemplaire_indisponible(self):

        self.client.force_authenticate(user=self.abonne)

        response = self.client.post(
            self.url_demande,
            {
                "exemplaire_id": self.exemplaire_indisponible.id
            },
            format="json"
        )

        self.assertEqual(
            response.status_code,
            status.HTTP_400_BAD_REQUEST
        )

    # --------------------------------------------------------
    # TEST 3 : Seul un abonné peut demander un emprunt
    # --------------------------------------------------------

    def test_personnel_ne_peut_pas_demander_emprunt(self):

        self.client.force_authenticate(user=self.admin)

        response = self.client.post(
            self.url_demande,
            {
                "exemplaire_id": self.exemplaire.id
            },
            format="json"
        )

        self.assertEqual(
            response.status_code,
            status.HTTP_403_FORBIDDEN
        )

    # --------------------------------------------------------
    # TEST 4 : Un abonné voit uniquement ses emprunts
    # --------------------------------------------------------

    def test_abonne_ne_voit_que_ses_emprunts(self):

        Emprunt.objects.create(
            abonne=self.abonne,
            exemplaire=self.exemplaire
        )

        Emprunt.objects.create(
            abonne=self.autre_abonne,
            exemplaire=self.exemplaire_indisponible
        )

        self.client.force_authenticate(user=self.abonne)

        response = self.client.get(self.url_liste)

        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.data["count"], 1)

        self.assertEqual(
            response.data["results"][0]["abonne_username"],
            self.abonne.username
        )

    # --------------------------------------------------------
    # TEST 5 : Un abonné ne consulte pas l'emprunt d'un autre
    # --------------------------------------------------------

    def test_abonne_ne_peut_pas_consulter_emprunt_autre(self):

        emprunt = Emprunt.objects.create(
            abonne=self.autre_abonne,
            exemplaire=self.exemplaire_indisponible
        )

        url = reverse(
            "api_emprunt_detail",
            kwargs={"pk": emprunt.pk}
        )

        self.client.force_authenticate(user=self.abonne)

        response = self.client.get(url)

        self.assertEqual(
            response.status_code,
            status.HTTP_404_NOT_FOUND
        )

    # --------------------------------------------------------
    # TEST 6 : Le personnel peut accepter une demande
    # --------------------------------------------------------

    def test_personnel_peut_accepter_emprunt(self):

        emprunt = Emprunt.objects.create(
            abonne=self.abonne,
            exemplaire=self.exemplaire,
            statut=Emprunt.Statut.DEMANDEE
        )

        url = reverse(
            "api_accepter_emprunt",
            kwargs={"pk": emprunt.pk}
        )

        self.client.force_authenticate(user=self.admin)

        response = self.client.post(url, {}, format="json")

        self.assertEqual(response.status_code, 200)

        emprunt.refresh_from_db()
        self.exemplaire.refresh_from_db()

        self.assertEqual(
            emprunt.statut,
            Emprunt.Statut.EN_COURS
        )

        self.assertEqual(
            self.exemplaire.etat,
            Exemplaire.Etat.EMPRUNTE
        )

        self.assertIsNotNone(emprunt.date_limite)

        self.assertEqual(emprunt.duree_appliquee, 21)

        self.assertEqual(
            emprunt.bibliothecaire,
            self.admin
        )

    # --------------------------------------------------------
    # TEST 7 : Le personnel peut refuser une demande
    # --------------------------------------------------------

    def test_personnel_peut_refuser_emprunt(self):

        emprunt = Emprunt.objects.create(
            abonne=self.abonne,
            exemplaire=self.exemplaire,
            statut=Emprunt.Statut.DEMANDEE
        )

        url = reverse(
            "api_refuser_emprunt",
            kwargs={"pk": emprunt.pk}
        )

        self.client.force_authenticate(user=self.bibliothecaire)

        response = self.client.post(url, {}, format="json")

        self.assertEqual(response.status_code, 200)

        emprunt.refresh_from_db()

        self.assertEqual(
            emprunt.statut,
            Emprunt.Statut.REFUSEE
        )

        self.assertEqual(
            emprunt.bibliothecaire,
            self.bibliothecaire
        )

    # --------------------------------------------------------
    # TEST 8 : Un abonné ne peut pas accepter une demande
    # --------------------------------------------------------

    def test_abonne_ne_peut_pas_accepter_emprunt(self):

        emprunt = Emprunt.objects.create(
            abonne=self.abonne,
            exemplaire=self.exemplaire,
            statut=Emprunt.Statut.DEMANDEE
        )

        url = reverse(
            "api_accepter_emprunt",
            kwargs={"pk": emprunt.pk}
        )

        self.client.force_authenticate(user=self.abonne)

        response = self.client.post(url, {}, format="json")

        self.assertEqual(
            response.status_code,
            status.HTTP_403_FORBIDDEN
        )

    # --------------------------------------------------------
    # TEST 9 : Le retour libère l'exemplaire sans pénalité
    # --------------------------------------------------------

    def test_retour_emprunt_sans_retard(self):

        emprunt = Emprunt.objects.create(
            abonne=self.abonne,
            exemplaire=self.exemplaire,
            statut=Emprunt.Statut.EN_COURS,
            date_emprunt=timezone.now(),
            date_limite=timezone.localdate() + timedelta(days=5),
            duree_appliquee=21
        )

        self.exemplaire.etat = Exemplaire.Etat.EMPRUNTE
        self.exemplaire.save(update_fields=["etat"])

        url = reverse(
            "api_retour_emprunt",
            kwargs={"pk": emprunt.pk}
        )

        self.client.force_authenticate(user=self.bibliothecaire)

        response = self.client.post(url, {}, format="json")

        self.assertEqual(response.status_code, 200)

        emprunt.refresh_from_db()
        self.exemplaire.refresh_from_db()

        self.assertEqual(
            emprunt.statut,
            Emprunt.Statut.TERMINEE
        )

        self.assertEqual(
            self.exemplaire.etat,
            Exemplaire.Etat.DISPONIBLE
        )

        self.assertFalse(
            Penalite.objects.filter(emprunt=emprunt).exists()
        )

    # --------------------------------------------------------
    # TEST 10 : Le retour avec retard crée une pénalité
    # --------------------------------------------------------

    def test_retour_emprunt_avec_penalite(self):

        emprunt = Emprunt.objects.create(
            abonne=self.abonne,
            exemplaire=self.exemplaire,
            statut=Emprunt.Statut.EN_COURS,
            date_emprunt=timezone.now(),
            date_limite=timezone.localdate() - timedelta(days=3),
            duree_appliquee=21
        )

        self.exemplaire.etat = Exemplaire.Etat.EMPRUNTE
        self.exemplaire.save(update_fields=["etat"])

        url = reverse(
            "api_retour_emprunt",
            kwargs={"pk": emprunt.pk}
        )

        self.client.force_authenticate(user=self.bibliothecaire)

        response = self.client.post(url, {}, format="json")

        self.assertEqual(response.status_code, 200)

        emprunt.refresh_from_db()

        penalite = Penalite.objects.get(emprunt=emprunt)

        self.assertEqual(
            penalite.jours_retard,
            3
        )

        self.assertEqual(
            penalite.montant,
            Decimal("10.50")
        )

        self.assertEqual(
            emprunt.statut,
            Emprunt.Statut.TERMINEE
        )
    
    # --------------------------------------------------------
    # TEST 11 : Empêcher l'usurpation d'identité
    # --------------------------------------------------------

    def test_abonne_ne_peut_pas_creer_emprunt_pour_autrui(self):

        self.client.force_authenticate(user=self.abonne)

        response = self.client.post(
            self.url_demande,
            {
                "exemplaire_id": self.exemplaire.id,
                "abonne": self.autre_abonne.id,
            },
            format="json",
        )

        self.assertEqual(
            response.status_code,
            status.HTTP_201_CREATED,
        )

        emprunt = Emprunt.objects.get(
            exemplaire=self.exemplaire,
        )

        self.assertEqual(emprunt.abonne, self.abonne)
        self.assertNotEqual(emprunt.abonne, self.autre_abonne)

    # --------------------------------------------------------
    # TEST 12 : Refuser un rôle inconnu dans la liste
    # --------------------------------------------------------

    def test_utilisateur_role_invalide_ne_peut_pas_lister_emprunts(self):

        utilisateur = User.objects.create_user(
            username="role_invalide",
            email="role_invalide@example.com",
            password="TestPassword123!",
            role="INCONNU",
        )

        self.client.force_authenticate(user=utilisateur)

        response = self.client.get(self.url_liste)

        self.assertEqual(
            response.status_code,
            status.HTTP_403_FORBIDDEN,
        )

    # --------------------------------------------------------
    # TEST 13 : Refuser un rôle inconnu dans le détail
    # --------------------------------------------------------

    def test_utilisateur_role_invalide_ne_peut_pas_voir_detail(self):

        utilisateur = User.objects.create_user(
            username="role_invalide_detail",
            email="role_invalide_detail@example.com",
            password="TestPassword123!",
            role="INCONNU",
        )

        emprunt = Emprunt.objects.create(
            abonne=utilisateur,
            exemplaire=self.exemplaire,
        )

        url = reverse(
            "api_emprunt_detail",
            kwargs={"pk": emprunt.pk},
        )

        self.client.force_authenticate(user=utilisateur)

        response = self.client.get(url)

        self.assertEqual(
            response.status_code,
            status.HTTP_403_FORBIDDEN,
        )
    


# ============================================================
# TESTS AUTHENTIFICATION JWT
# ============================================================

class JWTAuthenticationAPITests(APITestCase):

    def setUp(self):
        # Réinitialiser le cache avant chaque test
        cache.clear()

        self.password = "TestPassword123!"

        self.abonne = get_user_model().objects.create_user(
            username="jwt_abonne",
            email="jwt_abonne@example.com",
            password=self.password,
            role="ABONNE",
        )

        self.url_obtenir_token = reverse("api_token_obtain_pair")
        self.url_renouveler_token = reverse("api_token_refresh")
        self.url_liste_emprunts = reverse("api_emprunts")
        self.url_deconnexion = reverse("api_token_blacklist")

    # --------------------------------------------------------
    # MÉTHODE UTILITAIRE
    # --------------------------------------------------------

    def obtenir_refresh_token(self):
        response = self.client.post(
            self.url_obtenir_token,
            {
                "username": self.abonne.username,
                "password": self.password,
            },
            format="json",
        )

        self.assertEqual(
            response.status_code,
            status.HTTP_200_OK,
        )

        return response.data["refresh"]

    # --------------------------------------------------------
    # TEST 1 : Connexion JWT réussie
    # --------------------------------------------------------

    def test_connexion_jwt_reussie(self):
        response = self.client.post(
            self.url_obtenir_token,
            {
                "username": self.abonne.username,
                "password": self.password,
            },
            format="json",
        )

        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertIn("access", response.data)
        self.assertIn("refresh", response.data)

    # --------------------------------------------------------
    # TEST 2 : Mauvais mot de passe
    # --------------------------------------------------------

    def test_connexion_jwt_mauvais_mot_de_passe(self):
        response = self.client.post(
            self.url_obtenir_token,
            {
                "username": self.abonne.username,
                "password": "MotDePasseIncorrect",
            },
            format="json",
        )

        self.assertEqual(
            response.status_code,
            status.HTTP_401_UNAUTHORIZED,
        )

    # --------------------------------------------------------
    # TEST 3 : Renouvellement du access token
    # --------------------------------------------------------

    def test_renouvellement_access_token(self):
        refresh_token = self.obtenir_refresh_token()

        response = self.client.post(
            self.url_renouveler_token,
            {"refresh": refresh_token},
            format="json",
        )

        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertIn("access", response.data)

    # --------------------------------------------------------
    # TEST 4 : Accès à l'API avec un access token
    # --------------------------------------------------------

    def test_access_token_accede_aux_emprunts(self):
        connexion = self.client.post(
            self.url_obtenir_token,
            {
                "username": self.abonne.username,
                "password": self.password,
            },
            format="json",
        )

        self.assertEqual(connexion.status_code, status.HTTP_200_OK)

        access_token = connexion.data["access"]

        self.client.credentials(
            HTTP_AUTHORIZATION=f"Bearer {access_token}"
        )

        response = self.client.get(self.url_liste_emprunts)

        self.assertEqual(response.status_code, status.HTTP_200_OK)

    # --------------------------------------------------------
    # TEST 5 : Refus sans authentification
    # --------------------------------------------------------

    def test_api_emprunts_refuse_utilisateur_non_authentifie(self):
        response = self.client.get(self.url_liste_emprunts)

        self.assertEqual(
            response.status_code,
            status.HTTP_401_UNAUTHORIZED,
        )

    # --------------------------------------------------------
    # TEST 6 : Déconnexion et invalidation du refresh token
    # --------------------------------------------------------

    def test_deconnexion_jwt_invalide_refresh_token(self):
        refresh_token = self.obtenir_refresh_token()

        deconnexion = self.client.post(
            self.url_deconnexion,
            {"refresh": refresh_token},
            format="json",
        )

        self.assertEqual(
            deconnexion.status_code,
            status.HTTP_200_OK,
        )

        renouvellement = self.client.post(
            self.url_renouveler_token,
            {"refresh": refresh_token},
            format="json",
        )

        self.assertEqual(
            renouvellement.status_code,
            status.HTTP_401_UNAUTHORIZED,
        )

    # --------------------------------------------------------
    # TEST 7 : Limitation des tentatives de connexion
    # --------------------------------------------------------

    def test_limitation_tentatives_connexion_jwt(self):
        for numero in range(5):
            response = self.client.post(
                self.url_obtenir_token,
                {
                    "username": self.abonne.username,
                    "password": self.password,
                },
                format="json",
            )

            self.assertEqual(
                response.status_code,
                status.HTTP_200_OK,
                f"Tentative {numero + 1} refusée prématurément.",
            )

        sixieme_tentative = self.client.post(
            self.url_obtenir_token,
            {
                "username": self.abonne.username,
                "password": self.password,
            },
            format="json",
        )

        self.assertEqual(
            sixieme_tentative.status_code,
            status.HTTP_429_TOO_MANY_REQUESTS,
        )

    # --------------------------------------------------------
    # TEST 8 : Limitation des renouvellements
    # --------------------------------------------------------

    def test_limitation_renouvellement_jwt(self):
        refresh_token = self.obtenir_refresh_token()

        for numero in range(30):
            response = self.client.post(
                self.url_renouveler_token,
                {"refresh": refresh_token},
                format="json",
            )

            self.assertEqual(
                response.status_code,
                status.HTTP_200_OK,
                f"Renouvellement {numero + 1} refusé prématurément.",
            )

        trente_et_unieme = self.client.post(
            self.url_renouveler_token,
            {"refresh": refresh_token},
            format="json",
        )

        self.assertEqual(
            trente_et_unieme.status_code,
            status.HTTP_429_TOO_MANY_REQUESTS,
        )

    # --------------------------------------------------------
    # TEST 9 : Limitation des déconnexions
    # --------------------------------------------------------

    def test_limitation_deconnexion_jwt(self):
        refresh_token = self.obtenir_refresh_token()

        for numero in range(10):
            self.client.post(
                self.url_deconnexion,
                {"refresh": refresh_token},
                format="json",
            )

        onzieme_tentative = self.client.post(
            self.url_deconnexion,
            {"refresh": refresh_token},
            format="json",
        )

        self.assertEqual(
            onzieme_tentative.status_code,
            status.HTTP_429_TOO_MANY_REQUESTS,
        )

# ============================================================
# TESTS API DES NOTIFICATIONS
# ============================================================

class NotificationAPITests(APITestCase):

    def setUp(self):

        from .models import Notification

        self.Notification = Notification

        self.abonne = User.objects.create_user(
            username="notif_abonne",
            email="notif_abonne@example.com",
            password="TestPassword123!",
            role="ABONNE",
        )

        self.autre_abonne = User.objects.create_user(
            username="notif_autre",
            email="notif_autre@example.com",
            password="TestPassword123!",
            role="ABONNE",
        )

        self.admin = User.objects.create_user(
            username="notif_admin",
            email="notif_admin@example.com",
            password="TestPassword123!",
            role="ADMIN",
        )

        self.bibliothecaire = User.objects.create_user(
            username="notif_biblio",
            email="notif_biblio@example.com",
            password="TestPassword123!",
            role="BIBLIOTHECAIRE",
        )

        self.categorie = Categorie.objects.create(
            nom="Categorie notifications",
            description="Categorie pour les tests",
        )

        self.document = Document.objects.create(
            titre="Django et les notifications",
            auteur="Auteur Test",
            isbn="NOTIF-ISBN-001",
            annee_publication=2025,
            type_document=Document.TypeDocument.LIVRE,
            description="Document de test",
            categorie=self.categorie,
        )

        self.exemplaire = Exemplaire.objects.create(
            code_inventaire="NOTIF-EX-001",
            etat=Exemplaire.Etat.DISPONIBLE,
            document=self.document,
        )

        self.exemplaire_2 = Exemplaire.objects.create(
            code_inventaire="NOTIF-EX-002",
            etat=Exemplaire.Etat.DISPONIBLE,
            document=self.document,
        )

        ParametresBibliotheque.objects.create(
            duree_emprunt=14,
            tarif_penalite=Decimal("2.00"),
        )

        self.url_liste = reverse("api_notifications")
        self.url_non_lues = reverse("api_notifications_non_lues")
        self.url_tout_lu = reverse("api_notifications_tout_marquer_lu")

    def creer_emprunt(
        self,
        abonne=None,
        exemplaire=None,
        statut=None,
        date_limite=None,
    ):

        return Emprunt.objects.create(
            abonne=abonne or self.abonne,
            exemplaire=exemplaire or self.exemplaire,
            statut=statut or Emprunt.Statut.DEMANDEE,
            date_emprunt=timezone.now(),
            date_limite=date_limite,
            duree_appliquee=14,
        )

    def creer_notification(
        self,
        destinataire=None,
        emprunt=None,
        type_notification=None,
        est_lue=False,
    ):

        return self.Notification.objects.create(
            destinataire=destinataire or self.abonne,
            emprunt=emprunt or self.creer_emprunt(),
            type_notification=(
                type_notification
                or self.Notification.TypeNotification.DEMANDE
            ),
            titre="Notification de test",
            message="Message de test",
            est_lue=est_lue,
            date_lecture=timezone.now() if est_lue else None,
        )

    # --------------------------------------------------------
    # TEST 1 : Une demande notifie le personnel
    # --------------------------------------------------------

    def test_nouvelle_demande_notifie_le_personnel(self):

        self.client.force_authenticate(user=self.abonne)

        response = self.client.post(
            reverse("api_demander_emprunt"),
            {"exemplaire_id": self.exemplaire.pk},
            format="json",
        )

        self.assertEqual(
            response.status_code,
            status.HTTP_201_CREATED,
        )

        notifications = self.Notification.objects.filter(
            type_notification=self.Notification.TypeNotification.DEMANDE,
        )

        self.assertEqual(notifications.count(), 2)

        self.assertTrue(
            notifications.filter(destinataire=self.admin).exists()
        )

        self.assertTrue(
            notifications.filter(
                destinataire=self.bibliothecaire
            ).exists()
        )

        self.assertFalse(
            notifications.filter(
                destinataire=self.autre_abonne
            ).exists()
        )

    # --------------------------------------------------------
    # TEST 2 : L'acceptation notifie le bon abonne
    # --------------------------------------------------------

    def test_acceptation_notifie_abonne(self):

        emprunt = self.creer_emprunt()

        self.client.force_authenticate(user=self.admin)

        response = self.client.post(
            reverse(
                "api_accepter_emprunt",
                kwargs={"pk": emprunt.pk},
            ),
            {},
            format="json",
        )

        self.assertEqual(response.status_code, 200)

        notification = self.Notification.objects.get(
            emprunt=emprunt,
            type_notification=self.Notification.TypeNotification.ACCEPTEE,
        )

        self.assertEqual(notification.destinataire, self.abonne)

        self.assertFalse(
            self.Notification.objects.filter(
                emprunt=emprunt,
                destinataire=self.autre_abonne,
            ).exists()
        )

    # --------------------------------------------------------
    # TEST 3 : Le refus notifie le bon abonne
    # --------------------------------------------------------

    def test_refus_notifie_abonne(self):

        emprunt = self.creer_emprunt()

        self.client.force_authenticate(user=self.bibliothecaire)

        response = self.client.post(
            reverse(
                "api_refuser_emprunt",
                kwargs={"pk": emprunt.pk},
            ),
            {},
            format="json",
        )

        self.assertEqual(response.status_code, 200)

        notification = self.Notification.objects.get(
            emprunt=emprunt,
            type_notification=self.Notification.TypeNotification.REFUSEE,
        )

        self.assertEqual(notification.destinataire, self.abonne)

    # --------------------------------------------------------
    # TEST 4 : Le retour notifie l'abonne
    # --------------------------------------------------------

    def test_retour_notifie_abonne(self):

        emprunt = self.creer_emprunt(
            statut=Emprunt.Statut.EN_COURS,
            date_limite=timezone.localdate() + timedelta(days=5),
        )

        self.exemplaire.etat = Exemplaire.Etat.EMPRUNTE
        self.exemplaire.save(update_fields=["etat"])

        self.client.force_authenticate(user=self.bibliothecaire)

        response = self.client.post(
            reverse(
                "api_retour_emprunt",
                kwargs={"pk": emprunt.pk},
            ),
            {},
            format="json",
        )

        self.assertEqual(response.status_code, 200)

        notification = self.Notification.objects.get(
            emprunt=emprunt,
            type_notification=self.Notification.TypeNotification.RETOUR,
        )

        self.assertEqual(notification.destinataire, self.abonne)

    # --------------------------------------------------------
    # TEST 5 : Un utilisateur voit uniquement ses notifications
    # --------------------------------------------------------

    def test_liste_limitee_aux_notifications_personnelles(self):

        emprunt = self.creer_emprunt()

        self.creer_notification(
            destinataire=self.abonne,
            emprunt=emprunt,
        )

        self.creer_notification(
            destinataire=self.autre_abonne,
            emprunt=emprunt,
        )

        self.client.force_authenticate(user=self.abonne)

        response = self.client.get(self.url_liste)

        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.data["count"], 1)

        self.assertEqual(
            response.data["results"][0]["titre"],
            "Notification de test",
        )

    # --------------------------------------------------------
    # TEST 6 : Filtrer les notifications non lues
    # --------------------------------------------------------

    def test_filtrage_notifications_non_lues(self):

        emprunt = self.creer_emprunt()

        self.creer_notification(
            emprunt=emprunt,
            est_lue=False,
        )

        self.creer_notification(
            emprunt=emprunt,
            est_lue=True,
            type_notification=self.Notification.TypeNotification.ACCEPTEE,
        )

        self.client.force_authenticate(user=self.abonne)

        response = self.client.get(
            self.url_liste,
            {"statut": "non_lues"},
        )

        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.data["count"], 1)
        self.assertFalse(response.data["results"][0]["est_lue"])

    # --------------------------------------------------------
    # TEST 7 : Filtrer les notifications lues
    # --------------------------------------------------------

    def test_filtrage_notifications_lues(self):

        emprunt = self.creer_emprunt()

        self.creer_notification(
            emprunt=emprunt,
            est_lue=True,
        )

        self.creer_notification(
            emprunt=emprunt,
            est_lue=False,
            type_notification=self.Notification.TypeNotification.ACCEPTEE,
        )

        self.client.force_authenticate(user=self.abonne)

        response = self.client.get(
            self.url_liste,
            {"statut": "lues"},
        )

        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.data["count"], 1)
        self.assertTrue(response.data["results"][0]["est_lue"])

    # --------------------------------------------------------
    # TEST 8 : Compter les notifications non lues
    # --------------------------------------------------------

    def test_compteur_notifications_non_lues(self):

        emprunt = self.creer_emprunt()

        self.creer_notification(
            emprunt=emprunt,
            est_lue=False,
        )

        self.creer_notification(
            emprunt=emprunt,
            est_lue=False,
            type_notification=self.Notification.TypeNotification.ACCEPTEE,
        )

        self.creer_notification(
            emprunt=emprunt,
            est_lue=True,
            type_notification=self.Notification.TypeNotification.REFUSEE,
        )

        self.client.force_authenticate(user=self.abonne)

        response = self.client.get(self.url_non_lues)

        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.data["nombre_non_lues"], 2)

    # --------------------------------------------------------
    # TEST 9 : Marquer une notification comme lue
    # --------------------------------------------------------

    def test_marquer_notification_comme_lue(self):

        notification = self.creer_notification()

        self.client.force_authenticate(user=self.abonne)

        response = self.client.post(
            reverse(
                "api_notification_marquer_lu",
                kwargs={"pk": notification.pk},
            ),
            {},
            format="json",
        )

        self.assertEqual(response.status_code, 200)

        notification.refresh_from_db()

        self.assertTrue(notification.est_lue)
        self.assertIsNotNone(notification.date_lecture)

    # --------------------------------------------------------
    # TEST 10 : Marquer toutes les notifications comme lues
    # --------------------------------------------------------

    def test_marquer_toutes_notifications_comme_lues(self):

        emprunt = self.creer_emprunt()

        self.creer_notification(
            emprunt=emprunt,
            est_lue=False,
        )

        self.creer_notification(
            emprunt=emprunt,
            est_lue=False,
            type_notification=self.Notification.TypeNotification.ACCEPTEE,
        )

        self.creer_notification(
            emprunt=emprunt,
            est_lue=True,
            type_notification=self.Notification.TypeNotification.REFUSEE,
        )

        self.client.force_authenticate(user=self.abonne)

        response = self.client.post(
            self.url_tout_lu,
            {},
            format="json",
        )

        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.data["notifications_modifiees"], 2)

        self.assertEqual(
            self.Notification.objects.filter(
                destinataire=self.abonne,
                est_lue=False,
            ).count(),
            0,
        )

    # --------------------------------------------------------
    # TEST 11 : Un utilisateur ne consulte pas la notification
    # d'un autre utilisateur
    # --------------------------------------------------------

    def test_impossible_de_consulter_notification_autrui(self):

        notification = self.creer_notification(
            destinataire=self.autre_abonne,
        )

        self.client.force_authenticate(user=self.abonne)

        response = self.client.get(
            reverse(
                "api_notification_detail",
                kwargs={"pk": notification.pk},
            )
        )

        self.assertEqual(
            response.status_code,
            status.HTTP_404_NOT_FOUND,
        )

    # --------------------------------------------------------
    # TEST 12 : Un utilisateur ne marque pas la notification
    # d'un autre utilisateur comme lue
    # --------------------------------------------------------

    def test_impossible_de_marquer_notification_autrui(self):

        notification = self.creer_notification(
            destinataire=self.autre_abonne,
        )

        self.client.force_authenticate(user=self.abonne)

        response = self.client.post(
            reverse(
                "api_notification_marquer_lu",
                kwargs={"pk": notification.pk},
            ),
            {},
            format="json",
        )

        self.assertEqual(
            response.status_code,
            status.HTTP_404_NOT_FOUND,
        )

        notification.refresh_from_db()
        self.assertFalse(notification.est_lue)

    # --------------------------------------------------------
    # TEST 13 : Protection contre les doublons
    # --------------------------------------------------------

    def test_creation_notification_sans_doublon(self):

        from .notifications import creer_notification

        emprunt = self.creer_emprunt()

        type_notification = self.Notification.TypeNotification.DEMANDE

        premiere, premiere_creee = creer_notification(
            destinataire=self.admin,
            emprunt=emprunt,
            type_notification=type_notification,
            titre="Nouvelle demande",
            message="Une demande a ete creee.",
        )

        deuxieme, deuxieme_creee = creer_notification(
            destinataire=self.admin,
            emprunt=emprunt,
            type_notification=type_notification,
            titre="Nouvelle demande",
            message="Une demande a ete creee.",
        )

        self.assertTrue(premiere_creee)
        self.assertFalse(deuxieme_creee)
        self.assertEqual(premiere.pk, deuxieme.pk)

        self.assertEqual(
            self.Notification.objects.filter(
                destinataire=self.admin,
                emprunt=emprunt,
                type_notification=type_notification,
            ).count(),
            1,
        )

    # --------------------------------------------------------
    # TEST 14 : Generation des rappels et retards
    # --------------------------------------------------------

    def test_generation_notifications_automatiques(self):

        from .notifications import generer_notifications_automatiques

        aujourd_hui = timezone.localdate()

        emprunt_rappel = self.creer_emprunt(
            exemplaire=self.exemplaire,
            statut=Emprunt.Statut.EN_COURS,
            date_limite=aujourd_hui + timedelta(days=1),
        )

        emprunt_retard = self.creer_emprunt(
            exemplaire=self.exemplaire_2,
            statut=Emprunt.Statut.EN_COURS,
            date_limite=aujourd_hui - timedelta(days=2),
        )

        resultat = generer_notifications_automatiques(
            date_reference=aujourd_hui,
        )

        self.assertEqual(resultat["rappels_crees"], 1)
        self.assertEqual(resultat["retards_crees"], 1)

        self.assertTrue(
            self.Notification.objects.filter(
                emprunt=emprunt_rappel,
                destinataire=self.abonne,
                type_notification=self.Notification.TypeNotification.RAPPEL,
            ).exists()
        )

        self.assertTrue(
            self.Notification.objects.filter(
                emprunt=emprunt_retard,
                destinataire=self.abonne,
                type_notification=self.Notification.TypeNotification.RETARD,
            ).exists()
        )

    # --------------------------------------------------------
    # TEST 15 : La generation automatique ne cree pas de doublons
    # --------------------------------------------------------

    def test_generation_automatique_sans_doublons(self):

        from .notifications import generer_notifications_automatiques

        aujourd_hui = timezone.localdate()

        emprunt = self.creer_emprunt(
            statut=Emprunt.Statut.EN_COURS,
            date_limite=aujourd_hui + timedelta(days=1),
        )

        premier_resultat = generer_notifications_automatiques(
            date_reference=aujourd_hui,
        )

        deuxieme_resultat = generer_notifications_automatiques(
            date_reference=aujourd_hui,
        )

        self.assertEqual(premier_resultat["rappels_crees"], 1)
        self.assertEqual(deuxieme_resultat["rappels_crees"], 0)

        self.assertEqual(
            self.Notification.objects.filter(
                emprunt=emprunt,
                type_notification=self.Notification.TypeNotification.RAPPEL,
            ).count(),
            1,
        )
