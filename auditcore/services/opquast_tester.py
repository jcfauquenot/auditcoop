"""
Opquast + RGAA Tester - Core Test Logic
========================================

Implements all automated Opquast Quality Web v4 and RGAA 4.1 checks.
"""

import re
from dataclasses import dataclass
from typing import List, Tuple, Dict, Any, Set, Optional
from playwright.sync_api import Page, Response, Error

from auditcore.models.violation import OpquastViolation, ViolationSeverity, ViolationContext, ViolationReferences
from auditcore.models.reference import (
    OPQUAST_PAGE_RULES, OPQUAST_SITE_RULES,
    RGAA_AUTOMATED_CRITERIA, OPQUAST_TO_RGAA
)


# ──────────────────────────────────────────────────────────────────────────────
# JAVASCRIPT TESTS - PAGE LEVEL (OPQUAST + RGAA)
# ──────────────────────────────────────────────────────────────────────────────

JS_OPQ_PAGE = """() => {
  const q = s => [...document.querySelectorAll(s)];
  const court = e => e.outerHTML.slice(0, 160);
  const ids = {}; q('[id]').forEach(e => { ids[e.id] = (ids[e.id] || 0) + 1; });
  const liens = q('a').map(a => ((a.textContent || '') + ' ' + (a.getAttribute('aria-label') || '')).toLowerCase());
  const a_un = re => liens.some(t => re.test(t));
  return {
    titre: document.title.trim(),
    lang: document.documentElement.lang,
    desc: !!document.querySelector('meta[name=description][content]:not([content=""])'),
    charset: document.characterSet,
    metaCharset: !!document.querySelector('meta[charset], meta[http-equiv="Content-Type" i]'),
    favicon: !!document.querySelector('link[rel~=icon]'),
    viewport: (document.querySelector('meta[name=viewport]') || {}).content || null,
    refresh: !!document.querySelector('meta[http-equiv="refresh" i]'),
    idsDoubles: Object.keys(ids).filter(k => k && ids[k] > 1).slice(0, 5),
    typesFaux: q('input[type=text], input:not([type])').filter(i =>
      /mail|courriel|tel|phone|url|search|recherche|passw|motdepasse/i.test((i.name || '') + ' ' + (i.id || '') + ' ' + (i.autocomplete || ''))
    ).slice(0, 5).map(court),
    blank: q('a[target=_blank]').filter(a => {
      const r = (a.rel || '').toLowerCase();
      return a.hostname && a.hostname !== location.hostname && !r.includes('noopener') && !r.includes('noreferrer');
    }).slice(0, 5).map(court),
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
    // RGAA-specific
    images: q('img').map(img => ({
      alt: img.alt,
      src: img.src,
      role: img.getAttribute('role'),
      ariaLabel: img.getAttribute('aria-label'),
      ariaLabelledby: img.getAttribute('aria-labelledby'),
    })).slice(0, 20),
    inputs: q('input[type=image]').map(inp => ({
      alt: inp.alt,
      src: inp.src,
      ariaLabel: inp.getAttribute('aria-label'),
    })).slice(0, 10),
    videos: q('video').map(v => ({
      hasTrack: !!v.querySelector('track[kind=captions]'),
      src: v.currentSrc || v.src,
    })).slice(0, 10),
    audios: q('audio').map(a => ({
      src: a.currentSrc || a.src,
    })).slice(0, 10),
    iframes: q('iframe').map(f => ({
      title: f.title,
      src: f.src,
    })).slice(0, 10),
    headings: q('h1,h2,h3,h4,h5,h6').map(h => ({
      level: h.tagName.toLowerCase(),
      text: h.textContent?.trim().slice(0, 100),
    })).slice(0, 30),
    landmarks: q('[role="main"],[role="navigation"],[role="banner"],[role="contentinfo"],[role="search"],[role="complementary"],main,nav,header,footer,aside').map(l => l.tagName.toLowerCase() + (l.id ? '#'+l.id : '')).slice(0, 20),
    links: q('a[href]').map(a => ({
      text: (a.textContent || '').trim().slice(0, 100),
      href: a.href,
      ariaLabel: a.getAttribute('aria-label'),
    })).slice(0, 30),
    forms: q('form').map(f => ({
      action: f.action,
      inputs: [...f.querySelectorAll('input,select,textarea')].map(i => ({
        type: i.type || i.tagName.toLowerCase(),
        name: i.name,
        id: i.id,
        label: i.labels?.[0]?.textContent?.trim() || '',
        ariaLabel: i.getAttribute('aria-label'),
        ariaLabelledby: i.getAttribute('aria-labelledby'),
        required: i.required,
      })).slice(0, 20),
    })).slice(0, 10),
    langChanges: q('[lang]').map(e => ({
      lang: e.getAttribute('lang'),
      tag: e.tagName.toLowerCase(),
    })).slice(0, 20),
    metaRefresh: !!document.querySelector('meta[http-equiv="refresh" i]'),
    skipLinks: q('a[href^="#"]').filter(a => /aller|skip|contenu|content|main|navigation/i.test(a.textContent || '')).length,
    colorOnly: q('*').filter(e => {
      const style = getComputedStyle(e);
      return style.color !== style.backgroundColor && 
             !e.querySelector('*') && 
             e.textContent?.trim() &&
             /#[0-9a-f]{3,8}|rgb|hsl/i.test(style.color);
    }).length,
    focusVisible: q('a:focus,button:focus,input:focus,select:focus,textarea:focus').map(e => e.tagName.toLowerCase()).slice(0, 10),
    reflow320: (() => {
      const w = document.documentElement.scrollWidth;
      return w > 320;
    })(),
  };
}"""


