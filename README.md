# auditcoop — Opquast Quality Web v4 + RGAA 4.1 + WCAG (axe-core) Audit Framework

> **Version MVC allégée** — Tests Opquast + RGAA + axe-core WCAG 2.1/2.2.

Un framework Python léger et modulaire pour auditer la qualité web selon les référentiels **Opquast Qualité Web v4** (2020), **RGAA 4.1** (2023) et **WCAG 2.1/2.2** via **axe-core**.

## 🚀 Installation

```bash
# Cloner le projet
git clone https://github.com/jcfauquenot/auditcoop.git
cd auditcoop

# Créer un environnement virtuel
python -m venv .venv
source .venv/bin/activate  # Linux/macOS
# .venv\Scripts\activate   # Windows

# Installer les dépendances
pip install -r requirements.txt

# Installer Chromium pour Playwright
playwright install chromium
```

> **Nouveau** : Pour les tests WCAG via axe-core, installez aussi `axe-playwright-python` (inclus dans requirements.txt).

## 📋 Utilisation

```bash
# Audit complet Opquast + RGAA (20 pages max, rapport Excel)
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

# Opquast seulement (sans RGAA)
python main.py https://exemple.fr --no-rgaa

# 🆕 Audit complet Opquast + RGAA + WCAG (axe-core)
python main.py https://exemple.fr --axe --format html,json,excel

# 🆕 Tags axe-core personnalisés (ex: WCAG 2.2 AA + Section 508)
python main.py https://exemple.fr --axe --axe-tags "wcag22aa,section508,best-practice"
```

### Options principales

| Option | Défaut | Description |
|--------|--------|-------------|
| `--max-pages` | 20 | Nombre max de pages à auditer |
| `--max-depth` | 3 | Profondeur max de crawl |
| `--scope` | multi_page | `single_page`, `multi_page`, `full_site`, `sitemap`, `url_list` |
| `--format` | excel | Formats: `excel`, `html`, `json` (séparés par virgules) |
| `--sortie` | rapport_opquast_rgaa | Nom de base des fichiers de sortie |
| `--output-dir` | ./reports | Dossier de destination |
| `--ignorer-robots` | false | Ignorer robots.txt |
| `--no-site-checks` | false | Désactiver vérifications serveur (HTTPS, en-têtes, etc.) |
| `--no-manual-rules` | false | Ne pas inclure les règles manuelles |
| `--no-rgaa` | false | Désactiver les tests RGAA (Opquast seulement) |
| `--axe` | false | 🆕 Activer tests WCAG axe-core (WCAG 2.1 AA + best practices) |
| `--axe-tags` | wcag21aa,best-practice | 🆕 Tags axe-core à tester (séparés par virgules) |
| `--viewport` | 1280x800 | Taille viewport `WxH` |
| `--timeout` | 30000 | Timeout page en ms |

### Tags axe-core courants

| Tag | Description |
|-----|-------------|
| `wcag2a` | WCAG 2.0 Level A |
| `wcag2aa` | WCAG 2.0 Level AA |
| `wcag21a` | WCAG 2.1 Level A |
| `wcag21aa` | WCAG 2.1 Level AA (défaut) |
| `wcag22aa` | WCAG 2.2 Level AA |
| `best-practice` | Bonnes pratiques Deque (défaut) |
| `section508` | Section 508 US |
| `act` | Règles ACT (Accessibility Conformance Testing) |

## 📊 Rapports générés

### Excel (`.xlsx`)
- **Constats Opquast+RGAA+WCAG** : Tous les constats automatisés triés par gravité (colonnes Opquast · RGAA · WCAG)
- **Opquast à vérifier** : 21 règles nécessitant un jugement humain (C/NC/NA)
- **RGAA à vérifier** : 49 critères nécessitant un jugement humain (C/NC/NA)
- **Pages** : Liste des pages auditées avec score Opquast
- **Statistiques** : Score global, répartition par gravité, top 10 règles/pages, stats axe-core

