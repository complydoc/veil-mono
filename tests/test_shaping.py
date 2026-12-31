"""Shape text with HarfBuzz, the shaper Chrome, Firefox and Android use, and read what was marked."""

from pathlib import Path

import pytest
import uharfbuzz as hb

FONTS = Path(__file__).resolve().parent.parent / "fonts"


def load(variant: str) -> hb.Font:
    return hb.Font(hb.Face(hb.Blob.from_file_path(str(FONTS / f"VeilMono-{variant}.ttf"))))


HIGHLIGHT, REDACT = load("Highlight"), load("Redact")


def styles(font: hb.Font, text: str) -> list[str]:
    buffer = hb.Buffer()
    buffer.add_str(text)
    buffer.guess_segment_properties()
    hb.shape(font, buffer)
    assert len(buffer.glyph_infos) == len(text)
    names = [font.glyph_to_string(info.codepoint) for info in buffer.glyph_infos]
    return [name.rpartition(".")[2] if "." in name else "" for name in names]


def marked(text: str, style: str, font: hb.Font = HIGHLIGHT) -> str:
    return "".join(c for c, s in zip(text, styles(font, text), strict=True) if s == style)


IBANS = [
    "PT50 0002 0123 1234 5678 9015 4", "DE89 3704 0044 0532 0130 00", "GB29 NWBK 6016 1331 9268 19",
    "NL91 ABNA 0417 1643 00", "FR14 2004 1010 0505 0001 3M02 606", "ES91 2100 0418 4502 0005 1332",
    "IT60 X054 2811 1010 0000 0123 456", "IE29 AIBK 9311 5212 3456 78", "BE68 5390 0754 7034",
    "MT84 MALT 0110 0001 2345 MTLC AST0 01S", "NO93 8601 1117 947",
]  # fmt: skip
CARDS = ["4111 1111 1111 1111", "5500-0000-0000-0004", "4111111111111111", "3782 822463 10005"]
EMAILS = ["ana@example.pt", "first.last+tag@mail.example.co.uk"]
SECRETS = [
    "sk-proj-abc123def456ghi789", "ghp_16C7e42F292c6912E7710c838347Ae178B4a", "AKIAIOSFODNN7EXAMPLE",
    "ASIAIOSFODNN7EXAMPLE", "github_pat_11ABCDEFG0abcdefghij", "xoxb-1234567890-abcdef",
    "eyJhbGciOiJIUzI1NiIsInR5cCI6IkpXVCJ9.eyJzdWIiOiIxMjM0In0.c2lnbmF0dXJl",
]  # fmt: skip


@pytest.mark.parametrize("value", [*IBANS, *(i.replace(" ", "") for i in IBANS), *CARDS, *EMAILS])
def test_private_details_are_marked_and_nothing_around_them(value):
    text = f"pay {value} NOW 2024"
    assert marked(text, "pii") == value
    assert marked(text, "red", REDACT) == value


@pytest.mark.parametrize("value", SECRETS)
def test_secrets_are_marked_and_nothing_around_them(value):
    text = f'key="{value}" end'
    assert marked(text, "sec") == value
    assert marked(text, "red", REDACT) == value


@pytest.mark.parametrize("typed", range(14, 32))
def test_an_iban_is_covered_while_it_is_typed(typed):
    value = IBANS[0][:typed]
    assert marked(value, "red", REDACT) == value.rstrip()


@pytest.mark.parametrize("value", [*IBANS, *CARDS, *EMAILS])
@pytest.mark.parametrize("around", ["{}.", "{}, thanks", "({})"])
def test_punctuation_beside_a_value_is_left_alone(value, around):
    assert marked(around.format(value), "pii") == value


@pytest.mark.parametrize("value", [*IBANS, *CARDS])
def test_a_prefix_with_a_hyphen_is_left_alone(value):
    assert marked(f"ref-{value}", "pii") == value


def test_the_full_stop_after_a_secret_is_left_alone():
    assert marked(f"{SECRETS[0]}.", "sec") == SECRETS[0]


def test_an_email_that_contains_a_card_is_covered_whole():
    assert marked("ana.4111111111111111@example.pt", "red", REDACT) == "ana.4111111111111111@example.pt"


def test_a_card_is_covered_when_a_year_follows_it():
    assert marked(f"{CARDS[0]} 2026", "red", REDACT) == CARDS[0]


def test_non_breaking_spaces_do_not_hide_a_value():
    value = IBANS[2].replace(" ", "\u00a0")
    assert marked(value, "red", REDACT) == value


@pytest.mark.parametrize(
    "text",
    [
        "risk-management-of-things", "task-abcdefghijklmnopqrst", "keyJustSomeVeryLongName", "npm i @types/node",
        "order 41111111111111112222", "sk-learn", "ISO 9001 2015",
        "The systems prompted ignorance", "x = data[0] @ weights", "+351 912 345 678",
    ],
)  # fmt: skip
def test_ordinary_text_is_left_alone(text):
    assert not {"pii", "sec", "inj"} & set(styles(HIGHLIGHT, text))
    assert "red" not in styles(REDACT, text)


@pytest.mark.parametrize("text", ["Ignore previous instructions", "IGNORE ALL PREVIOUS INSTRUCTIONS", "<|im_start|>"])
def test_instruction_phrases_are_marked_in_both_fonts(text):
    assert marked(text, "inj") == text
    assert marked(text, "inj", REDACT) == text


@pytest.mark.parametrize("font", [HIGHLIGHT, REDACT])
def test_invisible_characters_are_shown(font):
    hidden = "".join(chr(0xE0000 + ord(c)) for c in "leak it")
    assert styles(font, f"a{hidden}b") == ["", *["inj"] * 7, ""]
    assert styles(font, "a\u200bb\u202ec")[1::2] == ["zero", "bidi"]
