"""Partie 4 - Règles de détection d'urgence.

Le corpus CFPB est en anglais : les règles le sont aussi. L'étude de conception retient des règles
de mots-clés (transparentes, auditables) plutôt qu'un modèle, faute de données d'urgence étiquetées.

Principe : chaque règle a un poids (1 à 3) et compte au plus une fois. La réclamation est marquée
urgente si la somme des poids atteint `URGENCY_THRESHOLD` (3 par défaut). Conséquences voulues :

- un signal fort seul suffit (usurpation d'identité, saisie, expulsion, arrestation...) ;
- un signal moyen seul ne suffit pas (le mot « fraud » figure dans ~20 % des réclamations du
  corpus, « immediately » dans ~13 % : les marquer toutes noierait les vraies urgences) ;
- des signaux moyens ou faibles s'additionnent (fraude + fonds bloqués => urgent).

Ces règles sont des heuristiques NON validées : il n'existe pas de vérité terrain « urgent / non urgent »
dans le dataset. Voir `docs/api_endpoints.md` (limites). Les poids et le seuil sont réglables ici.

    from backend.urgency import detect_urgency
    detect_urgency("They are foreclosing on my house next week")
    # -> UrgencyResult(urgent=True, score=3, reasons=[UrgencyReason(rule='foreclosure_eviction', ...)])
"""
from __future__ import annotations

import re
from dataclasses import dataclass, field

URGENCY_THRESHOLD = 3

_RE_APOS = re.compile(r"[’‘`´]")


@dataclass(frozen=True)
class Rule:
    name: str
    weight: int
    pattern: re.Pattern
    description: str


def _rule(name: str, weight: int, pattern: str, description: str) -> Rule:
    return Rule(name, weight, re.compile(pattern, re.I), description)


