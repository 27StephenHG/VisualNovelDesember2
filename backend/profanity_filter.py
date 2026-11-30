"""Profanity filter for Bini Hearts (Indonesian + English).

Catches: plain words, repeated letters (anjiiing), leetspeak (4nj1ng),
separators (a.n.j.i.n.g / a n j i n g), and common abbreviations (kntl, mmk).
Short/ambiguous words are matched only as whole tokens to avoid false
positives (e.g. "asuransi" is NOT flagged).
"""
import re
import unicodedata

# Whole-token only (short or easily found inside normal words)
EXACT_WORDS = {
    "asu", "tai", "taik", "bgst", "bgsd", "kntl", "mmk", "mmq", "ngntd", "jnck",
    "pepek", "pepeq", "ajg", "anj", "anjg", "kntol", "kontl", "fck", "fuk",
    "wtf", "stfu", "cok", "jancuk", "jembt", "jmbt", "tolol", "goblok", "gblk",
    "bgsat", "pntek", "pntk",
}

# Flexible (letters may repeat / be separated). Spelled in canonical form.
FLEXIBLE_WORDS = [
    "anjing", "anjink", "anjir", "anjrit", "anjeng", "anying",
    "kontol", "kentol", "kontolodon", "kntl",
    "memek", "mamak", "pepek", "peyek",   # peyek is a snack; remove if too strict
    "ngentot", "ngentod", "entot", "ngewe",
    "bangsat", "bajingan", "brengsek", "keparat", "sialan",
    "jancok", "jancuk", "jembut", "jembot", "itil",
    "goblok", "tolol", "idiot", "bego",
    "pantek", "pukimak", "cibai", "lonte", "pelacur", "jablay", "perek",
    "babi", "bedebah", "setan", "sinting",
    "fuck", "fucking", "fucker", "motherfucker", "shit", "bitch", "asshole",
    "pussy", "cunt", "bastard", "slut", "whore", "dumbass",
]
# Remove words that are too ambiguous in normal story dialogue
FLEXIBLE_WORDS = [w for w in FLEXIBLE_WORDS if w not in {"peyek", "setan", "itil", "bego", "idiot", "mamak"}]

LEET = str.maketrans({"0": "o", "1": "i", "3": "e", "4": "a", "5": "s", "7": "t",
                      "@": "a", "$": "s", "!": "i", "|": "i", "8": "b"})
SEP = r"[\W_]{0,2}"


def _normalize(text: str) -> str:
    text = unicodedata.normalize("NFKD", text)
    text = "".join(c for c in text if not unicodedata.combining(c))
    return text.lower().translate(LEET)


def _flex_pattern(word: str) -> re.Pattern:
    parts = [re.escape(ch) + "+" for ch in word]
    return re.compile(r"(?<![a-z])" + SEP.join(parts) + r"(?![a-z])")


_FLEX = [(w, _flex_pattern(w)) for w in FLEXIBLE_WORDS]


def check_profanity(text: str) -> dict:
    """Return {"flagged": bool, "matches": [..]}."""
    norm = _normalize(text)
    found = set()
    # token pass (collapses repeated letters: "kntllll" -> "kntl")
    for tok in re.findall(r"[a-z]+", norm):
        collapsed = re.sub(r"(.)\1+", r"\1", tok)
        if tok in EXACT_WORDS or collapsed in EXACT_WORDS:
            found.add(tok)
    # flexible pass (handles separators and repeats)
    for word, pat in _FLEX:
        if pat.search(norm):
            found.add(word)
    return {"flagged": bool(found), "matches": sorted(found)}


def mask_profanity(text: str) -> str:
    """Optional: replace flagged words with asterisks instead of blocking."""
    norm = _normalize(text)
    out = text
    for word, pat in _FLEX:
        for m in pat.finditer(norm):
            out = out[:m.start()] + "*" * (m.end() - m.start()) + out[m.end():]
    return out
