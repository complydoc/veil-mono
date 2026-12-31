"""The detection rules, written as an OpenType `calt` feature.

A rule matches a whole value of known length, or matches a start and then spreads along the token.
A font cannot compute a check digit, so a well-formed fake is marked too.

`docs/how-it-works.md` explains each rule and the order they run in.
"""

from collections.abc import Callable, Iterable
from string import ascii_letters, ascii_lowercase, ascii_uppercase, digits

NBSP = "\u00a0"
STYLED = [chr(c) for c in range(0x20, 0x7F)] + [NBSP]

IBAN_LENGTHS = {
    "AT": 20, "BE": 16, "BG": 22, "CH": 21, "CY": 28, "CZ": 24, "DE": 22, "DK": 18, "EE": 20,
    "ES": 24, "FI": 18, "FR": 27, "GB": 22, "GR": 27, "HR": 21, "HU": 28, "IE": 22, "IS": 26,
    "IT": 27, "LI": 21, "LT": 20, "LU": 20, "LV": 21, "MT": 31, "NL": 18, "NO": 15, "PL": 28,
    "PT": 25, "RO": 24, "SE": 24, "SI": 19, "SK": 24,
}  # fmt: skip

# First digits, and how the digits are grouped: most cards, then American Express.
CARDS = [("23456", [4, 4, 4, 4]), ("3", [4, 6, 5])]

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


def grouped(pattern: list[str], sizes: list[int], between: str) -> list[str]:
    """Split a pattern into groups of the given sizes, with `between` separating them."""
    out: list[str] = []
    at = 0
    for i, size in enumerate(sizes):
        out += ([between] if i else []) + pattern[at : at + size]
        at += size
    return out