RULES: tuple[Rule, ...] = (
    # --- Signaux forts (poids 3) : un seul suffit ---
    _rule("identity_theft", 3,
          r"\bidentity (theft|thief|was stolen|has been stolen)\b|\bstolen identity\b"
          r"|\b(someone|somebody|they) (opened|used|took out)\b.{0,40}\b(in )?my (name|identity|social)\b",
          "Usurpation d'identité"),
    _rule("unauthorized_activity", 3,
          r"\bunauthori[sz]ed (transactions?|charges?|withdrawals?|transfers?|access|purchases?|"
          r"payments?|activity|debits?|accounts?|logins?)\b"
          r"|\bfraudulent (transactions?|charges?|withdrawals?|transfers?|activity|accounts?|loans?|"
          r"purchases?|payments?|debits?)\b",
          "Opération ou accès non autorisé / frauduleux"),
    _rule("account_compromised", 3,
          r"\b(hacked|hackers?|hacking|phished|account takeover|(my |the )?account (was |is |has been )?compromised)\b",
          "Compte piraté ou compromis"),
    _rule("foreclosure_eviction", 3,
          r"\bforeclos\w*|\bevict\w*|\bsheriff'?s? sale\b|\bhomeless\b|\blos(e|ing|s of) (of )?(my |our )?(home|house)\b",
          "Saisie immobilière, expulsion, perte du logement"),
    _rule("repossession", 3,
          r"\brepossess\w*|\blos(e|ing) (my|our|the) (car|vehicle|truck)\b|\btow(ed|ing) (my|the|our) (car|vehicle|truck)\b",
          "Reprise ou perte du véhicule"),
    _rule("garnishment", 3,
          r"\bgarnish\w*|\blevied\b|\bbank levy\b",
          "Saisie sur salaire ou sur compte"),
    _rule("legal_action", 3,
          r"\barrest warrant\b|\bwarrant (for|out for) my arrest\b|\bgo(ing)? to jail\b|\bsummons\b|\bcourt date\b"
          r"|\bserved (with|me)\b|\bsued me\b|\bdefault judgment\b|\blawsuit (was |has been )?filed\b",
          "Action en justice engagée ou arrestation évoquée"),
    _rule("financial_hardship", 3,
          r"\b(can'?t|cannot|unable to|couldn'?t) (afford|pay for) (my |our )?(rent|food|groceries|medication|medicine|"
          r"bills|mortgage|utilities)\b|\bno (money|food) (for|to)\b|\bmedical emergency\b|\bbankrupt\w*",
          "Détresse financière déclarée"),
    # --- Signaux moyens (poids 2) : insuffisants seuls ---
    _rule("fraud_scam", 2,
          r"\bfraud\b(?!\s+(department|dept|team|alert|prevention|protection|specialist))"
          r"|\b(fraudulent|scam|scammed|scammer|phishing|swindle[dr]?)\b",
          "Fraude ou arnaque évoquée (hors « fraud department »)"),
    _rule("stolen", 2,
          r"\b(stolen|stole|theft)\b",
          "Vol évoqué"),
    _rule("blocked_funds", 2,
          r"\blocked out\b|\baccount (is |was |has been |got )?(frozen|locked|suspended)\b"
          r"|\bfunds? (is |are |were |was |have been |has been )?(frozen|on hold|withheld)\b"
          r"|\b(can'?t|cannot|unable to|couldn'?t) access my (money|funds|account|savings)\b",
          "Fonds ou compte bloqués"),
    _rule("legal_threat", 2,
          r"\b(threat(en\w*|s)?)\b.{0,60}\b(sue|suing|lawsuit|arrest|jail|court|police|sheriff|garnish\w*|lawyer|attorney)\b",
          "Menace de poursuites ou d'arrestation"),
    _rule("harassment", 2,
          r"\bharass\w*|\bcall(s|ed|ing)? my (employer|work|workplace|boss|family|relatives|neighbou?rs)\b"
          r"|\bcall(s|ed|ing)? me (\d+|several|multiple|many) times\b|\bcall(s|ed|ing)? (me )?(constantly|nonstop|non-stop|all day)\b",
          "Harcèlement ou appels abusifs"),
    # --- Signaux faibles (poids 1) : ne comptent qu'en combinaison ---
    _rule("explicit_urgency", 1,
          r"\b(urgent(ly)?|emergency|asap|time[- ]sensitive|deadline|as soon as possible)\b"
          r"|\bimmediate (attention|action|assistance|help|response|resolution|relief)\b"
          r"|\b(need|needs|require|requires|requesting) [^.]{0,40}\bimmediately\b",
          "Demande d'urgence explicite (« urgent », « immediate attention »...)"),
)


@dataclass
class UrgencyReason:
    rule: str
    weight: int
    match: str
    description: str


@dataclass
class UrgencyResult:
    urgent: bool
    score: int
    threshold: int = URGENCY_THRESHOLD
    reasons: list[UrgencyReason] = field(default_factory=list)


def detect_urgency(text: str, threshold: int = URGENCY_THRESHOLD) -> UrgencyResult:
    """Évalue l'urgence d'un texte (de préférence déjà anonymisé).

    Retourne le score cumulé, l'indicateur `urgent` (score >= seuil) et, pour chaque règle
    déclenchée, l'extrait qui l'a déclenchée (court, pour que le conseiller puisse vérifier).
    """
    if not text:
        return UrgencyResult(False, 0, threshold, [])
    normalized = _RE_APOS.sub("'", text)
    reasons: list[UrgencyReason] = []
    score = 0
    for rule in RULES:
        m = rule.pattern.search(normalized)
        if m:
            score += rule.weight
            snippet = re.sub(r"\s+", " ", m.group(0)).strip()[:80]
            reasons.append(UrgencyReason(rule.name, rule.weight, snippet, rule.description))
    reasons.sort(key=lambda r: -r.weight)
    return UrgencyResult(score >= threshold, score, threshold, reasons)
