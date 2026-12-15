#!/usr/bin/env python3
"""Pré-diagnostic d'accessibilité et de qualité web : axe-core, RGAA, Opquast, rapports Excel et HTML.

Les règles Opquast (Qualité Web v4, 2020) sont © Opquast, licence CC BY-SA 4.0 : https://www.opquast.com

Installation :
    pip install playwright axe-playwright-python openpyxl
    playwright install chromium
Usage :
    python audit_a11y.py https://exemple.fr --max-pages 20 --sortie rapport
"""
import argparse, html, re, sys
from collections import deque
from datetime import date
from urllib.parse import urldefrag, urljoin, urlparse
from urllib.robotparser import RobotFileParser
from xml.etree import ElementTree

from axe_playwright_python.sync_playwright import Axe
from openpyxl import Workbook
from openpyxl.styles import Alignment, Font, PatternFill
from playwright.sync_api import Error, sync_playwright

# Correspondance INDICATIVE règle axe -> critère RGAA 4.1 (à vérifier et compléter)
RGAA = {
    "image-alt": "1.1", "input-image-alt": "1.1", "area-alt": "1.1", "svg-img-alt": "1.1",
    "role-img-alt": "1.1", "object-alt": "1.1", "frame-title": "2.1", "color-contrast": "3.2",
    "video-caption": "4.3", "no-autoplay-audio": "4.10", "td-headers-attr": "5.7",
    "th-has-data-cells": "5.7", "link-name": "6.2", "button-name": "11.9",
    "input-button-name": "11.9", "duplicate-id-aria": "8.2", "html-has-lang": "8.3",
    "html-lang-valid": "8.4", "document-title": "8.5", "valid-lang": "8.8",
    "heading-order": "9.1", "empty-heading": "9.1", "page-has-heading-one": "9.1",
    "landmark-one-main": "9.2", "region": "9.2", "list": "9.3", "listitem": "9.3",
    "definition-list": "9.3", "dlitem": "9.3", "meta-viewport": "10.4",
    "link-in-text-block": "10.6", "label": "11.1", "select-name": "11.1",
    "autocomplete-valid": "11.13", "bypass": "12.7", "tabindex": "12.8", "meta-refresh": "13.1",
}
# Correspondance INDICATIVE règle axe / test maison -> numéro de règle Opquast v4
OPQ = {
    "image-alt": "111, 112, 113", "input-image-alt": "112", "label": "67", "select-name": "67",
    "link-name": "131", "color-contrast": "177", "document-title": "97", "html-has-lang": "125",
    "heading-order": "227", "empty-heading": "227", "page-has-heading-one": "227",
    "list": "228", "listitem": "228", "td-headers-attr": "236", "th-has-data-cells": "236",
    "meta-viewport": "188", "meta-refresh": "232", "bypass": "159", "video-caption": "117",
    "no-autoplay-audio": "120", "duplicate-id-aria": "229",
    "focus-invisible": "160", "clavier-aucun": "161", "clavier-piege": "161", "reflow-320": "189",
}
# Règles Opquast qui demandent un jugement humain (libellés : Opquast, CC BY-SA 4.0)
OPQUAST_MANUEL = [
    (15, "La procédure d'accès et de rectification des données personnelles est décrite."),
    (28, "L'objectif des cookies et les limitations inhérentes à leur refus sont expliqués."),
    (29, "L'achat d'un produit ou service est possible sans création de compte."),
    (33, "La disponibilité des produits est indiquée avant la validation définitive de la commande."),
    (34, "Le délai de livraison estimé est indiqué avant la validation définitive de la commande."),
    (35, "Les frais de livraison estimés sont indiqués avant la validation définitive de la commande."),
    (55, "Les prix affichés mentionnent le détail des taxes et suppléments éventuels ainsi que le montant hors taxes."),
    (69, "L'étiquette de chaque champ de formulaire indique si la saisie est obligatoire."),
    (77, "En cas de rejet des données saisies dans un formulaire, les champs contenant les données rejetées sont indiqués à l'utilisateur."),
    (78, "En cas de rejet des données saisies dans un formulaire, les raisons du rejet sont indiquées à l'utilisateur."),
    (83, "La soumission d'un formulaire est suivie d'un message indiquant la réussite ou non de l'action souhaitée."),
    (101, "Le numéro d'immatriculation délivré aux sociétés ou organisations au terme des procédures légales d'enregistrement en vigueur dans leur pays est indiqué."),
    (102, "Le site propose au moins deux moyens de contact."),
    (113, "Chaque image porteuse d'information est dotée d'une alternative textuelle appropriée."),
    (116, "Chaque contenu audio et vidéo est accompagné de sa transcription textuelle."),
    (132, "Le libellé de chaque lien décrit sa fonction ou la nature du contenu vers lequel il pointe."),
    (141, "L'utilisateur est averti des ouvertures de nouvelles fenêtres."),
    (162, "La navigation au clavier s'effectue dans un ordre prévisible."),
    (167, "Les limites de temps imposées à une action ou un accès sont indiquées."),
    (176, "L'information n'est pas véhiculée uniquement par la couleur."),
    (178, "Le contenu et le sens de chaque page ne sont pas altérés lorsque les styles sont désactivés."),
]
ORDRE = {"critical": 0, "serious": 1, "moderate": 2, "minor": 3, "à vérifier": 4}
GRAVITE = {"critical": "Critique", "serious": "Grave", "moderate": "Modérée",
           "minor": "Mineure", "à vérifier": "À vérifier"}