def fours(length: int) -> list[int]:
    return [4] * (length // 4) + ([length % 4] if length % 4 else [])


def mark(pattern: list[str], lookup: str, after: str = "") -> str:
    """A rule that applies `lookup` to every glyph of `pattern` when `after` follows it."""
    return "sub " + " ".join(f"{glyph}' lookup {lookup}" for glyph in pattern) + f" {after};"


def unless_longer(pattern: list[str]) -> str:
    """Skip a value that runs on: 17 digits are not a card."""
    return f"ignore sub {pattern[0]}' {' '.join(pattern[1:])} @WORD;"


def chain(name: str, before: str, rules: Iterable[str]) -> str:
    """A lookup whose rules start only where no character of `before` comes first."""
    starts = f"ignore sub {before} @WORD';"
    return f"  lookup {name} {{\n    " + "\n    ".join([starts, *rules]) + f"\n  }} {name};"


class Rules:
    """Writes the feature source for a font whose glyph names `glyph` returns."""

    def __init__(self, glyph: Callable[[str], str]) -> None:
        self.glyph = glyph
        self.space = self.any_of([" ", NBSP])
        self.separator = self.any_of([" ", NBSP, "-"])

    def any_of(self, chars: Iterable[str], suffix: str = "") -> str:
        return "[" + " ".join(self.glyph(c) + suffix for c in chars) + "]"

    def either_case(self, char: str) -> str:
        if char == " ":
            return self.space
        if char.lower() in ascii_lowercase:
            return self.any_of([char.lower(), char.upper()])
        return self.glyph(char)

    def ibans(self) -> list[str]:
        """Whole IBANs, spaced in fours or written together."""
        rules = []
        for country, length in IBAN_LENGTHS.items():
            body = [self.glyph(country[0]), self.glyph(country[1]), "@D", "@D"] + ["@AN"] * (length - 4)
            for pattern in (grouped(body, fours(length), self.space), body):
                rules += [unless_longer(pattern), mark(pattern, "pii")]
        return rules

    def partial_ibans(self) -> list[str]:
        """An IBAN still being typed, or with a wrong length: whole groups, then part of the next."""
        first = self.any_of(sorted({country[0] for country in IBAN_LENGTHS}))
        second = self.any_of(sorted({country[1] for country in IBAN_LENGTHS}))
        start = [first, second, "@D", "@D"]
        rules = []
        for groups in range(8, 1, -1):
            for tail in (3, 2, 1, 0):
                body = start + ["@AN"] * 4 + ["@D"] + ["@AN"] * 3
                body += ["@D"] * (4 * (groups - 2) + tail)
                sizes = [4] * (groups + 1) + ([tail] if tail else [])
                rules.append(mark(grouped(body, sizes, self.space), "pii"))
        rules.append(mark(start + ["@AN"] * 11, "pii"))
        return rules

    def cards(self) -> list[str]:
        rules = []
        for first, sizes in CARDS:
            start = self.any_of(first) if len(first) > 1 else self.glyph(first)
            body = [start] + ["@D"] * (sum(sizes) - 1)
            for pattern in (grouped(body, sizes, self.separator), body):
                rules += [unless_longer(pattern), mark(pattern, "pii")]
        return rules

    def secrets(self) -> list[str]:
        return [
            mark([self.glyph(c) for c in prefix], "sec", " ".join(["@TOKEN"] * following))
            for prefix, following in SECRET_PREFIXES.items()
        ]

    def phrases(self) -> list[str]:
        """Longest first, so a short phrase does not end a longer one early."""
        longest_first = sorted(PHRASES, key=len, reverse=True)
        return [mark([self.either_case(c) for c in phrase], "inj") for phrase in longest_first]

    def without_last_dot(self, name: str, style: str, value: str) -> str:
        """Give the full stop that ends a sentence its plain glyph back."""
        dot = self.glyph(".")
        return f"lookup {name} {{ ignore sub {dot}.{style}' {value}; sub {dot}.{style}' by {dot}; }} {name};"

    def feature(self, shown: dict[str, str], redact: bool) -> str:
        """The whole source. `shown` maps the glyph of each hidden character to the one to draw."""
        any_of, dot_end = self.any_of, self.without_last_dot
        cover = "lookup cover { sub @PII by @RED; } cover;\n  lookup cover_sec { sub @SEC by @RED; } cover_sec;"
        return f"""
languagesystem DFLT dflt;
languagesystem latn dflt;
@D = {any_of(digits)};
@AN = {any_of(ascii_uppercase + digits)};
@WORD = {any_of(ascii_letters + digits)};
@TOKEN = {any_of(TOKEN)};
@TOKEN_DOT = {any_of(TOKEN + ".")};
@TOKEN_DOT_SEC = {any_of(TOKEN + ".", ".sec")};
@AN_PII = {any_of(ascii_uppercase + digits, ".pii")};
@EMAIL = {any_of(EMAIL)};
@EMAIL_AT = {any_of(EMAIL_AT)};
@EMAIL_AT_EML = {any_of(EMAIL_AT, ".eml")};
@EMAIL_EML = {any_of(EMAIL, ".eml")};
@EMAIL_AT_PII = {any_of(EMAIL_AT, ".pii")};
@PLAIN = {any_of(STYLED)};
@PII = {any_of(STYLED, ".pii")};
@SEC = {any_of(STYLED, ".sec")};
@INJ = {any_of(STYLED, ".inj")};
@RED = {any_of(STYLED, ".red")};

lookup pii {{ sub @PLAIN by @PII; }} pii;
lookup eml {{ sub @EMAIL_AT by @EMAIL_AT_EML; }} eml;
lookup sec {{ sub @PLAIN by @SEC; }} sec;
lookup inj {{ sub @PLAIN by @INJ; }} inj;

feature calt {{
  lookup reveal {{
    {" ".join(f"sub {hidden} by {drawn};" for hidden, drawn in shown.items())}
  }} reveal;
{chain("secret", "[@TOKEN]", self.secrets())}
  lookup secret_rest {{ sub @TOKEN_DOT_SEC @TOKEN_DOT' lookup sec; }} secret_rest;
  {dot_end("secret_end", "sec", "@TOKEN_DOT_SEC")}
  lookup email_at {{ sub @EMAIL {self.glyph("@")}' lookup eml @WORD @EMAIL; }} email_at;
  lookup email_after {{ sub @EMAIL_AT_EML @EMAIL' lookup eml; }} email_after;
  lookup email_before {{ rsub @EMAIL' @EMAIL_AT_EML by @EMAIL_EML; }} email_before;
  {dot_end("email_end", "eml", "@EMAIL_EML")}
  lookup email_done {{ sub @EMAIL_AT_EML by @EMAIL_AT_PII; }} email_done;
{chain("iban", "@WORD", self.ibans())}
{chain("iban_partial", "@WORD", self.partial_ibans())}
  lookup iban_rest {{ sub @AN_PII @AN' lookup pii; }} iban_rest;
{chain("card", "@WORD", self.cards())}
{chain("phrase", "@WORD", self.phrases())}
  {cover if redact else ""}
}} calt;
"""
