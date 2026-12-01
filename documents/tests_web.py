"""
Tests des pages web : rôles, règles de gestion et recherche.
Lancer : python manage.py test documents.tests_web
"""
from django.contrib.auth import get_user_model
from django.urls import reverse
from rest_framework.test import APITestCase

from .models import (
    Categorie,
    Document,
    Emprunt,
    Exemplaire,
    Notification,
    ParametresBibliotheque,
)
from .services import MAX_EMPRUNTS_ACTIFS, creer_demande

User = get_user_model()
MOT_DE_PASSE = "motdepasse-test-123"


class BaseWebTests(APITestCase):

    def setUp(self):
        self.categorie = Categorie.objects.create(nom="Informatique")
        self.documents = []
        self.exemplaires = []

        for i in range(1, MAX_EMPRUNTS_ACTIFS + 2):
            document = Document.objects.create(
                titre=f"Livre {i}",
                auteur=f"Auteur {i}",
                isbn=f"WEB-ISBN-{i}",
                annee_publication=2000 + i,
                type_document=Document.TypeDocument.LIVRE,
                categorie=self.categorie,
            )
            self.documents.append(document)
            self.exemplaires.append(
                Exemplaire.objects.create(
                    code_inventaire=f"WEB-EX-{i}",
                    document=document,
                )
            )

        self.abonne = User.objects.create_user(
            "abonne", "abonne@test.com", MOT_DE_PASSE,
            role=User.Role.ABONNE,
        )
        self.biblio = User.objects.create_user(
            "biblio", "biblio@test.com", MOT_DE_PASSE,
            role=User.Role.BIBLIOTHECAIRE,
        )
        self.admin = User.objects.create_user(
            "admin1", "admin1@test.com", MOT_DE_PASSE,
            role=User.Role.ADMIN,
        )
        # createsuperuser donne le rôle ABONNE par défaut !
        self.superuser = User.objects.create_superuser(
            "root", "root@test.com", MOT_DE_PASSE,
        )

    def connecter(self, utilisateur):
        self.client.login(
            username=utilisateur.username,
            password=MOT_DE_PASSE,
        )


# ============================================================
# 1. Qui a le droit de voir quelles pages ?
# ============================================================

class RolesPagesTests(BaseWebTests):

    PAGES_PERSONNEL = [
        "tableau_bord",
        "gestion_emprunts",
        "statistiques_bibliotheque",
        "liste_abonnes",
    ]
    PAGES_ABONNE = [
        "demander_emprunt",
        "mes_emprunts",
        "mes_penalites",
    ]

    def test_visiteur_anonyme_est_redirige_vers_connexion(self):
        for nom in self.PAGES_PERSONNEL + self.PAGES_ABONNE + [
            "parametres_bibliotheque"
        ]:
            reponse = self.client.get(reverse(nom))
            self.assertEqual(reponse.status_code, 302, nom)

    def test_abonne_ne_voit_pas_les_pages_du_personnel(self):
        self.connecter(self.abonne)
        for nom in self.PAGES_PERSONNEL + ["parametres_bibliotheque"]:
            reponse = self.client.get(reverse(nom))
            self.assertEqual(reponse.status_code, 403, nom)

    def test_personnel_ne_voit_pas_les_pages_des_abonnes(self):
        for utilisateur in (self.biblio, self.admin, self.superuser):
            self.client.logout()
            self.connecter(utilisateur)
            for nom in self.PAGES_ABONNE:
                reponse = self.client.get(reverse(nom))
                self.assertEqual(
                    reponse.status_code, 403,
                    f"{utilisateur.username} -> {nom}",
                )

    def test_personnel_voit_ses_pages(self):
        for utilisateur in (self.biblio, self.admin, self.superuser):
            self.client.logout()
            self.connecter(utilisateur)
            for nom in self.PAGES_PERSONNEL:
                reponse = self.client.get(reverse(nom))
                self.assertEqual(
                    reponse.status_code, 200,
                    f"{utilisateur.username} -> {nom}",
                )

    def test_parametres_reserves_a_ladministrateur(self):
        url = reverse("parametres_bibliotheque")

        self.connecter(self.biblio)
        self.assertEqual(self.client.get(url).status_code, 403)

        self.client.logout()
        self.connecter(self.admin)
        self.assertEqual(self.client.get(url).status_code, 200)

        self.client.logout()
        self.connecter(self.superuser)
        self.assertEqual(self.client.get(url).status_code, 200)

    def test_superutilisateur_peut_accepter_une_demande_par_api(self):
        emprunt = creer_demande(self.abonne, self.exemplaires[0].pk)

        self.client.force_authenticate(user=self.superuser)
        reponse = self.client.post(
            reverse("api_accepter_emprunt", args=[emprunt.pk])
        )

        self.assertEqual(reponse.status_code, 200)
        emprunt.refresh_from_db()
        self.assertEqual(emprunt.statut, Emprunt.Statut.EN_COURS)

    def test_abonne_ne_peut_pas_accepter_par_api(self):
        emprunt = creer_demande(self.abonne, self.exemplaires[0].pk)

        self.client.force_authenticate(user=self.abonne)
        reponse = self.client.post(
            reverse("api_accepter_emprunt", args=[emprunt.pk])
        )

        self.assertEqual(reponse.status_code, 403)


