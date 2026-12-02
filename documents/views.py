import json
from django.db.models.functions import TruncMonth
from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.shortcuts import get_object_or_404, render, redirect
from django.core.exceptions import ValidationError
from django.utils import timezone
from decimal import Decimal, InvalidOperation
from .models import (
    Emprunt,
    Exemplaire,
    Penalite,
    Document,
    Categorie,
    ParametresBibliotheque,
) 
from .services import (
    creer_demande,
    valider_emprunt,
    refuser_emprunt,
    enregistrer_retour,
    obtenir_parametres,
)
from django.core.paginator import Paginator
from django.db.models import Count, Q, Sum
from users.decorators import abonne_requis, admin_requis, personnel_requis
from users.models import Utilisateur
from datetime import timedelta

@abonne_requis
def demander_emprunt(request):
    if request.method == "POST":
        try:
            creer_demande(
                abonne=request.user,
                exemplaire_id=request.POST.get("exemplaire"),
            )
            messages.success(
                request,
                "Votre demande d'emprunt a été enregistrée."
            )
            return redirect("demander_emprunt")

        except ValidationError as erreur:
            messages.error(request, " ".join(erreur.messages))

    exemplaires = Exemplaire.objects.filter(
        etat=Exemplaire.Etat.DISPONIBLE
    ).select_related("document")

    return render(
        request,
        "documents/demander_emprunt.html",
        {"exemplaires": exemplaires}
    )


@abonne_requis
def mes_emprunts(request):
    emprunts = Emprunt.objects.filter(
        abonne=request.user
    ).select_related("exemplaire__document")

    return render(
        request,
        "documents/mes_emprunts.html",
        {"emprunts": emprunts}
    )

@personnel_requis
def gestion_emprunts(request):
    if request.method == "POST":
        emprunt_id = request.POST.get("emprunt_id")
        action = request.POST.get("action")

        try:
            if action == "retour":
                enregistrer_retour(
                    emprunt_id=emprunt_id,
                    bibliothecaire=request.user
                )
                messages.success(
                    request,
                    f"Le retour de l'emprunt #{emprunt_id} a été enregistré."
                )

            elif action == "accepter":
                valider_emprunt(
                    emprunt_id=emprunt_id,
                    bibliothecaire=request.user
                )
                messages.success(
                    request,
                    f"La demande #{emprunt_id} a été acceptée."
                )

            elif action == "refuser":
                refuser_emprunt(
                    emprunt_id=emprunt_id,
                    bibliothecaire=request.user
                )
                messages.success(
                    request,
                    f"La demande #{emprunt_id} a été refusée."
                )

            else:
                messages.error(request, "Action invalide.")

        except (Emprunt.DoesNotExist, ValueError, TypeError):
            messages.error(
                request,
                "Demande introuvable ou déjà traitée."
            )
        except ValidationError as erreur:
            messages.error(request, " ".join(erreur.messages))

        return redirect("gestion_emprunts")

    demandes = Emprunt.objects.filter(
        statut=Emprunt.Statut.DEMANDEE
    ).select_related(
        "abonne", "exemplaire__document"
    ).order_by("date_demande")

    emprunts_actifs = Emprunt.objects.filter(
        statut=Emprunt.Statut.EN_COURS
    ).select_related(
        "abonne", "exemplaire__document"
    ).order_by("date_limite")
    emprunts_termines = Emprunt.objects.filter(
    statut=Emprunt.Statut.TERMINEE
    ).select_related(
        "abonne", "exemplaire__document"
    ).prefetch_related(
        "penalite"
    ).order_by("-date_retour")

    return render(
    request,
    "documents/gestion_emprunts.html",
    {
        "demandes": demandes,
        "emprunts_actifs": emprunts_actifs,
        "emprunts_termines": emprunts_termines,
        "today": timezone.localdate(),
    }
    )

@login_required
def apres_connexion(request):
    """Apres la connexion : chaque role arrive sur sa propre page."""
    if request.user.est_personnel:
        return redirect("tableau_bord")

    return redirect("mes_emprunts")