MANUEL = [
    ("1.3", "Les alternatives des images sont-elles pertinentes ?"),
    ("4.1", "Les vidéos et audios ont-ils une transcription ou une audiodescription utile ?"),
    ("3.1", "Une information est-elle transmise uniquement par la couleur ?"),
    ("6.1", "Les intitulés de liens sont-ils compréhensibles ?"),
    ("7.1", "Les menus, fenêtres modales et onglets fonctionnent-ils avec un lecteur d'écran (NVDA, VoiceOver) ?"),
    ("8.6", "Le titre de chaque page est-il pertinent ?"),
    ("10.7", "Le focus est-il bien visible partout ?"),
    ("11.10", "Les erreurs de formulaire sont-elles signalées clairement, avec une aide à la correction ?"),
    ("12.8", "L'ordre de tabulation est-il logique ?"),
    ("13.8", "Les contenus en mouvement peuvent-ils être arrêtés ?"),
]
IGNORE_EXT = re.compile(r"\.(pdf|jpe?g|png|gif|svg|webp|zip|docx?|xlsx?|pptx?|mp[34]|css|js|xml)$", re.I)


def normaliser(url):
    return urldefrag(url)[0]


def meme_site(url, hote):
    p = urlparse(url)
    return p.scheme in ("http", "https") and p.netloc == hote and not IGNORE_EXT.search(p.path)


def lire_sitemap(requete, url, vus=None, limite=500):
    """Lit un sitemap ou un index de sitemaps."""
    vus = vus if vus is not None else set()
    if url in vus or len(vus) >= 20:
        return []
    vus.add(url)
    try:
        r = requete.get(url, timeout=15000)
        if not r.ok:
            return []
        racine = ElementTree.fromstring(r.body())
    except (Error, ElementTree.ParseError):
        return []
    locs = [e.text.strip() for e in racine.iter() if e.tag.endswith("loc") and e.text]
    if racine.tag.endswith("sitemapindex"):
        pages = []
        for u in locs:
            pages += lire_sitemap(requete, u, vus, limite)
            if len(pages) >= limite:
                break
        return pages[:limite]
    return locs[:limite]


JS_FOCUS = """() => {
  const e = document.activeElement;
  if (!e || e === document.body || e === document.documentElement) return null;
  if (!e.dataset.a11yId) e.dataset.a11yId = String(Math.random());
  const style = x => { const s = getComputedStyle(x);
    return [s.outlineStyle, s.outlineWidth, s.boxShadow, s.borderColor, s.backgroundColor, s.textDecorationLine].join('|'); };
  const avec = style(e), outline = getComputedStyle(e).outlineStyle;
  e.blur(); const sans = style(e); e.focus({preventScroll: true});
  return {id: e.dataset.a11yId, html: e.outerHTML.slice(0, 160),
          visible: outline === 'auto' || avec !== sans};
}"""


