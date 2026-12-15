# AuditOpquast — Opquast Quality Web v4 Audit Framework

> **Version MVC allégée** — Tests Opquast uniquement (sans axe-core, RGAA, WCAG, tests clavier, responsive).

Un framework Python léger et modulaire pour auditer la qualité web selon le référentiel **Opquast Qualité Web v4** (2020).

## 🚀 Installation

```bash
# Cloner le projet
cd auditpy

# Créer un environnement virtuel
python -m venv .venv
source .venv/bin/activate  # Linux/macOS
# .venv\Scripts\activate   # Windows

# Installer les dépendances
pip install -r requirements.txt

# Installer Chromium pour Playwright
playwright install chromium
```

## 📋 Utilisation

```bash
# Audit basique (20 pages max, rapport Excel)
python main.py https://exemple.fr

# Audit complet avec options
python main.py https://exemple.fr \
  --max-pages 50 \
  --max-depth 4 \
  --format excel,html,json \
  --sortie mon_audit \
  --output-dir ./rapports

# Audit page unique (pas de crawl)
python main.py https://exemple.fr --scope single_page

# Ignorer robots.txt (votre propre site uniquement)
python main.py https://exemple.fr --ignorer-robots

# Mode headed (navigateur visible pour debug)
python main.py https://exemple.fr --headed
```

### Options principales

| Option | Défaut | Description |
|--------|--------|-------------|
| `--max-pages` | 20 | Nombre max de pages à auditer |
| `--max-depth` | 3 | Profondeur max de crawl |
| `--scope` | multi_page | `single_page`, `multi_page`, `full_site`, `sitemap`, `url_list` |
| `--format` | excel | Formats: `excel`, `html`, `json` (séparés par virgules) |
| `--sortie` | rapport_opquast | Nom de base des fichiers de sortie |
| `--output-dir` | ./reports | Dossier de destination |
| `--ignorer-robots` | false | Ignorer robots.txt |
| `--no-site-checks` | false | Désactiver vérifications serveur (HTTPS, en-têtes, etc.) |
| `--no-manual-rules` | false | Ne pas inclure les 21 règles manuelles |
| `--viewport` | 1280x800 | Taille viewport `WxH` |
| `--timeout` | 30000 | Timeout page en ms |

## 📊 Rapports générés

### Excel (`.xlsx`)
- **Constats Opquast** : Tous les constats automatisés triés par gravité
- **Opquast à vérifier** : 21 règles nécessitant un jugement humain (C/NC/NA)
- **Pages** : Liste des pages auditées avec score Opquast
- **Statistiques** : Score global, répartition par gravité, top 10 règles/pages

### HTML (`.html`)
Rapport interactif avec :
- Score global et métriques clés
- Constats groupés par gravité (détails dépliables)
- Liste des vérifications manuelles
- Tableau des pages auditées

### JSON (`.json`)
Export complet pour intégration CI/CD ou traitement ultérieur.

## 🏗️ Architecture MVC

```
auditpy/
├── main.py                    # Point d'entrée CLI
├── requirements.txt
├── README.md
└── auditcore/                 # Package principal
    ├── __init__.py            # Exports publics
    ├── models/                # Modèles de données
    │   ├── __init__.py
    │   ├── violation.py       # OpquastViolation, ViolationSeverity, règles manuelles
    │   ├── audit.py           # AuditConfig, AuditResult, PageAuditResult, AuditStatistics
    │   └── reference.py       # Mappings règles Opquast (page + site)
    ├── controllers/           # Orchestration
    │   ├── __init__.py
    │   └── audit_controller.py # Crawl + audit + statistiques
    ├── services/              # Services externes
    │   ├── __init__.py
    │   ├── browser.py         # Wrapper Playwright (navigation, crawl, robots.txt, sitemap)
    │   └── opquast_tester.py  # Logique tests Opquast (page + site)
    ├── views/                 # Générateurs de rapports
    │   ├── __init__.py
    │   ├── excel_report.py
    │   ├── html_report.py
    │   └── json_report.py
    └── utils/                 # Utilitaires
        ├── __init__.py
        ├── url_helpers.py     # Normalisation URLs, filtres same-site
        └── formatters.py      # Formatage durée, scores, gravités
```

## 🔧 Tests Opquast couverts

### Niveau Page (automatisés dans le navigateur)
- **Méta-données** : description, titre, favicon, langue, charset
- **Viewport** : présence, zoom autorisé
- **Formulaires** : labels, types appropriés (email, tel, url, search, password)
- **Liens** : `target=_blank` sans `noopener`, libellés, liens légaux
- **Médias** : autoplay, tableaux sans caption
- **Code** : IDs dupliqués, texte justifié, blocage copie/menu contextuel
- **HTTPS** : contenu mixte (HTTP dans page HTTPS)
- **Titres** : détection titres dupliqués inter-pages

### Niveau Site (vérifications serveur)
- **HTTPS/HSTS** : redirection HTTP→HTTPS, en-tête HSTS
- **En-têtes sécurité** : CSP, X-Frame-Options, X-Content-Type-Options, Referrer-Policy
- **Divulgation** : Server, X-Powered-By, versions
- **Performance** : compression (gzip/brotli), cache headers
- **Robots/Sitemap** : présence robots.txt, sitemap.xml exploitable
- **404** : code 404 correct, page personnalisée
- **WWW/non-WWW** : cohérence des deux variantes

### Règles manuelles (21 règles — jugement humain)
Incluses dans l'onglet "Opquast à vérifier" du rapport Excel (C/NC/NA) :
- Données personnelles, cookies, achat sans compte
- Disponibilité/livraison/frais avant commande
- Prix TTC/HT, champs obligatoires, erreurs formulaires
- Messages de confirmation, immatriculation, 2 moyens de contact
- Alternatives images, transcriptions audio/vidéo
- Libellés liens, avertissement nouvelles fenêtres
- Navigation clavier, limites de temps, couleur seule, styles désactivés

## 📦 Dépendances

| Package | Version | Usage |
|---------|---------|-------|
| `playwright` | ≥1.40 | Automatisation navigateur (Chromium) |
| `openpyxl` | ≥3.1 | Génération rapports Excel |

**Pas de dépendances lourdes** : pas d'axe-core, pas de RGAA/WCAG, pas de tests clavier/responsive complexes.

## 📄 Licence

- Code : MIT
- Règles Opquast : © Opquast, licence **CC BY-SA 4.0** — https://www.opquast.com

## 🤝 Contribution

Les contributions sont les bienvenues ! Merci de :
1. Respecter l'architecture MVC
2. Ajouter des tests pour les nouvelles règles Opquast
3. Maintenir la légèreté (pas de dépendances inutiles)

## 📚 Références

- [Opquast Qualité Web v4](https://www.opquast.com/fr/qualite-web/referentiel/)
- [Playwright Python](https://playwright.dev/python/)
- [OpenPyXL](https://openpyxl.readthedocs.io/)