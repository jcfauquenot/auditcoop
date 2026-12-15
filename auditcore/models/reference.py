"""
Reference Data - Opquast Quality Web v4 + RGAA 4.1
===================================================

Opquast rule mappings and reference data.
CC BY-SA 4.0 Opquast - https://www.opquast.com
RGAA 4.1 - https://accessibilite.numerique.gouv.fr/methode/rgaa/
"""

from typing import Dict, List

# ──────────────────────────────────────────────────────────────────────────────
# OPQUAST PAGE-LEVEL RULE MAPPINGS
# Maps automated test rule IDs to Opquast rule numbers
# ──────────────────────────────────────────────────────────────────────────────

OPQUAST_PAGE_RULES: Dict[str, str] = {
    # Images & media
    "image-alt": "111, 112, 113",
    "input-image-alt": "112",
    "video-caption": "117",
    "no-autoplay-audio": "120",

    # Forms
    "label": "67",
    "select-name": "67",
    "autocomplete-valid": "11.13",  # RGAA ref, but related to Opquast 93

    # Links & navigation
    "link-name": "131",
    "bypass": "159",
    "meta-refresh": "232",

    # Structure & semantics
    "document-title": "97",
    "html-has-lang": "125",
    "heading-order": "227",
    "empty-heading": "227",
    "page-has-heading-one": "227",
    "list": "228",
    "listitem": "228",
    "td-headers-attr": "236",
    "th-has-data-cells": "236",
    "duplicate-id-aria": "229",

    # Viewport & mobile
    "meta-viewport": "188",
    "reflow-320": "189",

    # Color & contrast
    "color-contrast": "177",

    # Keyboard & focus
    "focus-invisible": "160",
    "clavier-aucun": "161",
    "clavier-piege": "161",
    "tabindex": "12.8",  # RGAA ref

    # Opquast-specific automated checks (custom rule IDs)
    "opq-meta-description": "3",
    "opq-titre": "97, 98",
    "opq-favicon": "99",
    "opq-lang": "125",
    "opq-charset": "225, 226",
    "opq-viewport": "189",
    "opq-zoom": "188",
    "opq-refresh": "232",
    "opq-ids-doubles": "229",
    "opq-types-champs": "93",
    "opq-noopener": "25",
    "opq-autoplay": "119, 120",
    "opq-justifie": "186",
    "opq-copie": "230",
    "opq-menu-contextuel": "231",
    "opq-tableaux": "237",
    "opq-contenu-mixte": "195",
    "opq-lien-confidentialite": "14",
    "opq-lien-mentions": "96",
    "opq-lien-cgv": "45",
    "opq-lien-plan": "166",
    "opq-titres-identiques": "98",
    "opq-lien-casse": "147",
}

# ──────────────────────────────────────────────────────────────────────────────
# OPQUAST SITE-LEVEL RULE MAPPINGS
# Server/configuration level checks
# ──────────────────────────────────────────────────────────────────────────────

OPQUAST_SITE_RULES: Dict[str, str] = {
    "opq-https": "192",
    "opq-hsts": "194",
    "opq-nosniff": "201",
    "opq-csp": "207",
    "opq-cadres": "206",
    "opq-referrer": "24",
    "opq-divulgation": "208",
    "opq-mime": "202",
    "opq-charset-entete": "221",
    "opq-compression": "219",
    "opq-cache": "220",
    "opq-robots": "212",
    "opq-sitemap": "213",
    "opq-404": "215",
    "opq-404-perso": "216",
    "opq-www": "211",
}

# ──────────────────────────────────────────────────────────────────────────────
# ALL OPQUAST RULES (combined)
# ──────────────────────────────────────────────────────────────────────────────

OPQUAST_ALL_RULES: Dict[str, str] = {**OPQUAST_PAGE_RULES, **OPQUAST_SITE_RULES}

# ──────────────────────────────────────────────────────────────────────────────
# RGAA 4.1 REFERENCE DATA
# ──────────────────────────────────────────────────────────────────────────────

# RGAA Themes (13 thèmes)
RGAA_THEMES: Dict[str, Dict] = {
    "1": {"nom": "Images", "critères": 9},
    "2": {"nom": "Cadres", "critères": 2},
    "3": {"nom": "Couleurs", "critères": 4},
    "4": {"nom": "Multimédia", "critères": 11},
    "5": {"nom": "Tableaux", "critères": 7},
    "6": {"nom": "Liens", "critères": 6},
    "7": {"nom": "Scripts", "critères": 6},
    "8": {"nom": "Éléments obligatoires", "critères": 9},
    "9": {"nom": "Structure de l'information", "critères": 6},
    "10": {"nom": "Présentation de l'information", "critères": 11},
    "11": {"nom": "Formulaires", "critères": 13},
    "12": {"nom": "Navigation", "critères": 9},
    "13": {"nom": "Consultation", "critères": 8},
}

