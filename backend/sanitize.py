"""
Sanitization des entrées utilisateur.
- Supprime les balises HTML (prévient XSS)
- Tronque si trop long
- Nettoie les espaces superflus
"""
import re
import html


# Tailles maximales par type de champ
MAX_LEN = {
    "message":     2000,
    "description": 5000,
    "comment":     1000,
    "short":        255,
    "title":        300,
    "reason":       500,
}

_TAG_RE = re.compile(r"<[^>]+>")


def strip_tags(text: str) -> str:
    """Supprime toutes les balises HTML."""
    return _TAG_RE.sub("", text)


def sanitize(text: str | None, kind: str = "short", *, allow_newlines: bool = False) -> str:
    """
    Nettoie une chaîne :
    1. Convertit les entités HTML en texte brut
    2. Supprime les balises HTML
    3. Normalise les espaces
    4. Tronque à la longueur maximale du type donné
    """
    if not text:
        return ""

    # Décoder les entités HTML (&amp; → &, &lt; → <, etc.)
    text = html.unescape(text)
    # Supprimer les balises
    text = strip_tags(text)

    if allow_newlines:
        # Normaliser les sauts de ligne (max 2 consécutifs)
        text = re.sub(r"\n{3,}", "\n\n", text)
        # Espaces en fin de ligne
        text = "\n".join(line.rstrip() for line in text.splitlines())
    else:
        # Tout aplatir sur une seule ligne
        text = " ".join(text.split())

    max_len = MAX_LEN.get(kind, MAX_LEN["short"])
    return text[:max_len].strip()


def sanitize_message(content: str | None) -> str:
    return sanitize(content, "message", allow_newlines=True)


def sanitize_description(text: str | None) -> str:
    return sanitize(text, "description", allow_newlines=True)


def sanitize_short(text: str | None) -> str:
    return sanitize(text, "short")


def sanitize_title(text: str | None) -> str:
    return sanitize(text, "title")


def sanitize_reason(text: str | None) -> str:
    return sanitize(text, "reason")