def test_clavier(page, max_tab=150):
    constats, vus, invisibles, repetitions, precedent = [], set(), [], 0, None
    interactifs = page.locator("a[href], button, input:not([type=hidden]), select, textarea").count()
    for _ in range(max_tab):
        page.keyboard.press("Tab")
        f = page.evaluate(JS_FOCUS)
        if f is None:
            if vus:
                break
            continue
        repetitions = repetitions + 1 if f["id"] == precedent else 0
        precedent = f["id"]
        if repetitions >= 3:
            # un iframe ou un lecteur média peut déclencher ce test à tort
            constats.append(("clavier-piege", "à vérifier", "Piège clavier possible", "12.9", "161", f["html"]))
            break
        if f["id"] not in vus:
            vus.add(f["id"])
            if not f["visible"]:
                invisibles.append(f["html"])
    for extrait in invisibles[:10]:
        constats.append(("focus-invisible", "à vérifier", "Focus peut-être invisible", "10.7", "160", extrait))
    if interactifs and not vus:
        constats.append(("clavier-aucun", "serious", "Aucun élément atteint avec Tab", "7.3", "161", ""))
    return constats


def test_320px(page):
    page.set_viewport_size({"width": 320, "height": 640})
    page.wait_for_timeout(500)
    r = page.evaluate("""() => {
      const largeur = document.documentElement.scrollWidth;
      const fautifs = [...document.querySelectorAll('body *')]
        .filter(e => e.getBoundingClientRect().right > 321)
        .slice(0, 5).map(e => e.outerHTML.slice(0, 160));
      return {largeur, fautifs};
    }""")
    if r["largeur"] <= 321:
        return []
    return [("reflow-320", "serious", f"Défilement horizontal à 320 px (largeur : {r['largeur']} px)",
             "10.11", "189", "\n".join(r["fautifs"]))]


def auditer_page(page, axe):
    constats = []
    resultat = axe.run(page).response
    for v in resultat["violations"]:
        for n in v["nodes"]:
            constats.append((v["id"], v.get("impact") or "moderate", v["help"],
                             RGAA.get(v["id"], "7.1" if v["id"].startswith("aria-") else ""),
                             OPQ.get(v["id"], ""), n["html"][:300]))
    for v in resultat["incomplete"]:
        constats.append((v["id"], "à vérifier", v["help"], RGAA.get(v["id"], ""),
                         OPQ.get(v["id"], ""), f"{len(v['nodes'])} élément(s)"))
    constats += test_clavier(page)
    constats += test_320px(page)
    return constats


JS_OPQ = """() => {
  const q = s => [...document.querySelectorAll(s)];
  const court = e => e.outerHTML.slice(0, 160);
  const ids = {}; q('[id]').forEach(e => { ids[e.id] = (ids[e.id] || 0) + 1; });
  const liens = q('a').map(a => ((a.textContent || '') + ' ' + (a.getAttribute('aria-label') || '')).toLowerCase());
  const a_un = re => liens.some(t => re.test(t));
  return {
    titre: document.title.trim(), lang: document.documentElement.lang,
    desc: !!document.querySelector('meta[name=description][content]:not([content=""])'),
    charset: document.characterSet, metaCharset: !!document.querySelector('meta[charset], meta[http-equiv="Content-Type" i]'),
    favicon: !!document.querySelector('link[rel~=icon]'),
    viewport: (document.querySelector('meta[name=viewport]') || {}).content || null,
    refresh: !!document.querySelector('meta[http-equiv="refresh" i]'),
    idsDoubles: Object.keys(ids).filter(k => k && ids[k] > 1).slice(0, 5),
    typesFaux: q('input[type=text], input:not([type])').filter(i =>
      /mail|courriel|tel|phone|url|search|recherche|passw|motdepasse/i.test((i.name || '') + ' ' + (i.id || '') + ' ' + (i.autocomplete || ''))
    ).slice(0, 5).map(court),
    blank: q('a[target=_blank]').filter(a => { const r = (a.rel || '').toLowerCase();
      return a.hostname && a.hostname !== location.hostname && !r.includes('noopener') && !r.includes('noreferrer'); }
    ).slice(0, 5).map(court),
    autoplay: q('video[autoplay], audio[autoplay]').slice(0, 5).map(court),
    justifie: q('p, li').some(e => getComputedStyle(e).textAlign === 'justify'),
    copie: !!(document.oncopy || (document.body && document.body.oncopy)),
    menuCtx: !!(document.oncontextmenu || (document.body && document.body.oncontextmenu)),
    tablesSansTitre: q('table').filter(t => t.querySelector('th') && !t.querySelector('caption')
      && !t.getAttribute('aria-label') && !t.getAttribute('aria-labelledby')).length,
    lienConfidentialite: a_un(/confidentialit|vie priv|données personnelles|donnees personnelles|privacy/),
    lienMentions: a_un(/mentions l[ée]gales|legal notice|imprint/),
    lienCgv: a_un(/conditions g[ée]n[ée]rales|cgv|cgu|terms/),
    lienPlan: a_un(/plan du site|sitemap/),
  };
}"""