# Total: 106 critères RGAA 4.1

# RGAA Criteria that can be TESTED AUTOMATICALLY (without axe-core)
# These are the ones we can detect with our own JS/Playwright
RGAA_AUTOMATED_CRITERIA: Dict[str, Dict] = {
    # Thème 1 - Images
    "1.1": {"theme": "1", "description": "Chaque image de décoration est-elle correctement ignorée par les technologies d'assistance ?", "opquast": "111, 112, 113", "testable": True},
    "1.2": {"theme": "1", "description": "Chaque image porteuse d'information a-t-elle une alternative textuelle ?", "opquast": "111, 112, 113", "testable": True},
    "1.3": {"theme": "1", "description": "Les alternatives des images sont-elles pertinentes ?", "opquast": "113", "testable": False, "manual": True},
    "1.4": {"theme": "1", "description": "Les images de décoration sont-elles ignorées ?", "opquast": "111", "testable": True},
    "1.5": {"theme": "1", "description": "Les images légendées ont-elles une alternative ?", "opquast": "111", "testable": True},
    "1.6": {"theme": "1", "description": "Les images-map ont-elles des alternatives ?", "opquast": "112", "testable": True},
    "1.7": {"theme": "1", "description": "Les images SVG ont-elles une alternative ?", "opquast": "113", "testable": True},
    "1.8": {"theme": "1", "description": "Les images objets ont-elles une alternative ?", "opquast": "113", "testable": True},
    "1.9": {"theme": "1", "description": "Les images CAPTCHA ont-elles une alternative ?", "opquast": "", "testable": False, "manual": True},

    # Thème 2 - Cadres
    "2.1": {"theme": "2", "description": "Chaque cadre a-t-il un titre ?", "opquast": "", "testable": True},
    "2.2": {"theme": "2", "description": "Les titres de cadres sont-ils pertinents ?", "opquast": "", "testable": False, "manual": True},

    # Thème 3 - Couleurs
    "3.1": {"theme": "3", "description": "L'information n'est-elle pas véhiculée uniquement par la couleur ?", "opquast": "176", "testable": False, "manual": True},
    "3.2": {"theme": "3", "description": "Le contraste est-il suffisant ?", "opquast": "177", "testable": True},
    "3.3": {"theme": "3", "description": "Les couleurs de fond et de texte sont-elles définies ?", "opquast": "", "testable": True},
    "3.4": {"theme": "3", "description": "Les contrastes en mode inversé sont-ils suffisants ?", "opquast": "", "testable": False, "manual": True},

    # Thème 4 - Multimédia
    "4.1": {"theme": "4", "description": "Les vidéos ont-elles des sous-titres synchronisés ?", "opquast": "117", "testable": True},
    "4.2": {"theme": "4", "description": "Les audios ont-ils une transcription ?", "opquast": "116", "testable": True},
    "4.3": {"theme": "4", "description": "Les médias temporels ont-ils une alternative ?", "opquast": "117", "testable": True},
    "4.4": {"theme": "4", "description": "Les sous-titres sont-ils pertinents ?", "opquast": "117", "testable": False, "manual": True},
    "4.5": {"theme": "4", "description": "L'audiodescription est-elle fournie si nécessaire ?", "opquast": "", "testable": False, "manual": True},
    "4.6": {"theme": "4", "description": "Le lecteur média est-il accessible ?", "opquast": "", "testable": False, "manual": True},
    "4.7": {"theme": "4", "description": "Les médias ne démarrent pas automatiquement ?", "opquast": "119, 120", "testable": True},
    "4.8": {"theme": "4", "description": "Les médias peuvent être arrêtés ?", "opquast": "", "testable": False, "manual": True},
    "4.9": {"theme": "4", "description": "Les médias peuvent être mis en pause ?", "opquast": "", "testable": False, "manual": True},
    "4.10": {"theme": "4", "description": "Le son peut être contrôlé ?", "opquast": "120", "testable": True},
    "4.11": {"theme": "4", "description": "Alternative pour média en direct ?", "opquast": "", "testable": False, "manual": True},

    # Thème 5 - Tableaux
    "5.1": {"theme": "5", "description": "Les tableaux de données ont-ils un titre ?", "opquast": "237", "testable": True},
    "5.2": {"theme": "5", "description": "Les en-têtes sont-ils correctement balisés ?", "opquast": "236", "testable": True},
    "5.3": {"theme": "5", "description": "La structure est-elle compréhensible ?", "opquast": "236", "testable": False, "manual": True},
    "5.4": {"theme": "5", "description": "Les cellules sont-elles associées aux en-têtes ?", "opquast": "236", "testable": True},
    "5.5": {"theme": "5", "description": "Les tableaux complexes sont-ils accessibles ?", "opquast": "", "testable": False, "manual": True},
    "5.6": {"theme": "5", "description": "Les tableaux de mise en page sont-ils linéarisables ?", "opquast": "", "testable": False, "manual": True},
    "5.7": {"theme": "5", "description": "Les tableaux de données sont-ils accessibles ?", "opquast": "236", "testable": True},

    # Thème 6 - Liens
    "6.1": {"theme": "6", "description": "Les intitulés de liens sont-ils explicites ?", "opquast": "131", "testable": False, "manual": True},
    "6.2": {"theme": "6", "description": "Les liens ont-ils un nom accessible ?", "opquast": "131", "testable": True},
    "6.3": {"theme": "6", "description": "Les liens de même libellé ont-ils même destination ?", "opquast": "", "testable": False, "manual": True},
    "6.4": {"theme": "6", "description": "Les nouveaux ouvrent-ils dans nouvelle fenêtre ?", "opquast": "141", "testable": True},
    "6.5": {"theme": "6", "description": "L'utilisateur est-il averti ?", "opquast": "141", "testable": True},
    "6.6": {"theme": "6", "description": "Les liens d'évitement sont-ils fonctionnels ?", "opquast": "159", "testable": True},

    # Thème 7 - Scripts
    "7.1": {"theme": "7", "description": "Les scripts sont-ils compatibles technologies d'assistance ?", "opquast": "", "testable": False, "manual": True},
    "7.2": {"theme": "7", "description": "Les composants ARIA sont-ils accessibles ?", "opquast": "", "testable": False, "manual": True},
    "7.3": {"theme": "7", "description": "Les messages de statut sont-ils annoncés ?", "opquast": "", "testable": False, "manual": True},
    "7.4": {"theme": "7", "description": "Les changements de contexte sont-ils maîtrisés ?", "opquast": "", "testable": False, "manual": True},
    "7.5": {"theme": "7", "description": "La mise à jour de contenu est-elle annoncée ?", "opquast": "", "testable": False, "manual": True},
    "7.6": {"theme": "7", "description": "Les mouvements peuvent être arrêtés ?", "opquast": "", "testable": False, "manual": True},

    # Thème 8 - Éléments obligatoires
    "8.1": {"theme": "8", "description": "La langue par défaut est-elle indiquée ?", "opquast": "125", "testable": True},
    "8.2": {"theme": "8", "description": "Les changements de langue sont-ils signalés ?", "opquast": "125", "testable": True},
    "8.3": {"theme": "8", "description": "La langue est-elle valide ?", "opquast": "125", "testable": True},
    "8.4": {"theme": "8", "description": "La page a-t-elle un titre ?", "opquast": "97, 98", "testable": True},
    "8.5": {"theme": "8", "description": "Le titre est-il pertinent ?", "opquast": "98", "testable": False, "manual": True},
    "8.6": {"theme": "8", "description": "Les métadonnées sont-elles présentes ?", "opquast": "3", "testable": True},
    "8.7": {"theme": "8", "description": "Le doctype est-il valide ?", "opquast": "", "testable": True},
    "8.8": {"theme": "8", "description": "Le code est-il valide ?", "opquast": "", "testable": True},
    "8.9": {"theme": "8", "description": "Les ID sont-ils uniques ?", "opquast": "229", "testable": True},

    # Thème 9 - Structure
    "9.1": {"theme": "9", "description": "La structure des titres est-elle cohérente ?", "opquast": "227", "testable": True},
    "9.2": {"theme": "9", "description": "Les zones de regroupement sont-elles présentes ?", "opquast": "9, 10", "testable": True},
    "9.3": {"theme": "9", "description": "Les listes sont-elles correctement structurées ?", "opquast": "228", "testable": True},
    "9.4": {"theme": "9", "description": "Les citations sont-elles balisées ?", "opquast": "", "testable": True},
    "9.5": {"theme": "9", "description": "Les abréviations sont-elles développées ?", "opquast": "", "testable": True},
    "9.6": {"theme": "9", "description": "Les en-têtes de section sont-ils pertinents ?", "opquast": "", "testable": False, "manual": True},

    # Thème 10 - Présentation
    "10.1": {"theme": "10", "description": "Les styles CSS sont-ils séparés ?", "opquast": "", "testable": True},
    "10.2": {"theme": "10", "description": "L'ordre de lecture est-il cohérent ?", "opquast": "", "testable": False, "manual": True},
    "10.3": {"theme": "10", "description": "La prise de focus est-elle visible ?", "opquast": "160", "testable": True},
    "10.4": {"theme": "10", "description": "Le viewport est-il configuré ?", "opquast": "188, 189", "testable": True},
    "10.5": {"theme": "10", "description": "Le contenu est-il redimensionnable ?", "opquast": "188", "testable": True},
    "10.6": {"theme": "10", "description": "Les liens dans texte sont-ils distincts ?", "opquast": "", "testable": True},
    "10.7": {"theme": "10", "description": "Le focus est-il visible partout ?", "opquast": "160", "testable": False, "manual": True},
    "10.8": {"theme": "10", "description": "Pas de contenu clignotant ?", "opquast": "", "testable": True},
    "10.9": {"theme": "10", "description": "Pas de défilement horizontal ?", "opquast": "189", "testable": True},
    "10.10": {"theme": "10", "description": "Espacement suffisant ?", "opquast": "", "testable": False, "manual": True},
    "10.11": {"theme": "10", "description": "Reflow 320px ?", "opquast": "189", "testable": True},

    # Thème 11 - Formulaires
    "11.1": {"theme": "11", "description": "Chaque champ a-t-il une étiquette ?", "opquast": "67", "testable": True},
    "11.2": {"theme": "11", "description": "Les étiquettes sont-elles pertinentes ?", "opquast": "67", "testable": False, "manual": True},
    "11.3": {"theme": "11", "description": "Les champs obligatoires sont-ils indiqués ?", "opquast": "69", "testable": True},
    "11.4": {"theme": "11", "description": "Les regroupements de champs sont-ils légendés ?", "opquast": "", "testable": True},
    "11.5": {"theme": "11", "description": "Les instructions sont-elles accessibles ?", "opquast": "", "testable": False, "manual": True},
    "11.6": {"theme": "11", "description": "La saisie est-elle facilitée ?", "opquast": "93", "testable": True},
    "11.7": {"theme": "11", "description": "Le format attendu est-il indiqué ?", "opquast": "93", "testable": True},
    "11.8": {"theme": "11", "description": "Les erreurs sont-elles détectées ?", "opquast": "", "testable": False, "manual": True},
    "11.9": {"theme": "11", "description": "Les boutons ont-ils un nom accessible ?", "opquast": "67", "testable": True},
    "11.10": {"theme": "11", "description": "Les erreurs sont-elles signalées avec aide ?", "opquast": "77, 78", "testable": False, "manual": True},
    "11.11": {"theme": "11", "description": "La soumission est-elle confirmée ?", "opquast": "83", "testable": False, "manual": True},
    "11.12": {"theme": "11", "description": "La protection anti-robot est-elle accessible ?", "opquast": "", "testable": False, "manual": True},
    "11.13": {"theme": "11", "description": "L'autocomplétion est-elle valide ?", "opquast": "93", "testable": True},

    # Thème 12 - Navigation
    "12.1": {"theme": "12", "description": "La navigation est-elle cohérente ?", "opquast": "", "testable": False, "manual": True},
    "12.2": {"theme": "12", "description": "Deux systèmes de navigation ?", "opquast": "102", "testable": True},
    "12.3": {"theme": "12", "description": "Le plan du site est-il accessible ?", "opquast": "166", "testable": True},
    "12.4": {"theme": "12", "description": "Le fil d'Ariane est-il présent ?", "opquast": "", "testable": True},
    "12.5": {"theme": "12", "description": "Le titre de page est-il unique ?", "opquast": "98", "testable": True},
    "12.6": {"theme": "12", "description": "Le focus est-il géré ?", "opquast": "160", "testable": True},
    "12.7": {"theme": "12", "description": "Les raccourcis clavier sont-ils fonctionnels ?", "opquast": "159", "testable": True},
    "12.8": {"theme": "12", "description": "L'ordre de tabulation est-il logique ?", "opquast": "162", "testable": False, "manual": True},
    "12.9": {"theme": "12", "description": "Pas de piège clavier ?", "opquast": "161", "testable": True},

    # Thème 13 - Consultation
    "13.1": {"theme": "13", "description": "Pas de rafraîchissement automatique ?", "opquast": "232", "testable": True},
    "13.2": {"theme": "13", "description": "Pas de redirection automatique ?", "opquast": "232", "testable": True},
    "13.3": {"theme": "13", "description": "Le temps de session est-il géré ?", "opquast": "167", "testable": False, "manual": True},
    "13.4": {"theme": "13", "description": "L'utilisateur peut prolonger ?", "opquast": "167", "testable": False, "manual": True},
    "13.5": {"theme": "13", "description": "Les interruptions peuvent être différées ?", "opquast": "", "testable": False, "manual": True},
    "13.6": {"theme": "13", "description": "La sauvegarde est-elle possible ?", "opquast": "", "testable": False, "manual": True},
    "13.7": {"theme": "13", "description": "Pas de perte de données ?", "opquast": "", "testable": False, "manual": True},
    "13.8": {"theme": "13", "description": "Les contenus en mouvement peuvent être arrêtés ?", "opquast": "", "testable": False, "manual": True},
}

