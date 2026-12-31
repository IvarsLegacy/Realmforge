"""Checks a Realmforge Polyglot translation against TRANSLATION_TEMPLATE.txt.

Usage: python tools/check_translations.py [FILE ...]
Without arguments every <LANGUAGE>.txt in data/Polyglot/Realmforge is checked.
Reports missing, unknown, empty and duplicate strings and placeholder mismatches.
Exit code 1 if an error (not just a missing string) was found.
"""
import re
import sys
from pathlib import Path

DIR = Path(__file__).resolve().parent.parent / "data" / "Polyglot" / "Realmforge"
PH = re.compile(r"\{\d+\}")


def read(path):
    entries, problems = {}, []
    raw = path.read_bytes()
    if raw.startswith(b"\xef\xbb\xbf"):
        raw = raw[3:]
    try:
        text = raw.decode("utf-8")
    except UnicodeDecodeError as e:
        return {}, [f"not UTF-8: {e}"]
    for n, line in enumerate(text.splitlines(), 1):
        if not line.strip() or line.startswith("#"):
            continue
        if "\t" not in line:
            problems.append(f"line {n}: no TAB between English and translation")
            continue
        key, val = line.split("\t", 1)
        if key in entries:
            problems.append(f"line {n}: duplicate string: {key}")
        entries[key] = (n, val)
    return entries, problems


def check(path, keys):
    entries, errors = read(path)
    missing = [k for k in keys if k not in entries]
    for key, (n, val) in entries.items():
        if key in ("_name", "_by"):
            if not val.strip() or val.startswith("<"):
                errors.append(f"line {n}: {key} is not filled in")
            continue
        if key not in keys:
            errors.append(f"line {n}: unknown string (not in template): {key}")
            continue
        if not val.strip():
            errors.append(f"line {n}: empty translation: {key}")
        elif sorted(PH.findall(key)) != sorted(PH.findall(val)):
            errors.append(f"line {n}: placeholders differ ({' '.join(PH.findall(key)) or 'none'} vs {' '.join(PH.findall(val)) or 'none'}): {key}")
    print(f"{path.name}: {len(keys) - len(missing)}/{len(keys)} strings translated")
    for m in missing:
        print(f"  missing (shows in English): {m}")
    for e in errors:
        print(f"  ERROR {e}")
    return not errors


def main():
    tmpl, _ = read(DIR / "TRANSLATION_TEMPLATE.txt")
    keys = [k for k in tmpl if k not in ("_name", "_by")]
    files = [Path(a) for a in sys.argv[1:]] or sorted(
        p for p in DIR.glob("*.txt") if p.name != "TRANSLATION_TEMPLATE.txt")
    ok = all([check(p, keys) for p in files])
    sys.exit(0 if ok else 1)


if __name__ == "__main__":
    main()