### HTML (`.html`)
Rapport interactif avec :
- Score global et métriques clés
- Constats groupés par gravité (détails dépliables, refs Opquast en bleu · RGAA en vert · WCAG en violet)
- Listes des vérifications manuelles séparées Opquast / RGAA
- Tableau des pages auditées
- 🆕 Icônes source : 🔵 Opquast · 🟢 RGAA · 🟣 WCAG (axe-core) avec liens vers doc Deque

### JSON (`.json`)
Export complet pour intégration CI/CD ou traitement ultérieur.

## 🏗️ Architecture MVC

```
auditcoop/
├── main.py                    # Point d'entrée CLI
├── requirements.txt
├── README.md
└── auditcore/                 # Package principal
    ├── __init__.py            # Exports publics
    ├── models/                # Modèles de données
    │   ├── __init__.py
    │   ├── violation.py       # OpquastViolation, ViolationSeverity, règles manuelles
    │   ├── audit.py           # AuditConfig, AuditResult, PageAuditResult, AuditStatistics
    │   └── reference.py       # Mappings Opquast + RGAA (106 critères, 13 thèmes)
    ├── controllers/           # Orchestration
    │   ├── __init__.py
    │   └── audit_controller.py # Crawl + audit + statistiques
    ├── services/              # Services externes
    │   ├── __init__.py
    │   ├── browser.py         # Wrapper Playwright (navigation, crawl, robots.txt, sitemap)
    │   ├── opquast_tester.py  # Logique tests Opquast + RGAA (page + site)
    │   └── axe_tester.py      # 🆕 Wrapper axe-playwright-python (WCAG)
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

## 🔧 Tests couverts

### Opquast v4 — Niveau Page (automatisés)
- **Méta-données** : description, titre, favicon, langue, charset
- **Viewport** : présence, zoom autorisé
- **Formulaires** : labels, types appropriés (email, tel, url, search, password)
- **Liens** : `target=_blank` sans `noopener`, libellés, liens légaux
- **Médias** : autoplay, tableaux sans caption
- **Code** : IDs dupliqués, texte justifié, blocage copie/menu contextuel
- **HTTPS** : contenu mixte (HTTP dans page HTTPS)
- **Titres** : détection titres dupliqués inter-pages

### Opquast v4 — Niveau Site (vérifications serveur)
- **HTTPS/HSTS** : redirection HTTP→HTTPS, en-tête HSTS
- **En-têtes sécurité** : CSP, X-Frame-Options, X-Content-Type-Options, Referrer-Policy
- **Divulgation** : Server, X-Powered-By, versions
- **Performance** : compression (gzip/brotli), cache headers
- **Robots/Sitemap** : présence robots.txt, sitemap.xml exploitable
- **404** : code 404 correct, page personnalisée
- **WWW/non-WWW** : cohérence des deux variantes

### RGAA 4.1 — Automatisés (56 critères testables)
| Thème | Critères | Exemples |
|-------|----------|----------|
| 1. Images | 1.1–1.8 | alt manquants, images décoratives, SVG, images-map |
| 2. Cadres | 2.1 | titres iframes |
| 3. Couleurs | 3.2 | contraste (basique) |
| 4. Multimédia | 4.1–4.3 | sous-titres vidéo, transcription audio |
| 5. Tableaux | 5.1–5.2, 5.4, 5.7 | caption, en-têtes, association cellules |
| 6. Liens | 6.2, 6.6 | nom accessible, liens d'évitement |
| 8. Éléments obligatoires | 8.1–8.3, 8.9 | langue, titres, IDs uniques |
| 9. Structure | 9.1–9.3 | titres (h1, ordre), landmarks, listes |
| 10. Présentation | 10.11 | reflow 320px |
| 11. Formulaires | 11.1, 11.3, 11.9 | labels, champs obligatoires, boutons |
| 12. Navigation | 12.7 | liens d'évitement |

### 🆕 WCAG via axe-core — 400+ règles automatisées
| Catégorie | Exemples |
|-----------|----------|
| **Contraste** | Ratio précis texte/background, gradients, images, pseudo-éléments |
| **ARIA** | Roles/props/states valides, `aria-labelledby`/`describedby` orphelins, `aria-hidden` sur focusable |
| **Clavier** | Focus order, pièges, skip links, focus visible |
| **Formulaires** | Labels associés, `required`/`invalid` states, messages d'erreur |
| **Landmarks** | `main`, `nav`, `banner`, `contentinfo`, `search`, `complementary` |
| **Structure** | Heading order (h1-h6), listes, sections |
| **Médias** | Captions, audio description, contrôles accessibles |
| **Tables** | Headers, scope, caption, summary |
| **Best practices** | Beyond WCAG (touch target size, motion reduction, etc.) |

### Règles manuelles (jugement humain)
- **Opquast** : 21 règles (données personnelles, cookies, achat sans compte, prix, formulaires, alternatives images, navigation clavier, couleur seule, etc.)
- **RGAA** : 49 critères (pertinence alternatives, CAPTCHA, lecteurs média, contrastes inversés, ARIA, focus visible, ordre lecture, anti-robot, temps session, contenus en mouvement, etc.)

> 💡 Les tests axe-core couvrent une grande partie des critères "manuels" RGAA/WCAG de façon automatisée (contraste réel, ARIA complet, structure, etc.), réduisant la charge d'audit manuel.

## 📦 Dépendances

| Package | Version | Usage |
|---------|---------|-------|
| `playwright` | ≥1.40 | Automatisation navigateur (Chromium) |
| `openpyxl` | ≥3.1 | Génération rapports Excel |
| `axe-playwright-python` | ≥0.1.10 | 🆕 Tests WCAG via axe-core (optionnel, via `--axe`) |

**Léger par défaut** : axe-core est optionnel (flag `--axe`). Sans flag, pas de dépendance axe.

## 📄 Licences

| Composant | Licence | Source |
|-----------|---------|--------|
| **Code de ce projet** | **MIT** | — |
| **Règles Opquast Qualité Web v4** | **CC BY-SA 4.0** | © Opquast — https://www.opquast.com |
| **RGAA 4.1** | **Etalab-2.0** | © DINUM — https://accessibilite.numerique.gouv.fr/ |
| **axe-core** | **MPL-2.0** | © Deque Systems — https://github.com/dequelabs/axe-core |

> **⚠️ Important pour usage public** :
> - Le **code** (MIT) : libre, utilisation commerciale autorisée, conservation notice copyright.
> - Les **règles Opquast** (CC BY-SA 4.0) : partage à l'identique obligatoire. Si vous diffusez un rapport contenant les libellés des règles Opquast, vous devez le partager sous CC BY-SA 4.0 et créditer Opquast.
> - Le **RGAA** (Etalab-2.0) : licence ouverte type BSD, réutilisation libre avec mention de la source (DINUM).
> - **axe-core** (MPL-2.0) : licence copyleft faible, modifications du code axe-core à partager, utilisation dans outil plus large autorisée.

## 🤖 Note sur l'origine du code

> **Ce projet a été développé avec l'assistance d'une IA (Nemotron 3 Ultra / OpenCode).**
> 
> L'architecture, les implémentations des tests Opquast/RGAA, l'intégration axe-core, la génération de rapports et la documentation ont été produits en collaboration homme-IA. Le code est revu, testé et validé par un développeur humain avant commit.

## 🤝 Contribution

Les contributions sont les bienvenues ! Merci de :
1. Respecter l'architecture MVC
2. Ajouter des tests pour les nouvelles règles Opquast/RGAA/axe-core
3. Maintenir la légèreté (pas de dépendances inutiles)

## 📚 Références

- [Opquast Qualité Web v4](https://www.opquast.com/fr/qualite-web/referentiel/) — CC BY-SA 4.0
- [RGAA 4.1](https://accessibilite.numerique.gouv.fr/methode/rgaa/) — Etalab-2.0
- [axe-core](https://github.com/dequelabs/axe-core) — MPL-2.0
- [Playwright Python](https://playwright.dev/python/)
- [OpenPyXL](https://openpyxl.readthedocs.io/)