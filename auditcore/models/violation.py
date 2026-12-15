"""
Violation Models - Opquast
==========================

Core data structures for representing Opquast audit findings.
"""

from dataclasses import dataclass, field
from datetime import datetime
from enum import Enum
from typing import Optional, List, Dict, Any
import json


class ViolationSeverity(Enum):
    """Severity levels for Opquast violations, ordered by priority."""
    CRITICAL = "critical"
    SERIOUS = "serious"
    MODERATE = "moderate"
    MINOR = "minor"
    TO_VERIFY = "à vérifier"

    @property
    def order(self) -> int:
        return {
            ViolationSeverity.CRITICAL: 0,
            ViolationSeverity.SERIOUS: 1,
            ViolationSeverity.MODERATE: 2,
            ViolationSeverity.MINOR: 3,
            ViolationSeverity.TO_VERIFY: 4,
        }[self]

    @property
    def label_fr(self) -> str:
        return {
            ViolationSeverity.CRITICAL: "Critique",
            ViolationSeverity.SERIOUS: "Grave",
            ViolationSeverity.MODERATE: "Modérée",
            ViolationSeverity.MINOR: "Mineure",
            ViolationSeverity.TO_VERIFY: "À vérifier",
        }[self]

    @property
    def color(self) -> str:
        return {
            ViolationSeverity.CRITICAL: "#DC2626",
            ViolationSeverity.SERIOUS: "#EA580C",
            ViolationSeverity.MODERATE: "#D97706",
            ViolationSeverity.MINOR: "#65A30D",
            ViolationSeverity.TO_VERIFY: "#0891B2",
        }[self]


@dataclass
class ViolationContext:
    """Additional context for a violation."""
    selector: str = ""
    xpath: str = ""
    html_snippet: str = ""
    screenshot_path: str = ""
    page_url: str = ""
    element_attributes: Dict[str, str] = field(default_factory=dict)
    related_elements: List[str] = field(default_factory=list)
    user_impact: str = ""
    how_to_fix: str = ""
    code_example: str = ""


@dataclass
class ViolationReferences:
    """References to Opquast rules, RGAA criteria, and other standards."""
    opquast_rules: List[str] = field(default_factory=list)
    rgaa_criteria: List[str] = field(default_factory=list)
    wcag_criteria: List[str] = field(default_factory=list)
    custom_references: List[str] = field(default_factory=list)

    def to_string(self, separator: str = " · ") -> str:
        parts = []
        if self.opquast_rules:
            parts.append(f"Opquast {', '.join(self.opquast_rules)}")
        if self.rgaa_criteria:
            parts.append(f"RGAA {', '.join(self.rgaa_criteria)}")
        if self.wcag_criteria:
            parts.append(f"WCAG {', '.join(self.wcag_criteria)}")
        if self.custom_references:
            parts.extend(self.custom_references)
        return separator.join(parts)


