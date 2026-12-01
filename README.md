# Bibliothèque Numérique

Application web de gestion d'un fonds documentaire (livres, thèses,
mémoires, articles) : catalogue, recherche multicritère, emprunts,
retours, calcul automatique des pénalités de retard et API REST.

## Technologies

- Backend : Python, Django, Django REST Framework (DRF)
- Frontend : templates Django + Bootstrap
- Base de données : MySQL
- Documentation de l'API : drf-spectacular (Swagger / ReDoc)

## Installation (Windows PowerShell)

```powershell
git clone https://github.com/khalid-walid633/bibliotheque-numerique.git
cd bibliotheque-numerique

python -m venv venv
.\venv\Scripts\Activate.ps1
pip install -r requirements.txt
```

### Base de données MySQL

Créer la base (une seule fois) :

```sql
CREATE DATABASE bibliotheque_numerique CHARACTER SET utf8mb4;
```

### Variables d'environnement (session PowerShell courante)

```powershell
$env:DJANGO_SECRET_KEY = "une-longue-cle-secrete"
$env:MYSQL_PASSWORD = "mot-de-passe-mysql"
# Optionnel : $env:DJANGO_DEBUG = "False"
```

### Lancement

```powershell
python manage.py migrate
python manage.py createsuperuser
python manage.py runserver
```

Ouvrir http://127.0.0.1:8000/ (le compte créé avec `createsuperuser`
a tous les droits du personnel).

### Tests

```powershell
python manage.py test
```

## Rôles

| Rôle | Droits |
|---|---|
| Abonné | consulter le catalogue, demander un emprunt, voir ses emprunts et ses pénalités |
| Bibliothécaire | accepter / refuser les demandes, enregistrer les retours, tableau de bord, statistiques, liste des abonnés |
| Administrateur | tout ce que fait le bibliothécaire + paramètres (durée d'emprunt, tarif de pénalité) + gestion des utilisateurs |

Le catalogue (ajout, modification, suppression de documents et
d'exemplaires) se gère dans l'interface d'administration Django :
`/admin/`.

## Règles de gestion

- Durée d'emprunt par défaut : 14 jours (modifiable dans les paramètres).
- Pénalité = jours de retard × tarif journalier (2 DH par défaut),
  calculée automatiquement à l'enregistrement du retour.
- Un abonné peut avoir au maximum 3 demandes ou emprunts en cours,
  et une seule demande par document.
- La page web et l'API utilisent les mêmes fonctions de
  `documents/services.py`, donc les mêmes règles.

## API REST

Documentation interactive : `/api/docs/` (Swagger) et `/api/redoc/`.

### Catalogue (lecture seule, public)

| Méthode | URL | Description |
|---|---|---|
| GET | `/api/documents/` | Liste paginée des documents |
| GET | `/api/documents/<id>/` | Détail d'un document |

Paramètres de recherche de la liste : `q` (mot-clé), `auteur`,
`categorie`, `categorie_id`, `annee`, `type_document`, `ordering`,
`page`, `page_size`.

### Emprunts (connexion requise)

| Méthode | URL | Qui |
|---|---|---|
| GET | `/api/emprunts/` | abonné (les siens) / personnel (tous) |
| POST | `/api/emprunts/demander/` | abonné |
| GET | `/api/emprunts/<id>/` | propriétaire ou personnel |
| POST | `/api/emprunts/<id>/accepter/` | personnel |
| POST | `/api/emprunts/<id>/refuser/` | personnel |
| POST | `/api/emprunts/<id>/retour/` | personnel |

### Authentification et utilisateurs

| Méthode | URL | Description |
|---|---|---|
| POST | `/api/token/` | obtenir un jeton JWT |
| POST | `/api/token/refresh/` | renouveler le jeton |
| POST | `/api/utilisateurs/inscription/` | inscription d'un abonné |
| GET / PATCH | `/api/utilisateurs/profil/` | consulter / modifier son profil |
| GET | `/api/utilisateurs/` | liste des utilisateurs (personnel) |

### Notifications

`/api/notifications/`, `/api/notifications/non-lues/`,
`/api/notifications/tout-marquer-lu/`,
`/api/notifications/<id>/marquer-lu/`.

## Rappels de retour (optionnel)

```powershell
python manage.py envoyer_notifications
```

Cette commande crée les rappels et les alertes de retard. Elle se
lance à la main ou avec n'importe quel planificateur de tâches.

## Structure du projet

```
config/       réglages Django et routes principales
documents/    catalogue, emprunts, pénalités, notifications
              models.py (données) · services.py (règles de gestion)
              views.py (pages web) · api_*.py (API REST)
users/        utilisateur personnalisé, rôles, API utilisateurs
templates/    gabarit commun (base.html)
static/       CSS et JavaScript
```