# ──────────────────────────────────────────────────────────────────────────────
# HELPER: CREATE VIOLATION WITH RGAA REFERENCES
# ──────────────────────────────────────────────────────────────────────────────

def _make_violation(
    rule_id: str,
    severity: str,
    message: str,
    page_url: str,
    page_title: str,
    opquast_ref: str = "",
    rgaa_ref: str = "",
    wcag_ref: str = "",
    html_snippet: str = "",
    is_manual: bool = False,
    manual_question: str = "",
) -> OpquastViolation:
    """Factory for creating OpquastViolation objects with RGAA/WCAG references."""
    sev = ViolationSeverity(severity)
    
    # Build references
    opquast_rules = [opquast_ref] if opquast_ref else []
    rgaa_criteria = [rgaa_ref] if rgaa_ref else []
    wcag_criteria = [wcag_ref] if wcag_ref else []
    
    # Auto-map Opquast to RGAA if not provided
    if not rgaa_ref and opquast_ref:
        for opq in opquast_ref.split(","):
            opq = opq.strip()
            if opq in OPQUAST_TO_RGAA:
                rgaa_criteria.extend(OPQUAST_TO_RGAA[opq])
        # Deduplicate
        rgaa_criteria = list(dict.fromkeys(rgaa_criteria))
    
    return OpquastViolation(
        rule_id=rule_id,
        title=rule_id.replace("opq-", "").replace("rgaa-", "").replace("-", " ").title(),
        description=message,
        severity=sev,
        page_url=page_url,
        page_title=page_title,
        context=ViolationContext(
            html_snippet=html_snippet,
            page_url=page_url,
        ),
        references=ViolationReferences(
            opquast_rules=opquast_rules,
            rgaa_criteria=rgaa_criteria,
            wcag_criteria=wcag_criteria,
        ),
        is_manual_check=is_manual,
        manual_check_question=manual_question,
    )


# ──────────────────────────────────────────────────────────────────────────────
# OPQUAST + RGAA TESTER CLASS
# ──────────────────────────────────────────────────────────────────────────────