# ============================================================
# 2. La page web et l'API suivent les mêmes règles
# ============================================================

class WebCoherenceAvecApiTests(BaseWebTests):

    def test_demande_web_notifie_le_personnel(self):
        self.connecter(self.abonne)
        self.client.post(
            reverse("demander_emprunt"),
            {"exemplaire": self.exemplaires[0].pk},
        )

        self.assertEqual(Emprunt.objects.count(), 1)
        self.assertTrue(
            Notification.objects.filter(
                destinataire=self.biblio,
                type_notification=Notification.TypeNotification.DEMANDE,
            ).exists()
        )

    def test_acceptation_web_utilise_la_duree_des_parametres(self):
        parametres = ParametresBibliotheque.objects.create(
            duree_emprunt=21
        )
        emprunt = creer_demande(self.abonne, self.exemplaires[0].pk)

        self.connecter(self.biblio)
        self.client.post(
            reverse("gestion_emprunts"),
            {"emprunt_id": emprunt.pk, "action": "accepter"},
        )

        emprunt.refresh_from_db()
        self.assertEqual(emprunt.statut, Emprunt.Statut.EN_COURS)
        self.assertEqual(emprunt.duree_appliquee, parametres.duree_emprunt)
        self.assertEqual(emprunt.duree_appliquee, 21)

    def test_refus_web_notifie_labonne(self):
        emprunt = creer_demande(self.abonne, self.exemplaires[0].pk)

        self.connecter(self.biblio)
        self.client.post(
            reverse("gestion_emprunts"),
            {"emprunt_id": emprunt.pk, "action": "refuser"},
        )

        emprunt.refresh_from_db()
        self.assertEqual(emprunt.statut, Emprunt.Statut.REFUSEE)
        self.assertTrue(
            Notification.objects.filter(
                destinataire=self.abonne,
                type_notification=Notification.TypeNotification.REFUSEE,
            ).exists()
        )

    def test_action_invalide_ne_plante_pas(self):
        self.connecter(self.biblio)
        reponse = self.client.post(
            reverse("gestion_emprunts"),
            {"emprunt_id": "abc", "action": "accepter"},
        )
        self.assertEqual(reponse.status_code, 302)


# ============================================================
# 3. Règles de gestion des demandes
# ============================================================

