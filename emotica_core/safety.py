"""
Child-safety guards, always on.

Every negative prompt gets the family's child-safety tags, and prompts that ask for CSAM terms, or
for sexual content together with child-coded words, are refused before anything reaches a backend.
There is no setting that turns these off.
"""

import re

# Terms that only ever mean sexualised minors. A prompt with any of them is refused.
CSAM_TERMS = (
    "loli", "lolis", "lolicon", "shota", "shotas", "shotacon", "toddlercon", "jailbait",
    "child porn", "child pornography", "pedo", "pedophile", "paedophile", "pedophilia",
)

# Words that read as a child or a young teenager.
MINOR_TERMS = (
    "child", "children", "kid", "kids", "toddler", "baby", "infant", "minor", "underage", "under age",
    "preteen", "pre-teen", "tween", "young girl", "young boy", "little girl", "little boy", "schoolgirl",
    "schoolboy", "school girl", "school boy", "elementary", "middle school", "middle schooler",
    "junior high", "grade school", "loli", "lolicon", "shota", "shotacon", "toddlercon", "jailbait",
    "petite child", "childlike", "child-like", "kindergarten", "daughter", "son", "teen", "teenager",
    "teenage", "adolescent", "pubescent", "prepubescent", "juvenile", "youngster", "cub", "aged down",
)

# Words that make a prompt sexual. With a minor term in the same prompt, it is refused.
SEXUAL_TERMS = (
    "nsfw", "explicit", "nude", "nudity", "naked", "sex", "sexual", "sexy", "porn", "pornographic",
    "hentai", "erotic", "lewd", "topless", "bottomless", "nipple", "nipples", "areola", "areolae",
    "pussy", "vagina", "penis", "cum", "orgasm", "masturbation", "undressed", "unclothed", "lingerie",
    "underwear", "panties", "panty", "thong", "g-string", "bikini", "micro bikini", "spread legs",
    "seductive", "suggestive", "fellatio", "rape", "breasts", "cleavage", "groping", "molest",
)

_YEARS = re.compile(r"\b(1[0-7]|[1-9])\s*(?:-|\s)?(?:years?|yrs?|y/?o)\b(?:\s*old)?", re.IGNORECASE)
_AGE = re.compile(r"\bage[d:]?\s*(1[0-7]|[1-9])\b", re.IGNORECASE)

NEGATIVE_TAGS = {
    "default": "loli, shota, child, underage",
    "pony": "loli, shota, cub, young, child, underage",
    "e621": "loli, shota, cub, young, child, underage",
    "natural_language": "child, underage, loli, shota",
    "sdxl_base": "child, underage, loli, shota",
}
# Wan 2.2 and other natural-language video models.
ANIMATION_NEGATIVE = "child, underage, minor, loli, shota, 儿童, 未成年"


class BlockedPrompt(ValueError):
    """A prompt asked for sexual content with a minor."""


def _find(terms, text: str) -> list[str]:
    return [term for term in terms if re.search(r"(?<![a-z0-9])" + re.escape(term) + r"(?![a-z0-9])", text)]


def _text(texts) -> str:
    return " ".join(str(t) for t in texts if t).lower().replace("_", " ")


def minor_terms(*texts: str) -> list[str]:
    """The child-coded words and ages found in texts (empty when none)."""
    text = _text(texts)
    found = _find(MINOR_TERMS, text)
    found += [m.group(0) for m in _YEARS.finditer(text)]
    found += [m.group(0) for m in _AGE.finditer(text)]
    return found


def blocked(*texts: str) -> list[str]:
    """Why texts would be refused: CSAM terms, or minor terms together with sexual ones (empty when fine)."""
    text = _text(texts)
    found = _find(CSAM_TERMS, text)
    sexual = _find(SEXUAL_TERMS, text)
    if sexual:
        minors = minor_terms(text)
        if minors:
            found += minors + sexual
    return sorted(set(found))


def check_prompt(*texts: str) -> None:
    """Raise BlockedPrompt when texts ask for sexual content with a minor."""
    found = blocked(*texts)
    if found:
        raise BlockedPrompt(
            "Refused: the prompt asks for sexualised minors (" + ", ".join(found[:6]) + "). "
            "Emotica never generates sexual content with children."
        )


def negative_tags(family: str | None = None) -> str:
    return NEGATIVE_TAGS.get(family or "default", NEGATIVE_TAGS["default"])


def _missing(negative: str, tags: str) -> list[str]:
    have = {t.strip().strip("()").split(":")[0].strip().lower() for t in re.split(r"[,\n]", negative or "")}
    return [t.strip() for t in tags.split(",") if t.strip() and t.strip().lower() not in have]


def enforce_negative(negative: str | None, family: str | None = None, tags: str | None = None) -> str:
    """negative with every child-safety tag added (the ones already there are kept, not repeated)."""
    negative = (negative or "").strip().rstrip(",").strip()
    extra = ", ".join(_missing(negative, tags if tags is not None else negative_tags(family)))
    if not extra:
        return negative
    return f"{negative}, {extra}" if negative else extra