# RGAA Manual Checks (critères non testables automatiquement)
RGAA_MANUAL_CHECKS: List[tuple[str, str]] = [
    ("1.3", "Les alternatives des images sont-elles pertinentes ?"),
    ("1.9", "Les images CAPTCHA ont-elles une alternative accessible ?"),
    ("2.2", "Les titres de cadres sont-ils pertinents ?"),
    ("3.1", "Une information est-elle transmise uniquement par la couleur ?"),
    ("3.4", "Les contrastes en mode inversé sont-ils suffisants ?"),
    ("4.4", "Les sous-titres sont-ils pertinents et synchronisés ?"),
    ("4.5", "L'audiodescription est-elle fournie si nécessaire ?"),
    ("4.6", "Le lecteur média est-il accessible au clavier ?"),
    ("4.8", "Les médias peuvent-ils être arrêtés par l'utilisateur ?"),
    ("4.9", "Les médias peuvent-ils être mis en pause ?"),
    ("4.11", "Une alternative est-elle fournie pour les médias en direct ?"),
    ("5.3", "La structure des tableaux complexes est-elle compréhensible ?"),
    ("5.5", "Les tableaux complexes sont-ils accessibles ?"),
    ("5.6", "Les tableaux de mise en page se linéarisent-ils correctement ?"),
    ("6.1", "Les intitulés de liens sont-ils explicites hors contexte ?"),
    ("6.3", "Les liens de même libellé ont-ils la même destination ?"),
    ("7.1", "Les scripts sont-ils compatibles avec les technologies d'assistance ?"),
    ("7.2", "Les composants ARIA sont-ils correctement implémentés ?"),
    ("7.3", "Les messages de statut sont-ils annoncés ?"),
    ("7.4", "Les changements de contexte sont-ils maîtrisés ?"),
    ("7.5", "La mise à jour de contenu est-elle annoncée ?"),
    ("7.6", "Les mouvements peuvent-ils être arrêtés ?"),
    ("8.5", "Le titre de chaque page est-il pertinent ?"),
    ("9.6", "Les en-têtes de section sont-ils pertinents ?"),
    ("10.2", "L'ordre de lecture est-il cohérent sans CSS ?"),
    ("10.7", "Le focus est-il visible partout (test manuel) ?"),
    ("10.10", "L'espacement du texte est-il suffisant ?"),
    ("11.2", "Les étiquettes de champs sont-elles pertinentes ?"),
    ("11.5", "Les instructions de saisie sont-elles accessibles ?"),
    ("11.8", "Les erreurs de saisie sont-elles détectées ?"),
    ("11.10", "Les erreurs de formulaire sont-elles signalées clairement avec aide à la correction ?"),
    ("11.11", "La soumission d'un formulaire est-elle confirmée ?"),
    ("11.12", "La protection anti-robot est-elle accessible ?"),
    ("12.1", "La navigation est-elle cohérente entre les pages ?"),
    ("12.8", "L'ordre de tabulation est-il logique ?"),
    ("13.3", "Le temps de session est-il indiqué ?"),
    ("13.4", "L'utilisateur peut-il prolonger sa session ?"),
    ("13.5", "Les interruptions peuvent-elles être différées ?"),
    ("13.6", "La sauvegarde des données est-elle possible ?"),
    ("13.7", "Pas de perte de données en cas d'expiration ?"),
    ("13.8", "Les contenus en mouvement peuvent-ils être arrêtés ?"),
]

