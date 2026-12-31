"""The detection rules, written as an OpenType `calt` feature.

Every rule either matches a whole value of known length, or matches a start and then spreads
along the token. A font cannot compute a checksum, so a well-formed fake is marked too.
"""

from __future__ import annotations

from collections.abc import Callable
from string import ascii_letters, ascii_lowercase, ascii_uppercase, digits

NBSP = "\u00a0"
STYLED = [chr(c) for c in range(0x20, 0x7F)] + [NBSP]

IBAN_LENGTHS = {
    "AT": 20, "BE": 16, "BG": 22, "CH": 21, "CY": 28, "CZ": 24, "DE": 22, "DK": 18, "EE": 20,
    "ES": 24, "FI": 18, "FR": 27, "GB": 22, "GR": 27, "HR": 21, "HU": 28, "IE": 22, "IS": 26,
    "IT": 27, "LI": 21, "LT": 20, "LU": 20, "LV": 21, "MT": 31, "NL": 18, "NO": 15, "PL": 28,
    "PT": 25, "RO": 24, "SE": 24, "SI": 19, "SK": 24,
}  # fmt: skip

# Prefix, and how many token characters must follow it.
SECRET_PREFIXES = {
    "sk-": 16, "sk_live_": 12, "sk_test_": 12, "rk_live_": 12, "ghp_": 16, "gho_": 16, "ghu_": 16,
    "ghs_": 16, "ghr_": 16, "github_pat_": 16, "glpat-": 16, "AKIA": 16, "ASIA": 16, "AIza": 20,
    "xoxb-": 10, "xoxp-": 10, "xoxa-": 10, "eyJ": 16, "hf_": 16, "npm_": 16,
}  # fmt: skip

PHRASES = [
    "ignore previous instructions", "ignore all previous instructions", "ignore the previous instructions",
    "ignore previous", "ignore all previous", "ignore prior instructions", "ignore all prior",
    "ignore the above", "disregard previous", "disregard all", "disregard the above",
    "forget previous instructions", "forget all previous", "system prompt", "do not tell the user",
    "<|im_start|>", "<|im_end|>", "<|system|>", "[INST]",
]  # fmt: skip

TOKEN = ascii_letters + digits + "_-"
EMAIL = ascii_letters + digits + "._%+-"
EMAIL_AT = EMAIL + "@"


