"""Controlled article type; category remains the navigation section."""
import re
GENRES = {"Essays": "essay", "Features": "feature", "Guides": "guide"}
LICENSE = "CC-BY-SA-4.0"


def resolve_type(meta):
    cats = meta.get("categories")
    if not isinstance(cats, list) or len(cats) != 1 or cats[0] not in GENRES:
        raise ValueError("Choose exactly one category: Essays, Features or Guides")
    default = GENRES[cats[0]]
    kind = meta.get("article-type", default)
    if kind != default and not (kind == "editorial" and cats[0] == "Essays"):
        raise ValueError("article-type incompatible with categories; editorial belongs to Essays")
    if meta.get("license", LICENSE) != LICENSE:
        raise ValueError("The approved publication license is CC-BY-SA-4.0")
    if kind == "editorial" and (meta.get("abstract") or meta.get("keywords")):
        raise ValueError("Editorials have no abstract or keywords")
    return kind

def check_language_package(meta, body):
    """One bilingual record currently supports Spanish original + English translation."""
    languages = meta.get("languages")
    translated_title = meta.get("translated-title")
    if languages is None and translated_title is None:
        if "#english-version" in body or ".sip-translation" in body:
            raise ValueError("Translation section requires languages and translated-title metadata")
        return
    if (meta.get("lang") != "es" or languages != ["es", "en"] or resolve_type(meta) != "editorial"
            or meta.get("translation-of") is not None):
        raise ValueError("The bilingual Editorial is one Spanish-original/English-translation record")
    if not isinstance(translated_title, str) or not translated_title.strip() or "\n" in translated_title:
        raise ValueError("Provide one approved English translated-title")
    header = "## " + translated_title + " {#english-version .essay-section}"
    marker = ':::: {.sip-translation lang="en"}'
    note = r'\[Originally written in Spanish.\]'
    if body.count(marker) != 1 or body.count(header) != 1 or body.count(note) != 1:
        raise ValueError("Bilingual Editorial requires the exact English section, heading and original-language note")
    section = body.split(marker, 1)[1]
    expected = header + "\n\n" + note
    if not section.lstrip().startswith(expected):
        raise ValueError("English heading and original-language note must be at the start of the translation")
    if not re.search(r'(?m)^::::[ \t]*$', section) or not section.split(note, 1)[1].split("\n::::", 1)[0].strip():
        raise ValueError("English translation must contain reviewed text in its language section")
