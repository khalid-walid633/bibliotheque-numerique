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



class APIGestionAvanceeTests(APITestCase):

    def setUp(self):
        self.admin = Utilisateur.objects.create_user(
            username="admin_avance",
            email="admin_avance@test.com",
            password="AdminAvance123!",
            role="ADMIN",
        )

        self.bibliothecaire = Utilisateur.objects.create_user(
            username="biblio_avance",
            email="biblio_avance@test.com",
            password="BiblioAvance123!",
            role="BIBLIOTHECAIRE",
        )

        self.abonne = Utilisateur.objects.create_user(
            username="abonne_avance",
            email="abonne_avance@test.com",
            password="AbonneAvance123!",
            role="ABONNE",
        )

    def test_recherche_utilisateur_par_username(self):
        self.client.force_authenticate(user=self.admin)

        response = self.client.get(
            reverse("api_utilisateurs"),
            {"search": "abonne_avance"},
        )

        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(response.data["count"], 1)
        self.assertEqual(
            response.data["results"][0]["username"],
            "abonne_avance",
        )

    def test_filtre_utilisateur_par_role(self):
        self.client.force_authenticate(user=self.admin)

        response = self.client.get(
            reverse("api_utilisateurs"),
            {"role": "ABONNE"},
        )

        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(response.data["count"], 1)
        self.assertEqual(response.data["results"][0]["role"], "ABONNE")

    def test_filtre_utilisateur_actif(self):
        self.abonne.is_active = False
        self.abonne.save(update_fields=["is_active"])

        self.client.force_authenticate(user=self.admin)

        response = self.client.get(
            reverse("api_utilisateurs"),
            {"actif": "false"},
        )

        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(response.data["count"], 1)
        self.assertFalse(response.data["results"][0]["is_active"])

    def test_pagination_utilisateurs(self):
        for i in range(12):
            Utilisateur.objects.create_user(
                username=f"pagination_{i}",
                email=f"pagination_{i}@test.com",
                password="Pagination123!",
                role="ABONNE",
            )

        self.client.force_authenticate(user=self.admin)

        response = self.client.get(reverse("api_utilisateurs"))

        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(response.data["count"], 15)
        self.assertEqual(len(response.data["results"]), 10)
        self.assertIsNotNone(response.data["next"])

    def test_admin_peut_desactiver_un_compte(self):
        self.client.force_authenticate(user=self.admin)

        url = reverse(
            "api_utilisateur_detail",
            kwargs={"pk": self.abonne.pk},
        )

        response = self.client.patch(
            url,
            {"is_active": False},
            format="json",
        )

        self.assertEqual(response.status_code, status.HTTP_200_OK)

        self.abonne.refresh_from_db()
        self.assertFalse(self.abonne.is_active)

    def test_bibliothecaire_ne_peut_pas_desactiver_un_compte(self):
        self.client.force_authenticate(user=self.bibliothecaire)

        url = reverse(
            "api_utilisateur_detail",
            kwargs={"pk": self.abonne.pk},
        )

        response = self.client.patch(
            url,
            {"is_active": False},
            format="json",
        )

        self.assertEqual(
            response.status_code,
            status.HTTP_403_FORBIDDEN,
        )

        self.abonne.refresh_from_db()
        self.assertTrue(self.abonne.is_active)

    def test_utilisateur_peut_changer_son_mot_de_passe(self):
        self.client.force_authenticate(user=self.abonne)

        url = reverse("api_changer_mot_de_passe")

        response = self.client.post(
            url,
            {
                "ancien_mot_de_passe": "AbonneAvance123!",
                "nouveau_mot_de_passe": "NouveauAbonne456!",
                "confirmation_mot_de_passe": "NouveauAbonne456!",
            },
            format="json",
        )

        self.assertEqual(response.status_code, status.HTTP_200_OK)

        self.abonne.refresh_from_db()
        self.assertTrue(
            self.abonne.check_password("NouveauAbonne456!")
        )

    def test_changement_mot_de_passe_refuse_ancien_incorrect(self):
        self.client.force_authenticate(user=self.abonne)

        url = reverse("api_changer_mot_de_passe")

        response = self.client.post(
            url,
            {
                "ancien_mot_de_passe": "MauvaisAncien123!",
                "nouveau_mot_de_passe": "NouveauAbonne456!",
                "confirmation_mot_de_passe": "NouveauAbonne456!",
            },
            format="json",
        )

        self.assertEqual(
            response.status_code,
            status.HTTP_400_BAD_REQUEST,
        )

    def test_changement_mot_de_passe_refuse_confirmation_incorrecte(self):
        self.client.force_authenticate(user=self.abonne)

        url = reverse("api_changer_mot_de_passe")

        response = self.client.post(
            url,
            {
                "ancien_mot_de_passe": "AbonneAvance123!",
                "nouveau_mot_de_passe": "NouveauAbonne456!",
                "confirmation_mot_de_passe": "AutreMotDePasse789!",
            },
            format="json",
        )

        self.assertEqual(
            response.status_code,
            status.HTTP_400_BAD_REQUEST,
        )

        self.abonne.refresh_from_db()
        self.assertTrue(
            self.abonne.check_password("AbonneAvance123!")
        )