def tests_opquast_page(page, https, mixtes):
    """Contrôles Opquast faisables dans le navigateur. Retourne (constats, titre)."""
    f = page.evaluate(JS_OPQ)
    c = []
    ajout = lambda regle, grav, msg, opq, ext="": c.append((regle, grav, msg, "", opq, ext))
    if not f["desc"]:
        ajout("opq-meta-description", "minor", "Pas de métadonnée « description »", "3")
    if not f["titre"]:
        ajout("opq-titre", "moderate", "Titre de page vide", "97, 98")
    if not f["favicon"]:
        ajout("opq-favicon", "minor", "Pas d'appel à une icône de favori dans le code source", "99")
    if not f["lang"]:
        ajout("opq-lang", "moderate", "Langue principale non indiquée dans le code source", "125")
    if not f["metaCharset"] or f["charset"].lower() != "utf-8":
        ajout("opq-charset", "minor", f"Jeu de caractères non déclaré ou différent d'UTF-8 ({f['charset']})", "225, 226")
    vp = f["viewport"]
    if vp is None:
        ajout("opq-viewport", "moderate", "Pas de balise viewport (adaptation mobile)", "189")
    else:
        m = re.search(r"maximum-scale\s*=\s*([\d.]+)", vp)
        if re.search(r"user-scalable\s*=\s*(no|0)", vp) or (m and float(m.group(1)) < 2):
            ajout("opq-zoom", "serious", f"Zoom bloqué par la balise viewport : {vp}", "188")
    if f["refresh"]:
        ajout("opq-refresh", "moderate", "Rafraîchissement ou redirection automatique côté client", "232")
    if f["idsDoubles"]:
        ajout("opq-ids-doubles", "moderate", "Identifiants HTML utilisés plusieurs fois", "229", ", ".join(f["idsDoubles"]))
    if f["typesFaux"]:
        ajout("opq-types-champs", "minor", "Champ mail/téléphone/URL/recherche/mot de passe sans type approprié", "93", "\n".join(f["typesFaux"]))
    if f["blank"]:
        ajout("opq-noopener", "minor", "Lien externe en target=_blank sans rel=noopener/noreferrer", "25", "\n".join(f["blank"]))
    if f["autoplay"]:
        ajout("opq-autoplay", "serious", "Média déclenché automatiquement", "119, 120", "\n".join(f["autoplay"]))
    if f["justifie"]:
        ajout("opq-justifie", "minor", "Texte justifié par les styles", "186")
    if f["copie"]:
        ajout("opq-copie", "moderate", "La copie de contenu semble bloquée", "230")
    if f["menuCtx"]:
        ajout("opq-menu-contextuel", "moderate", "Le menu contextuel semble bloqué", "231")
    if f["tablesSansTitre"]:
        ajout("opq-tableaux", "à vérifier", f"{f['tablesSansTitre']} tableau(x) de données sans titre", "237")
    if https and mixtes:
        ajout("opq-contenu-mixte", "serious", "Ressources http chargées par une page https", "195", "\n".join(sorted(mixtes)[:5]))
    for cle, msg, opq in (("lienConfidentialite", "Aucun lien vers la politique de confidentialité", "14"),
                          ("lienMentions", "Aucun lien vers les mentions légales / l'identité de l'éditeur", "96"),
                          ("lienCgv", "Aucun lien vers les conditions générales (à ignorer hors vente ou service en ligne)", "45"),
                          ("lienPlan", "Aucun lien vers un plan du site", "166")):
        if not f[cle]:
            ajout("opq-lien-" + cle[4:].lower(), "à vérifier", msg, opq)
    return c, f["titre"]