def catalogue(request):
    documents = Document.objects.select_related(
        "categorie"
    ).order_by("titre")

    # Critères de recherche lus dans l'URL (?q=...&auteur=...)
    recherche = request.GET.get("q", "").strip()
    auteur = request.GET.get("auteur", "").strip()
    categorie_id = request.GET.get("categorie", "").strip()
    type_document = request.GET.get("type_document", "").strip()
    annee = request.GET.get("annee", "").strip()

    if recherche:
        documents = documents.filter(
            Q(titre__icontains=recherche)
            | Q(auteur__icontains=recherche)
            | Q(isbn__icontains=recherche)
            | Q(categorie__nom__icontains=recherche)
        )

    if auteur:
        documents = documents.filter(auteur__icontains=auteur)

    if categorie_id.isdigit():
        documents = documents.filter(categorie_id=int(categorie_id))

    if type_document in Document.TypeDocument.values:
        documents = documents.filter(type_document=type_document)

    if annee.isdigit():
        documents = documents.filter(annee_publication=int(annee))

    categories = Categorie.objects.all().order_by("nom")

    paginator = Paginator(documents, 9)
    page_obj = paginator.get_page(request.GET.get("page"))

    # Garde tous les critères dans les liens de pagination
    parametres_url = request.GET.copy()
    parametres_url.pop("page", None)

    return render(
        request,
        "documents/catalogue.html",
        {
            "page_obj": page_obj,
            "categories": categories,
            "types_document": Document.TypeDocument.choices,
            "recherche": recherche,
            "auteur": auteur,
            "annee": annee,
            "categorie_selectionnee": categorie_id,
            "type_selectionne": type_document,
            "querystring": parametres_url.urlencode(),
        }
    )


def detail_document(request, pk):
    document = get_object_or_404(
        Document.objects.select_related("categorie"),
        pk=pk
    )

    exemplaires = Exemplaire.objects.filter(
        document=document
    )

    disponibles = exemplaires.filter(
        etat=Exemplaire.Etat.DISPONIBLE
    ).count()

    return render(
        request,
        "documents/detail_document.html",
        {
            "document": document,
            "exemplaires": exemplaires,
            "disponibles": disponibles,
        }
    )
@personnel_requis
def tableau_bord(request):

    statistiques = {
        "documents": Document.objects.count(),
        "exemplaires": Exemplaire.objects.count(),
        "disponibles": Exemplaire.objects.filter(
            etat=Exemplaire.Etat.DISPONIBLE
        ).count(),
        "empruntes": Exemplaire.objects.filter(
            etat=Exemplaire.Etat.EMPRUNTE
        ).count(),
        "demandes": Emprunt.objects.filter(
            statut=Emprunt.Statut.DEMANDEE
        ).count(),
        "emprunts_actifs": Emprunt.objects.filter(
            statut=Emprunt.Statut.EN_COURS
        ).count(),
        "abonnes": Utilisateur.objects.filter(
            role="ABONNE",
            is_active=True
        ).count(),
    }

    dernieres_demandes = Emprunt.objects.select_related(
        "abonne",
        "exemplaire__document"
    ).order_by("-date_demande")[:5]

    return render(
        request,
        "documents/tableau_bord.html",
        {
            "statistiques": statistiques,
            "dernieres_demandes": dernieres_demandes,
        }
    )

@abonne_requis
def mes_penalites(request):
    emprunts = Emprunt.objects.filter(
        abonne=request.user,
        statut=Emprunt.Statut.TERMINEE
    ).select_related(
        "exemplaire__document"
    ).prefetch_related(
        "penalite"
    ).order_by("-date_retour")

    total_penalites = emprunts.aggregate(
        total=Sum("penalite__montant")
    )["total"] or 0

    return render(
        request,
        "documents/mes_penalites.html",
        {
            "emprunts": emprunts,
            "total_penalites": total_penalites,
        }
    )

@admin_requis
def parametres_bibliotheque(request):

    parametres = obtenir_parametres()

    if request.method == "POST":
        try:
            duree = int(request.POST.get("duree_emprunt", 0))
            tarif = Decimal(request.POST.get("tarif_penalite", "0"))

            if duree <= 0 or tarif < 0:
                raise ValueError

            parametres.duree_emprunt = duree
            parametres.tarif_penalite = tarif
            parametres.save()

            messages.success(
                request,
                "Les paramètres ont été enregistrés avec succès."
            )

        except (ValueError, TypeError, InvalidOperation):
            messages.error(
                request,
                "Veuillez saisir une durée positive et un tarif valide."
            )

    return render(
        request,
        "documents/parametres_bibliotheque.html",
        {"parametres": parametres}
    )



