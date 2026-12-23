"""How each registry writes its holders, and how to split that text into parts."""

import re

HOLDER_FORMATS = {
    "whole": r"(?P<name>.+)",
    "colon_pct": r"(?P<name>.+?): (?P<pct>\d+\.\d+)%(?:[;,]?\s+|$)",
    "paren_pct": r"(?P<name>.+?) \((?P<pct>\d+(?:\.\d+)?)%\)(?:, |$)",
    "dash_pct": r"(?P<name>.+?) - (?P<pct>\d+(?:\.\d+)?)%(?:[;,]\s*|$)",
    "pct_name": r"\((?P<pct>\d+(?:\.\d+)?)\) (?P<name>.+?)(?:, (?=\(\d+(?:\.\d+)?\) )|$)",
    "qc_list": r"(?P<name>.+?) \((?P<num>\d+)\) (?P<pct>\d+(?:[.,]\d+)?) %(?: \([^)]*\))?(?:[;,]\s*|$)",
}
COMPILED = {k: re.compile(v, re.S) for k, v in HOLDER_FORMATS.items()}

COMPANY = re.compile(
    r"\b(inc|ltd|lt[ée]e|limited|limit[ée]e|corp|corporation|company|co|llc|lp|l\.p|plc|ulc|ltée|s\.?e\.?n\.?c|gp|partnership"
    r"|resources?|ressources|mines?|mining|mini[eè]res?|minerals?|minerais|exploration|explorations|gold|metals?|m[ée]taux|energy|uranium|lithium"
    r"|ventures?|holdings?|group|groupe|enterprises?|entreprises|trust|joint venture|nation|band|government|crown"
    r"|qu[ée]bec inc|association|university|foundation|society|consulting|services|royalt(?:y|ies)|\d{5,})\b",
    re.I,
)


def split_holders(text: str | None, fmt: str) -> list[tuple[str, str, float | None]]:
    """Return (name, registry number, percent) for each holder. Text we can't split is kept whole."""
    text = (text or "").strip()
    out, pos = [], 0
    while pos < len(text):
        m = COMPILED[fmt].match(text, pos)
        if not m or m.end() == pos:
            return [(text, "", None)]
        g = m.groupdict()
        pct = g.get("pct")
        out.append((g["name"].strip(), g.get("num") or "", float(pct.replace(",", ".")) if pct else None))
        pos = m.end()
    return out


def normalize(name: str) -> str:
    return " ".join(re.sub(r"[^\w\s]", " ", name.casefold()).split())


def looks_like_company(name: str) -> bool:
    return bool(COMPANY.search(name))