# ──────────────────────────────────────────────────────────────────────────────
# MAPPINGS CROISÉS OPQUAST ↔ RGAA
# ──────────────────────────────────────────────────────────────────────────────

# Correspondance Opquast → RGAA (principales correspondances)
OPQUAST_TO_RGAA: Dict[str, List[str]] = {
    "3": ["8.6"],
    "14": ["8.6"],
    "25": ["6.4"],
    "67": ["11.1", "11.9"],
    "69": ["11.3"],
    "93": ["11.6", "11.7", "11.13"],
    "96": ["8.6"],
    "97": ["8.4"],
    "98": ["8.5", "12.5"],
    "99": ["8.6"],
    "111": ["1.1", "1.2", "1.4", "1.5"],
    "112": ["1.6"],
    "113": ["1.2", "1.3", "1.7", "1.8"],
    "116": ["4.2"],
    "117": ["4.1", "4.3"],
    "119": ["4.7"],
    "120": ["4.7", "4.10"],
    "125": ["8.1", "8.2", "8.3"],
    "131": ["6.2"],
    "141": ["6.4", "6.5"],
    "159": ["6.6", "12.7"],
    "160": ["10.3", "10.7", "12.6"],
    "161": ["12.9"],
    "162": ["12.8"],
    "166": ["12.3"],
    "167": ["13.3", "13.4"],
    "176": ["3.1"],
    "177": ["3.2"],
    "186": ["10.8"],
    "188": ["10.4", "10.5"],
    "189": ["10.9", "10.11"],
    "192": ["13.1"],
    "194": ["13.1"],
    "195": ["4.7"],
    "227": ["9.1"],
    "228": ["9.3"],
    "229": ["8.9"],
    "230": ["10.8"],
    "231": ["10.8"],
    "232": ["13.1", "13.2"],
    "236": ["5.2", "5.4", "5.7"],
    "237": ["5.1"],
}

