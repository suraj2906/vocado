import re


def normalize_uae(raw: str) -> str:
    """Normalize UAE numbers to +971XXXXXXXXX. Unknown formats are returned stripped."""
    s = re.sub(r"[^\d+]", "", raw or "")
    if s.startswith("00"):
        s = "+" + s[2:]
    if s.startswith("+"):
        return s
    if s.startswith("971"):
        return "+" + s
    if s.startswith("0") and len(s) in (9, 10):
        return "+971" + s[1:]
    if len(s) == 9 and s.startswith("5"):
        return "+971" + s
    return s