class ReglesDemandeTests(BaseWebTests):

    def test_maximum_de_demandes_par_abonne(self):
        from django.core.exceptions import ValidationError

        for i in range(MAX_EMPRUNTS_ACTIFS):
            creer_demande(self.abonne, self.exemplaires[i].pk)

        with self.assertRaises(ValidationError):
            creer_demande(
                self.abonne, self.exemplaires[MAX_EMPRUNTS_ACTIFS].pk
            )

        self.assertEqual(
            Emprunt.objects.filter(abonne=self.abonne).count(),
            MAX_EMPRUNTS_ACTIFS,
        )

    def test_pas_deux_demandes_pour_le_meme_document(self):
        from django.core.exceptions import ValidationError

        autre_exemplaire = Exemplaire.objects.create(
            code_inventaire="WEB-EX-BIS",
            document=self.documents[0],
        )

        creer_demande(self.abonne, self.exemplaires[0].pk)

        with self.assertRaises(ValidationError):
            creer_demande(self.abonne, autre_exemplaire.pk)

    def test_exemplaire_indisponible_refuse(self):
        from django.core.exceptions import ValidationError

        self.exemplaires[0].etat = Exemplaire.Etat.EMPRUNTE
        self.exemplaires[0].save()

        with self.assertRaises(ValidationError):
            creer_demande(self.abonne, self.exemplaires[0].pk)

    def test_identifiant_invalide_refuse_sans_erreur_500(self):
        self.connecter(self.abonne)
        reponse = self.client.post(
            reverse("demander_emprunt"),
            {"exemplaire": "abc"},
        )
        self.assertEqual(reponse.status_code, 200)
        self.assertEqual(Emprunt.objects.count(), 0)

    def test_detail_document_inexistant_donne_404(self):
        reponse = self.client.get(
            reverse("detail_document", args=[999999])
        )
        self.assertEqual(reponse.status_code, 404)


# ============================================================
# 4. Recherche multicritère sur la page web du catalogue
# ============================================================

class RechercheWebTests(APITestCase):

    def setUp(self):
        self.info = Categorie.objects.create(nom="Informatique")
        self.sciences = Categorie.objects.create(nom="Sciences")

        Document.objects.create(
            titre="Python avance", auteur="Alice Martin",
            isbn="R-1", annee_publication=2024,
            type_document=Document.TypeDocument.LIVRE,
            categorie=self.info,
        )
        Document.objects.create(
            titre="Reseaux", auteur="Karim Ali",
            isbn="R-2", annee_publication=2023,
            type_document=Document.TypeDocument.THESE,
            categorie=self.info,
        )
        Document.objects.create(
            titre="Physique", auteur="Alice Dupont",
            isbn="R-3", annee_publication=2024,
            type_document=Document.TypeDocument.MEMOIRE,
            categorie=self.sciences,
        )
        self.url = reverse("catalogue")

    def titres(self, **criteres):
        reponse = self.client.get(self.url, criteres)
        self.assertEqual(reponse.status_code, 200)
        return sorted(d.titre for d in reponse.context["page_obj"])

    def test_sans_critere_tout_est_affiche(self):
        self.assertEqual(len(self.titres()), 3)

    def test_mot_cle(self):
        self.assertEqual(self.titres(q="python"), ["Python avance"])

    def test_auteur(self):
        self.assertEqual(
            self.titres(auteur="alice"),
            ["Physique", "Python avance"],
        )

    def test_categorie(self):
        self.assertEqual(
            self.titres(categorie=self.sciences.pk), ["Physique"]
        )

    def test_annee(self):
        self.assertEqual(
            self.titres(annee="2023"), ["Reseaux"]
        )

    def test_type(self):
        self.assertEqual(
            self.titres(type_document="THESE"), ["Reseaux"]
        )

    def test_criteres_combines(self):
        self.assertEqual(
            self.titres(auteur="alice", annee="2024", categorie=self.info.pk),
            ["Python avance"],
        )

    def test_valeurs_invalides_ne_font_pas_planter_la_page(self):
        reponse = self.client.get(
            self.url,
            {"categorie": "abc", "annee": "xyz", "type_document": "???"},
        )
        self.assertEqual(reponse.status_code, 200)
        self.assertEqual(len(reponse.context["page_obj"]), 3)