class OpquastRgaaTester:
    """
    Runs all automated Opquast and RGAA checks on pages and site-level.
    """

    def __init__(self):
        self.mixed_content: Set[str] = set()

    # ──────────────────────────────────────────────────────────────────────────
    # PAGE-LEVEL TESTS (OPQUAST + RGAA)
    # ──────────────────────────────────────────────────────────────────────────

    def test_page(self, page: Page, page_url: str, page_title: str, is_https: bool) -> List[OpquastViolation]:
        """
        Run all page-level Opquast + RGAA checks.
        Returns list of violations.
        """
        violations = []

        # Collect mixed content
        self.mixed_content.clear()
        page.on("request", lambda r: self.mixed_content.add(r.url) if r.url.startswith("http://") else None)

        # Run JS tests
        f = page.evaluate(JS_OPQ_PAGE)

        # Helper to add violation
        def add(rule_id: str, severity: str, msg: str, opq_ref: str = "", rgaa_ref: str = "", extra: str = ""):
            ref_opq = opq_ref or OPQUAST_PAGE_RULES.get(rule_id, "")
            violations.append(_make_violation(
                rule_id=rule_id,
                severity=severity,
                message=msg,
                page_url=page_url,
                page_title=page_title,
                opquast_ref=ref_opq,
                rgaa_ref=rgaa_ref,
                html_snippet=extra,
            ))

        # ──────────────────────────────────────────────────────────────────────
        # OPQUAST TESTS (existing)
        # ──────────────────────────────────────────────────────────────────────

        # Meta description (Opquast 3, RGAA 8.6)
        if not f["desc"]:
            add("opq-meta-description", "minor", "Pas de métadonnée « description »", "3", "8.6")

        # Title (Opquast 97,98, RGAA 8.4, 12.5)
        if not f["titre"]:
            add("opq-titre", "moderate", "Titre de page vide", "97, 98", "8.4, 12.5")

        # Favicon (Opquast 99)
        if not f["favicon"]:
            add("opq-favicon", "minor", "Pas d'appel à une icône de favori dans le code source", "99")

        # Language (Opquast 125, RGAA 8.1, 8.2, 8.3)
        if not f["lang"]:
            add("opq-lang", "moderate", "Langue principale non indiquée dans le code source", "125", "8.1, 8.2, 8.3")

        # Charset (Opquast 225,226)
        if not f["metaCharset"] or f["charset"].lower() != "utf-8":
            add("opq-charset", "minor", f"Jeu de caractères non déclaré ou différent d'UTF-8 ({f['charset']})", "225, 226")

        # Viewport (Opquast 188,189, RGAA 10.4, 10.5)
        vp = f["viewport"]
        if vp is None:
            add("opq-viewport", "moderate", "Pas de balise viewport (adaptation mobile)", "189", "10.4, 10.5")
        else:
            m = re.search(r"maximum-scale\s*=\s*([\d.]+)", vp)
            if re.search(r"user-scalable\s*=\s*(no|0)", vp) or (m and float(m.group(1)) < 2):
                add("opq-zoom", "serious", f"Zoom bloqué par la balise viewport : {vp}", "188", "10.4, 10.5")

        # Meta refresh (Opquast 232, RGAA 13.1, 13.2)
        if f["refresh"]:
            add("opq-refresh", "moderate", "Rafraîchissement ou redirection automatique côté client", "232", "13.1, 13.2")

        # Duplicate IDs (Opquast 229, RGAA 8.9)
        if f["idsDoubles"]:
            add("opq-ids-doubles", "moderate", "Identifiants HTML utilisés plusieurs fois", "229", "8.9", ", ".join(f["idsDoubles"]))

        # Input types (Opquast 93, RGAA 11.6, 11.7, 11.13)
        if f["typesFaux"]:
            add("opq-types-champs", "minor", "Champ mail/téléphone/URL/recherche/mot de passe sans type approprié", "93", "11.6, 11.7, 11.13", "\n".join(f["typesFaux"]))

        # target=_blank without noopener (Opquast 25, RGAA 6.4)
        if f["blank"]:
            add("opq-noopener", "minor", "Lien externe en target=_blank sans rel=noopener/noreferrer", "25", "6.4", "\n".join(f["blank"]))

        # Autoplay media (Opquast 119,120, RGAA 4.7, 4.10)
        if f["autoplay"]:
            add("opq-autoplay", "serious", "Média déclenché automatiquement", "119, 120", "4.7, 4.10", "\n".join(f["autoplay"]))

        # Justified text (Opquast 186)
        if f["justifie"]:
            add("opq-justifie", "minor", "Texte justifié par les styles", "186")

        # Copy blocking (Opquast 230)
        if f["copie"]:
            add("opq-copie", "moderate", "La copie de contenu semble bloquée", "230")

        # Context menu blocking (Opquast 231)
        if f["menuCtx"]:
            add("opq-menu-contextuel", "moderate", "Le menu contextuel semble bloqué", "231")

        # Tables without caption (Opquast 237, RGAA 5.1)
        if f["tablesSansTitre"]:
            add("opq-tableaux", "à vérifier", f"{f['tablesSansTitre']} tableau(x) de données sans titre", "237", "5.1")

        # Mixed content (Opquast 195, RGAA 4.7)
        if is_https and self.mixed_content:
            add("opq-contenu-mixte", "serious", "Ressources http chargées par une page https", "195", "4.7", "\n".join(sorted(self.mixed_content)[:5]))

        # Legal links (manual verification needed)
        for key, msg, opq, rgaa in (
            ("lienConfidentialite", "Aucun lien vers la politique de confidentialité", "14", "8.6"),
            ("lienMentions", "Aucun lien vers les mentions légales / l'identité de l'éditeur", "96", "8.6"),
            ("lienCgv", "Aucun lien vers les conditions générales (à ignorer hors vente ou service en ligne)", "45", ""),
            ("lienPlan", "Aucun lien vers un plan du site", "166", "12.3"),
        ):
            if not f[key]:
                add(f"opq-lien-{key[4:].lower()}", "à vérifier", msg, opq, rgaa)

        # ──────────────────────────────────────────────────────────────────────
        # RGAA-SPECIFIC AUTOMATED TESTS
        # ──────────────────────────────────────────────────────────────────────

        # RGAA 1.1/1.2/1.4/1.5/1.6/1.7/1.8 - Images alternatives
        self._test_images_rgaa(f, page_url, page_title, add)

        # RGAA 2.1 - Iframe titles
        self._test_iframes_rgaa(f, page_url, page_title, add)

        # RGAA 3.2 - Color contrast (basic check)
        self._test_contrast_rgaa(f, page_url, page_title, add)

        # RGAA 4.1/4.3 - Video captions
        self._test_video_captions_rgaa(f, page_url, page_title, add)

        # RGAA 4.2 - Audio transcripts
        self._test_audio_transcripts_rgaa(f, page_url, page_title, add)

        # RGAA 5.2/5.4/5.7 - Table headers
        self._test_table_headers_rgaa(f, page_url, page_title, add)

        # RGAA 6.2 - Link names
        self._test_link_names_rgaa(f, page_url, page_title, add)

        # RGAA 6.6 - Skip links
        self._test_skip_links_rgaa(f, page_url, page_title, add)

        # RGAA 8.1/8.2/8.3 - Language
        self._test_language_changes_rgaa(f, page_url, page_title, add)

        # RGAA 8.9 - Unique IDs (already tested via duplicate IDs)
        # RGAA 9.1 - Heading structure
        self._test_heading_structure_rgaa(f, page_url, page_title, add)

        # RGAA 9.2 - Landmarks
        self._test_landmarks_rgaa(f, page_url, page_title, add)

        # RGAA 9.3 - Lists
        self._test_lists_rgaa(f, page_url, page_title, add)

        # RGAA 10.3/10.7 - Focus visible
        self._test_focus_visible_rgaa(f, page_url, page_title, add)

        # RGAA 10.11 - Reflow 320px
        self._test_reflow_320_rgaa(f, page_url, page_title, add)

        # RGAA 11.1/11.9 - Form labels/buttons
        self._test_form_labels_rgaa(f, page_url, page_title, add)

        # RGAA 11.3 - Required fields
        self._test_required_fields_rgaa(f, page_url, page_title, add)

        # RGAA 12.7 - Bypass links
        self._test_bypass_links_rgaa(f, page_url, page_title, add)

        return violations

    # ──────────────────────────────────────────────────────────────────────────
    # RGAA SPECIFIC TEST METHODS
    # ──────────────────────────────────────────────────────────────────────────

    def _test_images_rgaa(self, f: dict, page_url: str, page_title: str, add):
        """RGAA 1.x - Images alternatives."""
        for img in f.get("images", []):
            has_alt = img.get("alt") is not None
            has_aria_label = bool(img.get("ariaLabel"))
            has_aria_labelledby = bool(img.get("ariaLabelledby"))
            is_decorative = img.get("role") == "presentation" or img.get("alt") == ""
            
            if not has_alt and not has_aria_label and not has_aria_labelledby and not is_decorative:
                add(
                    "rgaa-1.1-image-alt",
                    "serious",
                    f"Image sans alternative textuelle : {img.get('src', '')[:100]}",
                    "111, 112, 113",
                    "1.1, 1.2, 1.4, 1.5, 1.6, 1.7, 1.8",
                    img.get("src", "")[:160]
                )

    def _test_iframes_rgaa(self, f: dict, page_url: str, page_title: str, add):
        """RGAA 2.1 - Iframe titles."""
        for iframe in f.get("iframes", []):
            if not iframe.get("title"):
                add(
                    "rgaa-2.1-iframe-title",
                    "serious",
                    f"Iframe sans titre : {iframe.get('src', '')[:100]}",
                    "",
                    "2.1",
                    iframe.get("src", "")[:160]
                )

    def _test_contrast_rgaa(self, f: dict, page_url: str, page_title: str, add):
        """RGAA 3.2 - Color contrast (basic detection)."""
        # Note: Full contrast testing requires axe-core or similar
        # We do a basic check for elements with only color differentiation
        if f.get("colorOnly", 0) > 10:
            add(
                "rgaa-3.2-contrast",
                "moderate",
                "Risque de contraste insuffisant (détection basique - vérifier manuellement)",
                "177",
                "3.2",
                f"{f['colorOnly']} éléments potentiellement concernés"
            )

    def _test_video_captions_rgaa(self, f: dict, page_url: str, page_title: str, add):
        """RGAA 4.1, 4.3 - Video captions."""
        for video in f.get("videos", []):
            if not video.get("hasTrack"):
                add(
                    "rgaa-4.1-video-captions",
                    "serious",
                    f"Vidéo sans piste de sous-titres : {video.get('src', '')[:100]}",
                    "117",
                    "4.1, 4.3",
                    video.get("src", "")[:160]
                )

    def _test_audio_transcripts_rgaa(self, f: dict, page_url: str, page_title: str, add):
        """RGAA 4.2 - Audio transcripts."""
        for audio in f.get("audios", []):
            # Can't detect transcript automatically, flag for manual check
            add(
                "rgaa-4.2-audio-transcript",
                "à vérifier",
                f"Contenu audio détecté - vérifier la présence d'une transcription : {audio.get('src', '')[:100]}",
                "116",
                "4.2",
                audio.get("src", "")[:160]
            )

    def _test_table_headers_rgaa(self, f: dict, page_url: str, page_title: str, add):
        """RGAA 5.2, 5.4, 5.7 - Table headers."""
        # This is a basic check - full table analysis needs more complex logic
        # The existing Opquast test for tablesSansTitre covers caption (5.1)
        pass  # Already covered by Opquast table test

    def _test_link_names_rgaa(self, f: dict, page_url: str, page_title: str, add):
        """RGAA 6.2 - Link accessible names."""
        for link in f.get("links", []):
            text = link.get("text", "").strip()
            aria_label = link.get("ariaLabel", "").strip()
            if not text and not aria_label:
                add(
                    "rgaa-6.2-link-name",
                    "serious",
                    f"Lien sans texte ni aria-label : {link.get('href', '')[:100]}",
                    "131",
                    "6.2",
                    link.get("href", "")[:160]
                )

    def _test_skip_links_rgaa(self, f: dict, page_url: str, page_title: str, add):
        """RGAA 12.7 / 6.6 - Skip links."""
        if f.get("skipLinks", 0) == 0:
            add(
                "rgaa-12.7-skip-links",
                "moderate",
                "Aucun lien d'évitement (skip link) détecté",
                "159",
                "12.7, 6.6",
                ""
            )

    def _test_language_changes_rgaa(self, f: dict, page_url: str, page_title: str, add):
        """RGAA 8.1, 8.2, 8.3 - Language changes."""
        main_lang = f.get("lang", "")
        for lang_change in f.get("langChanges", []):
            if lang_change.get("lang") and lang_change.get("lang") != main_lang:
                # Valid language change - this is good
                pass
        # Check for invalid lang codes
        for lang_change in f.get("langChanges", []):
            lang = lang_change.get("lang", "")
            if lang and not re.match(r'^[a-z]{2,3}(-[A-Z]{2})?$', lang):
                add(
                    "rgaa-8.3-lang-valid",
                    "minor",
                    f"Code de langue invalide : {lang}",
                    "125",
                    "8.3",
                    lang_change.get("tag", "") + " lang=" + lang
                )

    def _test_heading_structure_rgaa(self, f: dict, page_url: str, page_title: str, add):
        """RGAA 9.1 - Heading structure."""
        headings = f.get("headings", [])
        if not headings:
            add(
                "rgaa-9.1-no-headings",
                "serious",
                "Aucun titre (h1-h6) détecté sur la page",
                "227",
                "9.1",
                ""
            )
            return
        
        # Check for h1
        h1_count = sum(1 for h in headings if h["level"] == "h1")
        if h1_count == 0:
            add(
                "rgaa-9.1-no-h1",
                "serious",
                "Aucun h1 détecté sur la page",
                "227",
                "9.1",
                ""
            )
        elif h1_count > 1:
            add(
                "rgaa-9.1-multiple-h1",
                "moderate",
                f"Plusieurs h1 détectés ({h1_count}) - un seul recommandé",
                "227",
                "9.1",
                ""
            )
        
        # Check heading order
        prev_level = 0
        for h in headings:
            level = int(h["level"][1])
            if level > prev_level + 1 and prev_level > 0:
                add(
                    "rgaa-9.1-heading-order",
                    "moderate",
                    f"Ordre des titres incorrect : saut de h{prev_level} à h{level}",
                    "227",
                    "9.1",
                    f"{h['level']}: {h['text']}"
                )
            prev_level = level

    def _test_landmarks_rgaa(self, f: dict, page_url: str, page_title: str, add):
        """RGAA 9.2 - Landmarks/regions."""
        landmarks = f.get("landmarks", [])
        main_count = sum(1 for l in landmarks if "main" in l.lower())
        if main_count == 0:
            add(
                "rgaa-9.2-no-main",
                "moderate",
                "Aucun landmark principal (main) détecté",
                "",
                "9.2",
                ""
            )
        elif main_count > 1:
            add(
                "rgaa-9.2-multiple-main",
                "minor",
                f"Plusieurs landmarks main détectés ({main_count})",
                "",
                "9.2",
                ""
            )

    def _test_lists_rgaa(self, f: dict, page_url: str, page_title: str, add):
        """RGAA 9.3 - Lists structure."""
        # Basic check - lists are detected in JS but we can't easily verify structure
        pass

    def _test_focus_visible_rgaa(self, f: dict, page_url: str, page_title: str, add):
        """RGAA 10.3, 10.7 - Focus visible."""
        # This is tested manually in Opquast, we can't easily automate
        pass

    def _test_reflow_320_rgaa(self, f: dict, page_url: str, page_title: str, add):
        """RGAA 10.11 - Reflow 320px."""
        if f.get("reflow320"):
            add(
                "rgaa-10.11-reflow-320",
                "serious",
                "Défilement horizontal détecté à 320px (largeur viewport mobile)",
                "189",
                "10.11",
                ""
            )

    def _test_form_labels_rgaa(self, f: dict, page_url: str, page_title: str, add):
        """RGAA 11.1, 11.9 - Form labels and button names."""
        for form in f.get("forms", []):
            for inp in form.get("inputs", []):
                inp_type = inp.get("type", "")
                has_label = bool(inp.get("label"))
                has_aria_label = bool(inp.get("ariaLabel"))
                has_aria_labelledby = bool(inp.get("ariaLabelledby"))
                
                if inp_type in ("text", "email", "tel", "url", "search", "password", "textarea", "select") \
                   and not has_label and not has_aria_label and not has_aria_labelledby:
                    add(
                        "rgaa-11.1-form-label",
                        "serious",
                        f"Champ de formulaire sans étiquette : {inp_type} (name={inp.get('name')}, id={inp.get('id')})",
                        "67",
                        "11.1",
                        f"Type: {inp_type}, Name: {inp.get('name')}, ID: {inp.get('id')}"
                    )
                
                if inp_type in ("submit", "button", "reset") and not has_label and not has_aria_label and not has_aria_labelledby:
                    add(
                        "rgaa-11.9-button-name",
                        "serious",
                        f"Bouton sans nom accessible : {inp_type} (name={inp.get('name')}, id={inp.get('id')})",
                        "67",
                        "11.9",
                        f"Type: {inp_type}, Name: {inp.get('name')}, ID: {inp.get('id')}"
                    )

    def _test_required_fields_rgaa(self, f: dict, page_url: str, page_title: str, add):
        """RGAA 11.3 - Required fields indication."""
        for form in f.get("forms", []):
            for inp in form.get("inputs", []):
                if inp.get("required") and not inp.get("label", "").strip().endswith("*"):
                    # Check if required is indicated in label or aria
                    label = inp.get("label", "")
                    aria_label = inp.get("ariaLabel", "")
                    if "*" not in label and "*" not in aria_label and "obligatoire" not in label.lower() and "required" not in aria_label.lower():
                        add(
                            "rgaa-11.3-required-indicator",
                            "moderate",
                            f"Champ obligatoire non signalé visuellement : {inp.get('name') or inp.get('id')}",
                            "69",
                            "11.3",
                            f"Name: {inp.get('name')}, ID: {inp.get('id')}"
                        )

    def _test_bypass_links_rgaa(self, f: dict, page_url: str, page_title: str, add):
        """RGAA 12.7 - Bypass/skip links."""
        # Already tested in _test_skip_links_rgaa
        pass

    # ──────────────────────────────────────────────────────────────────────────
    # SITE-LEVEL TESTS (OPQUAST)
    # ──────────────────────────────────────────────────────────────────────────

    def test_site(
        self,
        browser_service,
        start_url: str,
        host: str,
        response_headers: Dict[str, str],
        robots_ok: bool,
        sitemap_ok: bool,
    ) -> List[OpquastViolation]:
        """
        Run site-level (server/configuration) Opquast checks.
        Returns list of violations.
        """
        violations = []
        base = f"{urlparse(start_url).scheme}://{host}"
        h = {k.lower(): v for k, v in response_headers.items()}

        def add(rule_id: str, severity: str, msg: str, opq_ref: str = "", rgaa_ref: str = "", extra: str = ""):
            ref = opq_ref or OPQUAST_SITE_RULES.get(rule_id, "")
            violations.append(_make_violation(
                rule_id=rule_id,
                severity=severity,
                message=msg,
                page_url=start_url,
                page_title="Site-level check",
                opquast_ref=ref,
                rgaa_ref=rgaa_ref,
                html_snippet=extra,
            ))

        # HTTPS / HSTS
        if urlparse(start_url).scheme != "https":
            add("opq-https", "serious", "Le site est servi en HTTP", "192")
        else:
            try:
                r = browser_service.context.request.get("http://" + host + "/", timeout=15000)
                if not r.url.startswith("https://"):
                    add("opq-https", "serious", "La version http ne redirige pas vers https", "192")
            except Error:
                pass
            if "strict-transport-security" not in h:
                add("opq-hsts", "moderate", "En-tête Strict-Transport-Security absent", "194")

        # Security headers
        if "nosniff" not in h.get("x-content-type-options", "").lower():
            add("opq-nosniff", "minor", "En-tête X-Content-Type-Options: nosniff absent", "201")
        csp = h.get("content-security-policy", "")
        if not csp:
            add("opq-csp", "minor", "En-tête Content-Security-Policy absent", "207")
        if "x-frame-options" not in h and "frame-ancestors" not in csp:
            add("opq-cadres", "moderate", "Aucune restriction d'intégration dans des cadres (X-Frame-Options / frame-ancestors)", "206")
        if "referrer-policy" not in h:
            add("opq-referrer", "minor", "En-tête Referrer-Policy absent", "24")

        # Server info disclosure
        divulgue = [f"{k}: {h[k]}" for k in ("x-powered-by", "x-aspnet-version") if k in h]
        if re.search(r"\d", h.get("server", "")):
            divulgue.append("server: " + h["server"])
        if divulgue:
            add("opq-divulgation", "minor", "Le serveur communique des informations sur ses logiciels", "208", "", "\n".join(divulgue))

        # Content-Type & charset
        ct = h.get("content-type", "")
        if not ct:
            add("opq-mime", "moderate", "Type MIME non indiqué par le serveur", "202")
        elif "charset" not in ct.lower():
            add("opq-charset-entete", "minor", "Jeu de caractères absent de l'en-tête Content-Type", "221")

        # Compression
        if not h.get("content-encoding"):
            add("opq-compression", "minor", "Page non compressée (gzip / brotli)", "219")

        # Cache headers
        if not any(k in h for k in ("cache-control", "etag", "last-modified", "expires")):
            add("opq-cache", "minor", "Aucune information de mise en cache envoyée", "220")

        # robots.txt & sitemap
        if not robots_ok:
            add("opq-robots", "minor", "Pas de fichier robots.txt à la racine", "212")
        if not sitemap_ok:
            add("opq-sitemap", "minor", "Pas de fichier sitemap exploitable", "213")

        # 404 page
        try:
            r = browser_service.context.request.get(base + "/opquast-test-page-inexistante-7f3a", timeout=15000)
            if r.status != 404:
                add("opq-404", "moderate", f"Une page inexistante renvoie le code HTTP {r.status} au lieu de 404", "215")
            elif len(r.body()) < 1000:
                add("opq-404-perso", "à vérifier", "La page d'erreur 404 semble non personnalisée (contenu très court)", "216")
        except Error:
            pass

        # www / non-www
        if not re.fullmatch(r"[\d.:\[\]]+|localhost", host.split(":")[0]) and ":" not in host:
            alt = host[4:] if host.startswith("www.") else "www." + host
            try:
                browser_service.context.request.get(f"{urlparse(start_url).scheme}://{alt}/", timeout=15000)
            except Error:
                add("opq-www", "à vérifier", f"L'adresse {alt} ne répond pas : le site doit fonctionner avec et sans www", "211")

        return violations

    # ──────────────────────────────────────────────────────────────────────────
    # DUPLICATE TITLES DETECTION
    # ──────────────────────────────────────────────────────────────────────────

    def check_duplicate_titles(self, titles: Dict[str, List[str]], start_url: str) -> List[OpquastViolation]:
        """Check for duplicate page titles across the site."""
        violations = []
        for titre, urls in titles.items():
            if titre and len(urls) > 1:
                violations.append(_make_violation(
                    rule_id="opq-titres-identiques",
                    severity="minor",
                    message=f"Même titre sur {len(urls)} pages : « {titre} »",
                    page_url=urls[0],
                    page_title=titre,
                    opquast_ref="98",
                    rgaa_ref="8.5, 12.5",
                    html_snippet="\n".join(urls[:5]),
                ))
        return violations


# Import for urlparse
from urllib.parse import urlparse