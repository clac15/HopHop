# HopHop

Application web mobile pour Confluence Transports (projet transversal EPSI B2, 2026-2027) :

- les chauffeurs enregistrent leurs temps de conduite et numérisent leurs bons de commande d'une photo ;
- l'exploitant voit en temps réel qui peut encore rouler et retrouve tous les bons regroupés et triés.

Le cahier des charges complet est dans `Cahier des charges .pdf`.

## Organisation du dépôt

| Dossier | Contenu |
| --- | --- |
| `app/metier/` | Règles métier : calcul des temps de conduite (RM-01 à RM-07), lecture des bons |
| `app/donnees/` | Tables de la base (SQLAlchemy) |
| `app/web/` | Pages web (routes Flask et gabarits) |
| `app/tests/` | Tests automatiques (pytest) |

## Lancer en développement

Prérequis : Python 3.12 et PostgreSQL 16.

```bash
python3.12 -m venv .venv
.venv/bin/pip install -r requirements.txt
cp .env.example .env          # puis remplir les valeurs
.venv/bin/pytest              # lancer les tests
.venv/bin/flask --app app/wsgi.py run --debug
```

## Usage de l'IA

Un assistant IA (Claude, d'Anthropic) a aidé à rédiger le cahier des charges et aide à écrire le code et les fichiers de configuration.
Tout ce qu'il propose est relu, testé et expliqué par moi avant d'être enregistré dans le dépôt.