@personnel_requis
def statistiques_bibliotheque(request):

    aujourd_hui = timezone.localdate()
    dans_sept_jours = aujourd_hui + timedelta(days=7)

    # ==========================================
    # 1. STATISTIQUES DES EMPRUNTS
    # ==========================================

    total_emprunts = Emprunt.objects.count()

    demandes_attente = Emprunt.objects.filter(
        statut=Emprunt.Statut.DEMANDEE
    ).count()

    emprunts_actifs = Emprunt.objects.filter(
        statut=Emprunt.Statut.EN_COURS
    ).count()

    emprunts_termines = Emprunt.objects.filter(
        statut=Emprunt.Statut.TERMINEE
    ).count()

    emprunts_retard = Emprunt.objects.filter(
        statut=Emprunt.Statut.EN_COURS,
        date_limite__lt=aujourd_hui
    ).count()

    # Retours prévus dans les 7 prochains jours
    retours_a_venir = (
        Emprunt.objects.filter(
            statut=Emprunt.Statut.EN_COURS,
            date_limite__range=(aujourd_hui, dans_sept_jours)
        )
        .select_related("abonne", "exemplaire__document")
        .order_by("date_limite")
    )

    nombre_retours_a_venir = retours_a_venir.count()

    # ==========================================
    # 2. STATISTIQUES FINANCIÈRES
    # ==========================================

    total_penalites = Penalite.objects.aggregate(
        total=Sum("montant")
    )["total"] or Decimal("0.00")

    nombre_penalites = Penalite.objects.count()

    total_jours_retard = Penalite.objects.aggregate(
        total=Sum("jours_retard")
    )["total"] or 0

    # ==========================================
    # 3. ÉVOLUTION MENSUELLE DES EMPRUNTS
    # ==========================================

    emprunts_par_mois = (
        Emprunt.objects
        .annotate(mois=TruncMonth("date_demande"))
        .values("mois")
        .annotate(total=Count("id"))
        .order_by("mois")
    )

    labels_emprunts = [
        item["mois"].strftime("%m/%Y")
        for item in emprunts_par_mois
    ]

    valeurs_emprunts = [
        item["total"]
        for item in emprunts_par_mois
    ]

    # ==========================================
    # 4. ÉVOLUTION MENSUELLE DES PÉNALITÉS
    # ==========================================

    penalites_par_mois = (
        Penalite.objects
        .annotate(mois=TruncMonth("date_creation"))
        .values("mois")
        .annotate(total=Sum("montant"))
        .order_by("mois")
    )

    labels_penalites = [
        item["mois"].strftime("%m/%Y")
        for item in penalites_par_mois
    ]

    valeurs_penalites = [
        float(item["total"])
        for item in penalites_par_mois
    ]

    # ==========================================
    # 5. TOP 5 DES DOCUMENTS LES PLUS EMPRUNTÉS
    # ==========================================

    documents_populaires = (
        Emprunt.objects
        .values("exemplaire__document__titre")
        .annotate(nombre_emprunts=Count("id"))
        .order_by("-nombre_emprunts")[:5]
    )

    # ==========================================
    # 6. TOP 5 DES ABONNÉS LES PLUS ACTIFS
    # ==========================================

    abonnes_actifs = (
        Emprunt.objects
        .values("abonne__username")
        .annotate(nombre_emprunts=Count("id"))
        .order_by("-nombre_emprunts")[:5]
    )

    # ==========================================
    # 7. DONNÉES POUR LES GRAPHIQUES
    # ==========================================

    repartition_emprunts = [
        demandes_attente,
        emprunts_actifs,
        emprunts_termines,
    ]

    context = {
        # Emprunts
        "total_emprunts": total_emprunts,
        "demandes_attente": demandes_attente,
        "emprunts_actifs": emprunts_actifs,
        "emprunts_termines": emprunts_termines,
        "emprunts_retard": emprunts_retard,

        # Retours
        "retours_a_venir": retours_a_venir[:10],
        "nombre_retours_a_venir": nombre_retours_a_venir,

        # Pénalités
        "total_penalites": total_penalites,
        "nombre_penalites": nombre_penalites,
        "total_jours_retard": total_jours_retard,

        # Graphiques
        "labels_emprunts": json.dumps(labels_emprunts),
        "valeurs_emprunts": json.dumps(valeurs_emprunts),
        "labels_penalites": json.dumps(labels_penalites),
        "valeurs_penalites": json.dumps(valeurs_penalites),
        "repartition_emprunts": json.dumps(repartition_emprunts),

        # Classements
        "documents_populaires": documents_populaires,
        "abonnes_actifs": abonnes_actifs,
    }

    return render(
        request,
        "documents/statistiques_bibliotheque.html",
        context
    )
