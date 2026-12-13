"""Bendri testų paruošimo įrankiai (fixtures)."""

from datetime import date

import pytest

from biblioteka.library import Library, create_demo_library

START = date(2026, 1, 1)


@pytest.fixture
def library():
    """Biblioteka su pavyzdiniais duomenimis, be failo (duomenys tik atmintyje)."""
    return create_demo_library(Library())


@pytest.fixture
def members(library):
    """Skaitytojų ID pagal tipą: {"regular": "S1234", ...}."""
    return {m.member_type: m.member_id for m in library.members}
