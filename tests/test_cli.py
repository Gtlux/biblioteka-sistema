"""Narys 2: konsolinio meniu testai. Vartotojo įvestis imituojama per monkeypatch."""

import pytest

from biblioteka import cli
from biblioteka.library import Library, create_demo_library
from biblioteka.storage import JsonStorage


@pytest.fixture
def data_file(tmp_path):
    """Duomenų failas su pavyzdiniais duomenimis; grąžina (kelias, skaitytojų ID pagal tipą)."""
    path = str(tmp_path / "lib.json")
    lib = create_demo_library(Library(JsonStorage(path)))
    return path, {m.member_type: m.member_id for m in lib.members}


def run_with(monkeypatch, capsys, path, answers):
    answers = iter(answers)
    monkeypatch.setattr("builtins.input", lambda prompt="": next(answers))
    cli.run(path)
    return capsys.readouterr().out


def test_empty_file_loads_demo(monkeypatch, capsys, tmp_path):
    out = run_with(monkeypatch, capsys, str(tmp_path / "naujas.json"), ["1", "0"])
    assert "Duomenų failas tuščias, įkeliami pavyzdiniai duomenys" in out
    assert "[B1] Altorių šešėly (1933) - laisva 2/2" in out
    assert out.rstrip().endswith("Viso gero!")


def test_corrupted_file_is_not_overwritten(monkeypatch, capsys, tmp_path):
    path = tmp_path / "blogas.json"
    path.write_text("{bad json", encoding="utf-8")
    out = run_with(monkeypatch, capsys, str(path), [])
    assert "Nepavyko nuskaityti duomenų failo" in out
    assert "Programa sustabdyta" in out
    assert path.read_text(encoding="utf-8") == "{bad json"


def test_checkout_return_renew_pay(monkeypatch, capsys, data_file):
    path, m = data_file
    out = run_with(monkeypatch, capsys, path, [
        "6", m["regular"], "B2", "2026-01-01",          # išduoti
        "8", "L1", "2026-01-02",                         # pratęsti
        "7", "L1", "2026-03-01",                         # grąžinti pavėluotai
        "9", m["regular"], "abc",                        # neteisinga suma
        "9", m["regular"], "1",                          # sumokėti
        "0",
    ])
    assert "OK: Išduota iki 2026-01-22 (išdavimo nr. L1)" in out
    assert "OK: Pratęsta iki 2026-02-12" in out
    assert "L1 B2 " in out and "iki 2026-02-12" in out
    assert "OK: Grąžinta pavėluotai. Bauda: 3.4 EUR" in out
    assert "Neteisinga suma" in out
    assert "OK: Sumokėta 1.0 EUR, liko 2.4 EUR" in out


def test_errors_are_shown(monkeypatch, capsys, data_file):
    path, m = data_file
    out = run_with(monkeypatch, capsys, path, [
        "6", "S0000", "B1", "",
        "7", "L9", "2026-01-01",
        "8", "L9", "blogai",
        "0",
    ])
    assert "KLAIDA: Skaitytojas nerastas" in out
    assert "KLAIDA: Išdavimas nerastas" in out
    assert "Neteisinga data, naudojama šiandienos data" in out


def test_add_items(monkeypatch, capsys, data_file):
    path, _ = data_file
    out = run_with(monkeypatch, capsys, path, [
        "3", "book", "Nauja knyga", "2025", "", "Autorė", "123",
        "3", "magazine", "Žurnalas", "2025", "2", "7",
        "3", "dvd", "Filmas", "2024", "1", "95",
        "3", "cd", "Albumas", "2024", "1",
        "3", "book", "", "metai", "1",
        "0",
    ])
    assert "Pridėta: [B4] Nauja knyga (2025) - laisva 1/1" in out
    assert "Pridėta: [M2] Žurnalas (2025) - laisva 2/2" in out
    assert "Pridėta: [D2] Filmas (2024) - laisva 1/1" in out
    assert "Nežinomas tipas" in out
    assert "Neteisingi duomenys" in out


def test_search(monkeypatch, capsys, data_file):
    path, _ = data_file
    out = run_with(monkeypatch, capsys, path, [
        "2", "fowler", "", "", "",
        "2", "xyz", "book", "t", "year",
        "0",
    ])
    assert "[B3] Refactoring (2018) - laisva 1/1" in out
    assert "Nieko nerasta" in out


def test_members_register_reports_stats(monkeypatch, capsys, data_file):
    path, m = data_file
    out = run_with(monkeypatch, capsys, path, [
        "4",
        "5", "Nauja Skaitytoja", "nauja@example.com", "",
        "5", "Blogas", "be-etos", "student",
        "10", "2026-01-01",
        "11", m["senior"], "2026-01-01",
        "12",
        "99",
        "0",
    ])
    assert "Petras Petraitis" in out
    assert "Užregistruota: [S" in out and "Nauja Skaitytoja" in out
    assert "Klaida: Neteisingas el. pašto adresas" in out
    assert "VĖLUOJANČIŲ LEIDINIŲ ATASKAITA 2026-01-01" in out
    assert "SKAITYTOJO ATASKAITA: Petras Petraitis 2026-01-01" in out
    assert "members: 5" in out
    assert "Neteisingas pasirinkimas" in out