def tests_opquast_site(contexte, depart, hote, en_tetes, robots_ok, sitemap_ok):
    """Contrôles Opquast portant sur le serveur, faits une fois pour tout le site."""
    c, base = [], f"{urlparse(depart).scheme}://{hote}"
    ajout = lambda regle, grav, msg, opq, ext="": c.append((depart, regle, grav, msg, "", opq, ext))
    h = {k.lower(): v for k, v in en_tetes.items()}
    if urlparse(depart).scheme != "https":
        ajout("opq-https", "serious", "Le site est servi en HTTP", "192")
    else:
        try:
            r = contexte.request.get("http://" + hote + "/", timeout=15000)
            if not r.url.startswith("https://"):
                ajout("opq-https", "serious", "La version http ne redirige pas vers https", "192")
        except Error:
            pass
        if "strict-transport-security" not in h:
            ajout("opq-hsts", "moderate", "En-tête Strict-Transport-Security absent", "194")
    if "nosniff" not in h.get("x-content-type-options", "").lower():
        ajout("opq-nosniff", "minor", "En-tête X-Content-Type-Options: nosniff absent", "201")
    csp = h.get("content-security-policy", "")
    if not csp:
        ajout("opq-csp", "minor", "En-tête Content-Security-Policy absent", "207")
    if "x-frame-options" not in h and "frame-ancestors" not in csp:
        ajout("opq-cadres", "moderate", "Aucune restriction d'intégration dans des cadres (X-Frame-Options / frame-ancestors)", "206")
    if "referrer-policy" not in h:
        ajout("opq-referrer", "minor", "En-tête Referrer-Policy absent", "24")
    divulgue = [f"{k}: {h[k]}" for k in ("x-powered-by", "x-aspnet-version") if k in h]
    if re.search(r"\d", h.get("server", "")):
        divulgue.append("server: " + h["server"])
    if divulgue:
        ajout("opq-divulgation", "minor", "Le serveur communique des informations sur ses logiciels", "208", "\n".join(divulgue))
    ct = h.get("content-type", "")
    if not ct:
        ajout("opq-mime", "moderate", "Type MIME non indiqué par le serveur", "202")
    elif "charset" not in ct.lower():
        ajout("opq-charset-entete", "minor", "Jeu de caractères absent de l'en-tête Content-Type", "221")
    if not h.get("content-encoding"):
        ajout("opq-compression", "minor", "Page non compressée (gzip / brotli)", "219")
    if not any(k in h for k in ("cache-control", "etag", "last-modified", "expires")):
        ajout("opq-cache", "minor", "Aucune information de mise en cache envoyée", "220")
    if not robots_ok:
        ajout("opq-robots", "minor", "Pas de fichier robots.txt à la racine", "212")
    if not sitemap_ok:
        ajout("opq-sitemap", "minor", "Pas de fichier sitemap exploitable", "213")
    try:
        r = contexte.request.get(base + "/opquast-test-page-inexistante-7f3a", timeout=15000)
        if r.status != 404:
            ajout("opq-404", "moderate", f"Une page inexistante renvoie le code HTTP {r.status} au lieu de 404", "215")
        elif len(r.body()) < 1000:
            ajout("opq-404-perso", "à vérifier", "La page d'erreur 404 semble non personnalisée (contenu très court)", "216")
    except Error:
        pass
    if not re.fullmatch(r"[\d.:\[\]]+|localhost", hote.split(":")[0]) and ":" not in hote:
        alt = hote[4:] if hote.startswith("www.") else "www." + hote
        try:
            contexte.request.get(f"{urlparse(depart).scheme}://{alt}/", timeout=15000)
        except Error:
            ajout("opq-www", "à vérifier", f"L'adresse {alt} ne répond pas : le site doit fonctionner avec et sans www", "211")
    return c


