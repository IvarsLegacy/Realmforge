"""Builds data/Polyglot/Realmforge/TRANSLATION_TEMPLATE.txt from GERMAN.txt.

GERMAN.txt is the complete list of translatable strings. The template keeps
every English string, the _name/_by lines and the section comments, with the
translation column left empty for translators.
"""
from pathlib import Path

DIR = Path(__file__).resolve().parent.parent / "data" / "Polyglot" / "Realmforge"

HEADER = [
    "# Realmforge - translation template (Polyglot).",
    "# Format: English<TAB>Translation, one string per line, UTF-8.",
    "# Save as <LANGUAGE>.txt in this folder, e.g. RUSSIAN.txt, FRENCH.txt.",
    "# Keep placeholders like {0} and {1} exactly as they are. Lines starting with # are comments.",
    "# Check your file: python tools/check_translations.py <file>",
    "_name\t<name of your language, e.g. Русский>",
    "_by\t<your name>",
]


def main():
    out = list(HEADER)
    for line in (DIR / "GERMAN.txt").read_text(encoding="utf-8").splitlines():
        if not line.strip():
            out.append("")
        elif line.startswith("#"):
            if line.startswith("# Realmforge - Deutsch"):
                continue
            out.append(line)
        else:
            key = line.split("\t", 1)[0]
            if key in ("_name", "_by"):
                continue
            out.append(key + "\t")
    (DIR / "TRANSLATION_TEMPLATE.txt").write_bytes(("\r\n".join(out) + "\r\n").encode("utf-8"))
    print(f"TRANSLATION_TEMPLATE.txt: {sum(1 for l in out if l and not l.startswith('#') and not l.startswith('_'))} strings")


if __name__ == "__main__":
    main()