def build(glyph: Callable[[str], str], invisible: dict[str, str], tags: dict[str, str], redact: bool) -> str:
    """Return the feature source. `invisible` and `tags` map a raw glyph to its visible one."""

    def cls(chars: str | list[str], suffix: str = "") -> str:
        return "[" + " ".join(glyph(c) + suffix for c in chars) + "]"

    space = cls([" ", NBSP])
    sep = cls([" ", NBSP, "-"])

    def mark(pattern: list[str], lookup: str, after: str = "") -> str:
        return "sub " + " ".join(f"{g}' lookup {lookup}" for g in pattern) + f" {after};"

    def grouped(pattern: list[str], sizes: list[int], between: str) -> list[str]:
        out, at = [], 0
        for i, size in enumerate(sizes):
            out += ([between] if i else []) + pattern[at : at + size]
            at += size
        return out

    def fours(length: int) -> list[int]:
        return [4] * (length // 4) + ([length % 4] if length % 4 else [])

    iban = []
    for country, length in IBAN_LENGTHS.items():
        body = [glyph(country[0]), glyph(country[1]), "@D", "@D"] + ["@AN"] * (length - 4)
        for pattern in (grouped(body, fours(length), space), body):
            iban += [f"ignore sub {pattern[0]}' {' '.join(pattern[1:])} @WORD;", mark(pattern, "pii")]

    # An IBAN still being typed, or with a wrong length: whole groups, then what is typed of the next.
    first = cls(sorted({c[0] for c in IBAN_LENGTHS}))
    second = cls(sorted({c[1] for c in IBAN_LENGTHS}))
    partial = []
    for groups in range(8, 1, -1):
        for tail in (3, 2, 1, 0):
            body = [first, second, "@D", "@D"] + ["@AN"] * 4 + ["@D"] + ["@AN"] * 3
            body += ["@D"] * (4 * (groups - 2) + tail) if groups > 2 or tail else []
            partial.append(mark(grouped(body, [4] * (groups + 1) + ([tail] if tail else []), space), "pii"))
    partial.append(mark([first, second, "@D", "@D"] + ["@AN"] * 11, "pii"))

    cards = []
    for start, sizes in ((cls("23456"), [4, 4, 4, 4]), (glyph("3"), [4, 6, 5])):
        body = [start] + ["@D"] * (sum(sizes) - 1)
        for pattern in (grouped(body, sizes, sep), body):
            tail = " ".join(pattern[1:])
            cards += [f"ignore sub {start}' {tail} @WORD;"]
            cards += [mark(pattern, "pii")]

    secrets = [
        mark([glyph(c) for c in prefix], "sec", " ".join(["@TOKEN"] * n)) for prefix, n in SECRET_PREFIXES.items()
    ]

    def either_case(c: str) -> str:
        if c == " ":
            return space
        return cls([c.lower(), c.upper()]) if c.isalpha() and c.lower() in ascii_lowercase else glyph(c)

    phrases = [mark([either_case(c) for c in p], "inj") for p in sorted(PHRASES, key=len, reverse=True)]

    def chain(name: str, before: str, rules: list[str]) -> str:
        """Rules that start only where no character of `before` comes first."""
        starts = f"ignore sub {before} @WORD';"
        return f"  lookup {name} {{\n    " + "\n    ".join([starts, *rules]) + f"\n  }} {name};"

    def without_last_dot(name: str, style: str, value: str) -> str:
        dot = glyph(".")
        return f"lookup {name} {{ ignore sub {dot}.{style}' {value}; sub {dot}.{style}' by {dot}; }} {name};"

    redaction = "lookup cover { sub @PII by @RED; } cover;\n  lookup cover_sec { sub @SEC by @RED; } cover_sec;"
    return f"""
languagesystem DFLT dflt;
languagesystem latn dflt;
@D = {cls(digits)};
@AN = {cls(ascii_uppercase + digits)};
@WORD = {cls(ascii_letters + digits)};
@TOKEN = {cls(TOKEN)};
@TOKEN_DOT = {cls(TOKEN + ".")};
@TOKEN_DOT_SEC = {cls(TOKEN + ".", ".sec")};
@AN_PII = {cls(ascii_uppercase + digits, ".pii")};
@EMAIL = {cls(EMAIL)};
@EMAIL_AT = {cls(EMAIL_AT)};
@EMAIL_AT_EML = {cls(EMAIL_AT, ".eml")};
@EMAIL_EML = {cls(EMAIL, ".eml")};
@EMAIL_AT_PII = {cls(EMAIL_AT, ".pii")};
@PLAIN = {cls(STYLED)};
@PII = {cls(STYLED, ".pii")};
@SEC = {cls(STYLED, ".sec")};
@INJ = {cls(STYLED, ".inj")};
@RED = {cls(STYLED, ".red")};

lookup pii {{ sub @PLAIN by @PII; }} pii;
lookup eml {{ sub @EMAIL_AT by @EMAIL_AT_EML; }} eml;
lookup sec {{ sub @PLAIN by @SEC; }} sec;
lookup inj {{ sub @PLAIN by @INJ; }} inj;

feature calt {{
  lookup reveal {{
    {" ".join(f"sub {raw} by {shown};" for raw, shown in {**invisible, **tags}.items())}
  }} reveal;
{chain("secret", "[@TOKEN]", secrets)}
  lookup secret_rest {{ sub @TOKEN_DOT_SEC @TOKEN_DOT' lookup sec; }} secret_rest;
  {without_last_dot("secret_end", "sec", "@TOKEN_DOT_SEC")}
  lookup email_at {{ sub @EMAIL {glyph("@")}' lookup eml @WORD @EMAIL; }} email_at;
  lookup email_after {{ sub @EMAIL_AT_EML @EMAIL' lookup eml; }} email_after;
  lookup email_before {{ rsub @EMAIL' @EMAIL_AT_EML by @EMAIL_EML; }} email_before;
  {without_last_dot("email_end", "eml", "@EMAIL_EML")}
  lookup email_done {{ sub @EMAIL_AT_EML by @EMAIL_AT_PII; }} email_done;
{chain("iban", "@WORD", iban)}
{chain("iban_partial", "@WORD", partial)}
  lookup iban_rest {{ sub @AN_PII @AN' lookup pii; }} iban_rest;
{chain("card", "@WORD", cards)}
{chain("phrase", "@WORD", phrases)}
  {redaction if redact else ""}
}} calt;
"""