def explorer(depart, max_pages, respecter_robots=True):
    hote = urlparse(depart).netloc
    constats, pages, erreurs, titres = [], [], [], {}
    with sync_playwright() as p:
        navigateur = p.chromium.launch()
        contexte = navigateur.new_context(viewport={"width": 1280, "height": 800})
        base = f"{urlparse(depart).scheme}://{hote}"
        robots, robots_ok = RobotFileParser(), False
        try:
            r = contexte.request.get(base + "/robots.txt", timeout=15000)
            robots_ok = r.ok
            robots.parse(r.text().splitlines() if r.ok else [])
        except Error:
            robots.parse([])
        sitemaps = robots.site_maps() or [base + "/sitemap.xml"]
        file, origine, urls_sitemap = deque([normaliser(depart)]), {}, []
        for s in sitemaps:
            urls_sitemap += [normaliser(u) for u in lire_sitemap(contexte.request, s)]
        for u in urls_sitemap:
            origine.setdefault(u, "sitemap")
        file.extend(urls_sitemap)
        connus, finales = set(file), set()
        axe, en_tetes_depart = Axe(), {}
        while file and len(pages) < max_pages:
            url = file.popleft()
            if not meme_site(url, hote):
                continue
            if respecter_robots and not robots.can_fetch("*", url):
                continue
            page = contexte.new_page()
            mixtes = set()
            page.on("request", lambda r, m=mixtes: m.add(r.url) if r.url.startswith("http://") else None)
            try:
                reponse = page.goto(url, wait_until="load", timeout=30000)
                finale = normaliser(page.url)
                if not reponse or not reponse.ok:
                    statut = reponse.status if reponse else "?"
                    erreurs.append((url, f"HTTP {statut}"))
                    src = origine.get(url, "")
                    if src:
                        constats.append((src if src != "sitemap" else url, "opq-lien-casse", "moderate",
                                         f"Lien interne en erreur (HTTP {statut}) : {url}", "", "147", ""))
                    continue
                if "html" not in reponse.headers.get("content-type", "") or finale in finales \
                        or urlparse(finale).netloc != hote:
                    continue
                finales.add(finale)
                if not pages:
                    en_tetes_depart = reponse.headers
                page.wait_for_timeout(1000)
                liens = page.eval_on_selector_all("a[href]", "els => els.map(a => a.getAttribute('href'))")
                for h in liens:
                    u = normaliser(urljoin(finale, h))
                    if u not in connus and meme_site(u, hote):
                        connus.add(u)
                        origine[u] = finale
                        file.append(u)
                print(f"[{len(pages) + 1}/{max_pages}] {finale}", file=sys.stderr)
                trouves = auditer_page(page, axe)
                opq, titre = tests_opquast_page(page, finale.startswith("https"), mixtes)
                trouves += opq
                titres.setdefault(titre, []).append(finale)
                pages.append(finale)
                constats += [(finale, *c) for c in trouves]
            except Error as e:
                erreurs.append((url, str(e).splitlines()[0]))
            finally:
                page.close()
        if pages:
            constats += tests_opquast_site(contexte, depart, hote, en_tetes_depart, robots_ok, bool(urls_sitemap))
        navigateur.close()
    for titre, urls in titres.items():
        if titre and len(urls) > 1:
            constats.append((urls[0], "opq-titres-identiques", "minor",
                             f"Même titre sur {len(urls)} pages : « {titre} »", "", "98", "\n".join(urls[:5])))
    constats.sort(key=lambda c: (ORDRE.get(c[2], 9), c[1], c[0]))
    return pages, constats, erreurs


def sur(v):
    """Empêche un contenu du site audité d'être interprété comme une formule Excel."""
    v = re.sub(r"[\x00-\x08\x0b\x0c\x0e-\x1f]", "", str(v))
    return "'" + v if v.startswith(("=", "+", "-", "@")) else v


def feuille(wb, titre, entetes, lignes, largeurs):
    ws = wb.create_sheet(titre)
    ws.append(entetes)
    for ligne in lignes:
        ws.append([sur(x) for x in ligne])
    for c in ws[1]:
        c.font = Font(name="Arial", bold=True, color="FFFFFF")
        c.fill = PatternFill("solid", fgColor="1F3A5F")
    for row in ws.iter_rows(min_row=2):
        for c in row:
            c.font = Font(name="Arial")
            c.alignment = Alignment(vertical="top", wrap_text=True)
    for i, l in enumerate(largeurs):
        ws.column_dimensions[chr(65 + i)].width = l
    ws.freeze_panes = "A2"
    ws.auto_filter.ref = ws.dimensions