@dataclass
class OpquastViolation:
    """
    Represents a single Opquast audit violation/finding.

    This is the core model for all Opquast Quality Web v4 findings.
    """
    # Identification
    id: str = ""
    rule_id: str = ""
    title: str = ""
    description: str = ""

    # Classification
    severity: ViolationSeverity = ViolationSeverity.MODERATE
    source: str = "opquast"  # Always "opquast" for this module

    # Location
    page_url: str = ""
    page_title: str = ""

    # Context & Evidence
    context: ViolationContext = field(default_factory=ViolationContext)
    references: ViolationReferences = field(default_factory=ViolationReferences)

    # Metadata
    detected_at: datetime = field(default_factory=datetime.now)
    confidence: float = 1.0  # 0.0 to 1.0
    is_manual_check: bool = False
    manual_check_question: str = ""

    # Remediation
    remediation_priority: int = 0
    estimated_effort: str = ""  # "low", "medium", "high"
    remediation_guidance: str = ""

    # Statistics
    occurrence_count: int = 1
    affected_pages: List[str] = field(default_factory=list)

    def __post_init__(self):
        if not self.id:
            self.id = f"{self.rule_id}_{hash(self.page_url + self.context.selector) % 1000000}"
        self._calculate_priority()

    def _calculate_priority(self):
        """Calculate remediation priority based on severity and other factors."""
        severity_weights = {
            ViolationSeverity.CRITICAL: 1000,
            ViolationSeverity.SERIOUS: 100,
            ViolationSeverity.MODERATE: 10,
            ViolationSeverity.MINOR: 1,
            ViolationSeverity.TO_VERIFY: 5,
        }
        base = severity_weights.get(self.severity, 10)
        multiplier = len(self.affected_pages) if self.affected_pages else 1
        self.remediation_priority = int(base * multiplier * self.confidence)

    def to_dict(self) -> Dict[str, Any]:
        """Convert to dictionary for serialization."""
        return {
            "id": self.id,
            "rule_id": self.rule_id,
            "title": self.title,
            "description": self.description,
            "severity": self.severity.value,
            "severity_label": self.severity.label_fr,
            "source": self.source,
            "page_url": self.page_url,
            "page_title": self.page_title,
            "context": {
                "selector": self.context.selector,
                "xpath": self.context.xpath,
                "html_snippet": self.context.html_snippet,
                "screenshot_path": self.context.screenshot_path,
                "user_impact": self.context.user_impact,
                "how_to_fix": self.context.how_to_fix,
                "code_example": self.context.code_example,
            },
            "references": {
                "opquast": self.references.opquast_rules,
                "rgaa": self.references.rgaa_criteria,
                "wcag": self.references.wcag_criteria,
                "custom": self.references.custom_references,
            },
            "detected_at": self.detected_at.isoformat(),
            "confidence": self.confidence,
            "is_manual_check": self.is_manual_check,
            "manual_check_question": self.manual_check_question,
            "remediation_priority": self.remediation_priority,
            "estimated_effort": self.estimated_effort,
            "remediation_guidance": self.remediation_guidance,
            "occurrence_count": self.occurrence_count,
            "affected_pages": self.affected_pages,
        }

    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> "OpquastViolation":
        """Create OpquastViolation from dictionary."""
        violation = cls(
            id=data.get("id", ""),
            rule_id=data.get("rule_id", ""),
            title=data.get("title", ""),
            description=data.get("description", ""),
            severity=ViolationSeverity(data.get("severity", "moderate")),
            source=data.get("source", "opquast"),
            page_url=data.get("page_url", ""),
            page_title=data.get("page_title", ""),
            confidence=data.get("confidence", 1.0),
            is_manual_check=data.get("is_manual_check", False),
            manual_check_question=data.get("manual_check_question", ""),
            estimated_effort=data.get("estimated_effort", ""),
            remediation_guidance=data.get("remediation_guidance", ""),
            occurrence_count=data.get("occurrence_count", 1),
            affected_pages=data.get("affected_pages", []),
        )

        # Restore context
        ctx_data = data.get("context", {})
        violation.context = ViolationContext(
            selector=ctx_data.get("selector", ""),
            xpath=ctx_data.get("xpath", ""),
            html_snippet=ctx_data.get("html_snippet", ""),
            screenshot_path=ctx_data.get("screenshot_path", ""),
            user_impact=ctx_data.get("user_impact", ""),
            how_to_fix=ctx_data.get("how_to_fix", ""),
            code_example=ctx_data.get("code_example", ""),
        )

        # Restore references
        ref_data = data.get("references", {})
        violation.references = ViolationReferences(
            opquast_rules=ref_data.get("opquast", []),
            rgaa_criteria=ref_data.get("rgaa", []),
            wcag_criteria=ref_data.get("wcag", []),
            custom_references=ref_data.get("custom", []),
        )

        return violation

    def to_json(self) -> str:
        return json.dumps(self.to_dict(), ensure_ascii=False, indent=2)

    def __lt__(self, other: "OpquastViolation") -> bool:
        """Sort by severity order, then by priority."""
        if self.severity.order != other.severity.order:
            return self.severity.order < other.severity.order
        return self.remediation_priority > other.remediation_priority


# ──────────────────────────────────────────────────────────────────────────────
# OPQUAST MANUAL RULES (requièrent un jugement humain)
# CC BY-SA 4.0 Opquast - https://www.opquast.com
# ──────────────────────────────────────────────────────────────────────────────

OPQUAST_MANUAL_RULES: List[tuple[int, str]] = [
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

# ──────────────────────────────────────────────────────────────────────────────
# RGAA 4.1 MANUAL CHECKS (requièrent un jugement humain)
# RGAA 4.1 - https://accessibilite.numerique.gouv.fr/methode/rgaa/
# ──────────────────────────────────────────────────────────────────────────────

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