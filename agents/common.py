"""Shared helpers: COBOL PIC -> .NET type mapping, paths, JSON I/O."""
import json
import os
import re

BASE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SAMPLE_DIR = os.path.join(BASE_DIR, "sample_data")
OUTPUT_DIR = os.path.join(BASE_DIR, "output")


def read_file(path):
    with open(path, "r", encoding="utf-8", errors="replace") as f:
        return f.read()


def write_json(path, data):
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, "w", encoding="utf-8") as f:
        json.dump(data, f, indent=2)


def read_json(path):
    with open(path, "r", encoding="utf-8") as f:
        return json.load(f)


_PIC_PART_RE = re.compile(r"^([9X])\((\d+)\)$")


def _count_part(part):
    """'9(7)' -> ('9', 7); '99' -> ('9', 2); 'X(6)' -> ('X', 6); '' -> (None, 0)"""
    if not part:
        return None, 0
    m = _PIC_PART_RE.match(part)
    if m:
        return m.group(1), int(m.group(2))
    return part[0], len(part)


def map_pic_to_dotnet(field_name, pic, comp):
    """Translate a COBOL PIC clause + usage (COMP-3 etc.) into a .NET type.

    Returns dict: dotnet_type, size (storage bytes for the source field),
    precision, scale, signed, notes (edge cases worth flagging).
    """
    notes = []
    pic = (pic or "").upper()
    comp = (comp or "").upper()

    signed = pic.startswith("S")
    core = pic[1:] if signed else pic

    if "V" in core:
        int_part, dec_part = core.split("V", 1)
    else:
        int_part, dec_part = core, ""

    int_type, int_len = _count_part(int_part)
    dec_type, dec_len = _count_part(dec_part)

    is_packed = comp in ("COMP-3", "COMPUTATIONAL-3")
    if is_packed:
        notes.append("COMP-3 packed-decimal field: verify unpacking precision in interop layer")

    if int_type == "X":
        dotnet_type = "string"
        size = int_len
        precision, scale = None, None
        if "DATE" in field_name.upper():
            notes.append("Alphanumeric field but name suggests a date - confirm format before mapping")
    else:
        total_digits = int_len + dec_len
        if dec_len > 0 or is_packed:
            dotnet_type = "decimal"
            precision, scale = total_digits, dec_len
            size = (total_digits // 2) + 1 if is_packed else total_digits
        else:
            precision, scale = total_digits, 0
            size = total_digits
            if "DATE" in field_name.upper() and int_len == 8:
                dotnet_type = "DateTime"
                notes.append("8-digit numeric date (yyyyMMdd) - parse explicitly, do not trust implicit conversion")
            else:
                dotnet_type = "int" if total_digits <= 9 else "long"

    return {
        "dotnet_type": dotnet_type,
        "size": size,
        "precision": precision,
        "scale": scale,
        "signed": signed,
        "notes": notes,
    }


def cyclomatic_complexity(text):
    """Rough decision-point count: IF / EVALUATE / WHEN / UNTIL / AND / OR, +1 base."""
    keywords = [r"\bIF\b", r"\bEVALUATE\b", r"\bWHEN\b", r"\bUNTIL\b", r"\bAND\b", r"\bOR\b"]
    count = 1
    for kw in keywords:
        count += len(re.findall(kw, text, flags=re.IGNORECASE))
    return count


def count_loc(text, comment_prefixes=("*",)):
    loc = 0
    for line in text.splitlines():
        stripped = line.strip()
        if not stripped:
            continue
        indicator = line[6:7] if len(line) > 6 else ""
        if indicator in comment_prefixes:
            continue
        if stripped.startswith("*"):
            continue
        loc += 1
    return loc