def rapport_excel(chemin, pages, constats, erreurs):
    wb = Workbook()
    wb.remove(wb.active)
    feuille(wb, "Constats", ["Gravité", "RGAA (indicatif)", "Opquast (indicatif)", "Règle", "Problème", "Page", "Élément"],
            [(GRAVITE[g], rg, opq, regle, msg, url, ext) for url, regle, g, msg, rg, opq, ext in constats],
            [12, 14, 14, 22, 50, 45, 70])
    feuille(wb, "RGAA à vérifier", ["RGAA", "Question", "Résultat (C / NC / NA)", "Commentaire"],
            [(n, q, "", "") for n, q in MANUEL], [8, 80, 24, 50])
    feuille(wb, "Opquast à vérifier", ["Opquast", "Règle", "Résultat (C / NC / NA)", "Commentaire"],
            [(n, q, "", "") for n, q in OPQUAST_MANUEL]
            + [("", "Règles Opquast Qualité Web v4 © Opquast, licence CC BY-SA 4.0, www.opquast.com", "", "")],
            [10, 80, 24, 50])
    feuille(wb, "Pages", ["Page", "État"],
            [(u, "Auditée") for u in pages] + [(u, m) for u, m in erreurs], [70, 60])
    wb.save(chemin)


def rapport_html(chemin, pages, constats, erreurs):
    e = lambda x: html.escape(str(x))
    compte = {g: sum(c[2] == g for c in constats) for g in ORDRE}
    out = [f"""<!doctype html><html lang="fr"><meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1"><title>Audit d’accessibilité et de qualité web</title>
<style>body{{font:16px/1.5 system-ui,sans-serif;max-width:60rem;margin:auto;padding:1rem;background:#fff;color:#1a1a1a}}
pre{{white-space:pre-wrap;overflow-wrap:anywhere;background:#f2f2f2;padding:.5rem}}a{{overflow-wrap:anywhere}}</style>
<main><h1>Pré-diagnostic d’accessibilité et de qualité web</h1>
<p>{date.today():%d/%m/%Y} : {len(pages)} page(s) auditée(s). Ce rapport ne vaut pas déclaration de conformité.
Les gravités des contrôles Opquast sont une estimation de l’outil.</p><ul>"""]
    out += [f"<li>{GRAVITE[g]} : {n}</li>" for g, n in compte.items()]
    out.append("</ul>")
    for g in ORDRE:
        groupe = [c for c in constats if c[2] == g]
        if not groupe:
            continue
        out.append(f"<h2>{GRAVITE[g]}</h2>")
        for url, regle, _, msg, rg, opq, ext in groupe:
            refs = " · ".join(x for x in (f"RGAA {rg}" if rg else "", f"Opquast {opq}" if opq else "") if x)
            out.append(f"<details><summary>{e(msg)} {'(' + e(refs) + ')' if refs else ''}</summary>"
                       f'<p><a href="{e(url)}">{e(url)}</a> — {e(regle)}</p><pre>{e(ext)}</pre></details>')
    out.append("<h2>À vérifier à la main (RGAA)</h2><ul>")
    out += [f"<li>RGAA {n} : {e(q)}</li>" for n, q in MANUEL]
    out.append("</ul><h2>À vérifier à la main (Opquast)</h2><ul>")
    out += [f"<li>Opquast {n} : {e(q)}</li>" for n, q in OPQUAST_MANUEL]
    out.append('</ul><p>Règles Opquast Qualité Web v4 © <a href="https://www.opquast.com">Opquast</a>, licence CC BY-SA 4.0.</p>')
    if erreurs:
        out.append("<h2>Pages en erreur</h2><ul>" + "".join(f"<li>{e(u)} : {e(m)}</li>" for u, m in erreurs) + "</ul>")
    out.append("</main></html>")
    with open(chemin, "w", encoding="utf-8") as f:
        f.write("\n".join(out))


def main():
    a = argparse.ArgumentParser(description="Pré-diagnostic d'accessibilité et de qualité web d'un site")
    a.add_argument("url")
    a.add_argument("--max-pages", type=int, default=20)
    a.add_argument("--sortie", default="rapport")
    a.add_argument("--ignorer-robots", action="store_true", help="seulement pour votre propre site")
    args = a.parse_args()
    pages, constats, erreurs = explorer(args.url, args.max_pages, not args.ignorer_robots)
    rapport_excel(args.sortie + ".xlsx", pages, constats, erreurs)
    rapport_html(args.sortie + ".html", pages, constats, erreurs)
    print(f"{len(pages)} page(s), {len(constats)} constat(s), {len(erreurs)} erreur(s)")
    if not pages:
        sys.exit("Aucune page auditée : voir l'onglet « Pages ».")


if __name__ == "__main__":
    main()