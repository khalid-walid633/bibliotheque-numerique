from django.test import TestCase

from django.contrib.auth import get_user_model
from django.urls import reverse
from rest_framework import status
from rest_framework.test import APITestCase


Utilisateur = get_user_model()


class APIUtilisateursTests(APITestCase):

    def setUp(self):
        self.admin = Utilisateur.objects.create_user(
            username="admin_test",
            email="admin@test.com",
            password="AdminTest123!",
            role="ADMIN",
        )

        self.bibliothecaire = Utilisateur.objects.create_user(
            username="bibliothecaire_test",
            email="biblio@test.com",
            password="BiblioTest123!",
            role="BIBLIOTHECAIRE",
        )

        self.abonne = Utilisateur.objects.create_user(
            username="abonne_test",
            email="abonne@test.com",
            password="AbonneTest123!",
            role="ABONNE",
        )

    def test_inscription_publique(self):
        url = reverse("api_inscription")

        data = {
            "username": "nouvel_abonne",
            "email": "nouveau@test.com",
            "password": "NouveauCompte123!",
            "first_name": "Ali",
            "last_name": "Test",
            "telephone": "0600000000",
        }

        response = self.client.post(url, data)

        self.assertEqual(
            response.status_code,
            status.HTTP_201_CREATED,
        )

        utilisateur = Utilisateur.objects.get(
            username="nouvel_abonne"
        )

        self.assertEqual(utilisateur.role, "ABONNE")
        self.assertTrue(
            utilisateur.check_password("NouveauCompte123!")
        )
        self.assertNotIn("password", response.data)

    def test_inscription_ne_permet_pas_de_devenir_admin(self):
        url = reverse("api_inscription")

        data = {
            "username": "tentative_admin",
            "email": "tentative@test.com",
            "password": "CompteTest123!",
            "role": "ADMIN",
        }

        response = self.client.post(url, data)

        self.assertEqual(
            response.status_code,
            status.HTTP_201_CREATED,
        )

        utilisateur = Utilisateur.objects.get(
            username="tentative_admin"
        )

        self.assertEqual(utilisateur.role, "ABONNE")

    def test_profil_abonne(self):
        self.client.force_authenticate(user=self.abonne)

        url = reverse("api_profil")

        response = self.client.get(url)

        self.assertEqual(
            response.status_code,
            status.HTTP_200_OK,
        )

        self.assertEqual(
            response.data["username"],
            "abonne_test",
        )

    def test_abonne_ne_peut_pas_modifier_son_role(self):
        self.client.force_authenticate(user=self.abonne)

        url = reverse("api_profil")

        response = self.client.patch(
            url,
            {"role": "ADMIN"},
            format="json",
        )

        self.assertEqual(
            response.status_code,
            status.HTTP_200_OK,
        )

        self.abonne.refresh_from_db()

        self.assertEqual(self.abonne.role, "ABONNE")

    def test_profil_refuse_sans_authentification(self):
        url = reverse("api_profil")

        response = self.client.get(url)

        self.assertEqual(
            response.status_code,
            status.HTTP_401_UNAUTHORIZED,
        )

    def test_admin_peut_lister_les_utilisateurs(self):
        self.client.force_authenticate(user=self.admin)

        url = reverse("api_utilisateurs")

        response = self.client.get(url)

        self.assertEqual(
            response.status_code,
            status.HTTP_200_OK,
        )

    def test_bibliothecaire_peut_lister_les_utilisateurs(self):
        self.client.force_authenticate(
            user=self.bibliothecaire
        )

        url = reverse("api_utilisateurs")

        response = self.client.get(url)

        self.assertEqual(
            response.status_code,
            status.HTTP_200_OK,
        )

    def test_abonne_ne_peut_pas_lister_les_utilisateurs(self):
        self.client.force_authenticate(user=self.abonne)

        url = reverse("api_utilisateurs")

        response = self.client.get(url)

        self.assertEqual(
            response.status_code,
            status.HTTP_403_FORBIDDEN,
        )

    def test_admin_peut_modifier_un_utilisateur(self):
        self.client.force_authenticate(user=self.admin)

        url = reverse(
            "api_utilisateur_detail",
            kwargs={"pk": self.abonne.pk},
        )

        response = self.client.patch(
            url,
            {"role": "BIBLIOTHECAIRE"},
            format="json",
        )

        self.assertEqual(
            response.status_code,
            status.HTTP_200_OK,
        )

        self.abonne.refresh_from_db()

        self.assertEqual(
            self.abonne.role,
            "BIBLIOTHECAIRE",
        )

    def test_bibliothecaire_ne_peut_pas_modifier_un_role(self):
        self.client.force_authenticate(
            user=self.bibliothecaire
        )

        url = reverse(
            "api_utilisateur_detail",
            kwargs={"pk": self.abonne.pk},
        )

        response = self.client.patch(
            url,
            {"role": "ADMIN"},
            format="json",
        )

        self.assertEqual(
            response.status_code,
            status.HTTP_403_FORBIDDEN,
        )

        self.abonne.refresh_from_db()

        self.assertEqual(self.abonne.role, "ABONNE")