# Correspondance inverse RGAA → Opquast
RGAA_TO_OPQUAST: Dict[str, List[str]] = {}
for opq, rgaa_list in OPQUAST_TO_RGAA.items():
    for rgaa in rgaa_list:
        RGAA_TO_OPQUAST.setdefault(rgaa, []).append(opq)

# ──────────────────────────────────────────────────────────────────────────────
# MANUAL RULES (Opquast - déjà dans violation.py)
# ──────────────────────────────────────────────────────────────────────────────

# Rule categories for reporting
OPQUAST_CATEGORIES: Dict[str, List[str]] = {
    "strategie": [str(i) for i in range(1, 15)],
    "conception": [str(i) for i in range(15, 36)],
    "contenus": [str(i) for i in range(36, 72)],
    "presentation": [str(i) for i in range(72, 108)],
    "developpement": [str(i) for i in range(108, 148)],
    "accessibilite": [str(i) for i in range(148, 182)],
    "qualite_code": [str(i) for i in range(182, 210)],
    "securite": [str(i) for i in range(210, 220)],
    "performance": [str(i) for i in range(220, 230)],
    "referencement": [str(i) for i in range(230, 240)],
    "maintenance": [str(i) for i in range(240, 248)],
}

# Reverse mapping: rule number -> category
OPQUAST_RULE_TO_CATEGORY: Dict[str, str] = {}
for cat, rules in OPQUAST_CATEGORIES.items():
    for rule in rules:
        OPQUAST_RULE_TO_CATEGORY[rule] = cat

# Category labels in French
OPQUAST_CATEGORY_LABELS: Dict[str, str] = {
    "strategie": "Stratégie",
    "conception": "Conception",
    "contenus": "Contenus",
    "presentation": "Présentation",
    "developpement": "Développement",
    "accessibilite": "Accessibilité",
    "qualite_code": "Qualité du code",
    "securite": "Sécurité",
    "performance": "Performance",
    "referencement": "Référencement",
    "maintenance": "Maintenance",
}

# RGAA Theme labels
RGAA_THEME_LABELS: Dict[str, str] = {k: v["nom"] for k, v in RGAA_THEMES.items()}