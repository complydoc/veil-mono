"""What people download carries the right version, names and licence."""

import json
import tomllib
from pathlib import Path

import pytest
from fontTools.ttLib import TTFont

ROOT = Path(__file__).resolve().parent.parent
VERSION = tomllib.loads((ROOT / "pyproject.toml").read_text())["project"]["version"]


def test_the_npm_package_has_the_same_version():
    assert json.loads((ROOT / "package.json").read_text())["version"] == VERSION


@pytest.mark.parametrize("variant", ["Highlight", "Redact"])
@pytest.mark.parametrize("suffix", ["ttf", "woff2"])
def test_a_font_names_itself_its_authors_and_its_licence(variant, suffix):
    names = TTFont(ROOT / "fonts" / f"VeilMono-{variant}.{suffix}")["name"]
    assert names.getDebugName(1) == f"Veil Mono {variant}"
    assert names.getDebugName(3).startswith(f"{VERSION};")
    assert "The Geist Project Authors" in names.getDebugName(0)
    assert "The Veil Mono Project Authors" in names.getDebugName(0)
    assert "SIL Open Font License, Version 1.1" in names.getDebugName(13)
