"""Narys 2: paieškos, ataskaitų, statistikos ir saugojimo testai (prieš pertvarkymą)."""

import json
from datetime import timedelta

import pytest

from biblioteka.library import Library
from biblioteka.models import Book, Item, Loan, item_from_dict
from biblioteka.storage import JsonStorage, StorageError
from tests.conftest import START


def ids(items):
    return [i.item_id for i in items]


# ------------------------------------------------------------------ search_items

def test_search_all_sorted_by_title(library):
    assert ids(library.search_items()) == ["B1", "B2", "M1", "B3", "D1", "X1"]


@pytest.mark.parametrize(("query", "expected"), [
    ("clean", ["B2"]),              # pavadinimas
    ("FOWLER", ["B3"]),             # autorius, raidžių dydis nesvarbus
    ("9780132350884", ["B2"]),      # tikslus ISBN
    ("978013", []),                 # ISBN tik pilnas
    ("2024/05", ["M1"]),            # žurnalo numeris
    ("  vilnius ", ["X1"]),         # tarpai nukerpami
    ("nėra tokio", []),
])
def test_search_by_text(library, query, expected):
    assert ids(library.search_items(query)) == expected


def test_search_by_type(library):
    assert ids(library.search_items(item_type="book")) == ["B1", "B2", "B3"]


def test_search_only_available(library, members):
    library.checkout_item(members["regular"], "B3", START)
    assert "B3" not in ids(library.search_items(only_available=True))


def test_search_by_years(library):
    assert ids(library.search_items(year_from=2011, year_to=2020)) == ["B3", "D1", "X1"]


def test_search_sort_by_year(library):
    assert ids(library.search_items(sort_by="year")) == ["M1", "X1", "B3", "D1", "B2", "B1"]


def test_search_sort_by_available(library):
    assert ids(library.search_items(sort_by="available")) == ["B2", "B1", "M1", "B3", "D1", "X1"]


def test_search_unknown_sort_keeps_order(library):
    assert ids(library.search_items(sort_by="kita")) == ["B1", "B2", "B3", "M1", "D1", "X1"]


def test_search_exclude(library):
    assert ids(library.search_items("clean", exclude=["B2"])) == []


def test_search_default_exclude_is_not_shared(library):
    library.search_items()
    assert ids(library.search_items("clean")) == ["B2"]


# ------------------------------------------------------------------ ataskaitos ir statistika

def make_overdue(library, members):
    library.checkout_item(members["regular"], "B1", START)   # L1, iki 01-22
    library.checkout_item(members["student"], "M1", START)   # L2, iki 01-08
    library.checkout_item(members["regular"], "B2", START)   # L3
    library.return_item("L3", START)


def test_overdue_report(library, members):
    make_overdue(library, members)
    report = library.overdue_report(START + timedelta(days=31)).splitlines()
    assert report[1] == "VĖLUOJANČIŲ LEIDINIŲ ATASKAITA 2026-02-01"
    assert report[3] == "L1: Altorių šešėly | Jonas Jonaitis | vėluoja 10 d. | bauda 2.0 EUR"
    assert report[4] == "L2: Mokslas ir gyvenimas | Ona Onaitė | vėluoja 24 d. | bauda 1.2 EUR"
    assert report[-1] == "Iš viso numatomų baudų: 3.2 EUR"
    assert len(report) == 7


def test_overdue_report_empty(library):
    report = library.overdue_report(START).splitlines()
    assert report[-1] == "Iš viso numatomų baudų: 0.0 EUR"
    assert len(report) == 5


def test_member_report(library, members):
    make_overdue(library, members)
    library.find_member(members["regular"]).fines = 1.5
    report = library.member_report(members["regular"], START + timedelta(days=31)).splitlines()
    assert report[1] == "SKAITYTOJO ATASKAITA: Jonas Jonaitis 2026-02-01"
    assert report[3] == "L1: Altorių šešėly | grąžinti iki 2026-01-22 | vėluoja 10 d. | bauda 2.0 EUR"
    assert report[-2:] == ["Sukauptos baudos: 1.5 EUR", "Numatomos baudos: 2.0 EUR"]
    assert len(report) == 7


def test_member_report_unknown(library):
    assert library.member_report("S0000", START) == "Skaitytojas nerastas"


def test_statistics(library, members):
    make_overdue(library, members)
    library.find_member(members["regular"]).fines = 1.25
    library.find_member(members["senior"]).fines = 2.5
    assert library.statistics() == {"items": 6, "members": 4, "active_loans": 2, "books": 3,
                                    "magazines": 1, "dvds": 1, "other": 1, "total_fines": 3.75}


# ------------------------------------------------------------------ skaitytojų registracija

def test_register_member_validation(library):
    with pytest.raises(ValueError, match="tipas"):
        library.register_member("A", "a@a.lt", "vip")
    with pytest.raises(ValueError, match="pašto"):
        library.register_member("A", "be-eta", "regular")


def test_register_member_unique_ids(library):
    new = library.register_member("A", "a@a.lt")
    assert new.member_id.startswith("S") and len({m.member_id for m in library.members}) == 5


# ------------------------------------------------------------------ saugojimas

def test_storage_roundtrip(tmp_path, members, library):
    path = tmp_path / "lib.json"
    library.storage = JsonStorage(str(path))
    library.checkout_item(members["regular"], "B1", START)
    library.return_item("L1", START + timedelta(days=31))
    loaded = Library(JsonStorage(str(path)))
    assert ids(loaded.items) == ids(library.items)
    assert [type(i) for i in loaded.items] == [type(i) for i in library.items]
    assert loaded.find_item("B1").available == 2
    assert loaded.find_member(members["regular"]).fines == 2.0
    assert loaded.loans[0].to_dict() == library.loans[0].to_dict()


def test_storage_missing_file(tmp_path):
    assert JsonStorage(str(tmp_path / "nera.json")).load() == ([], [], [])


def test_storage_corrupted_file_raises(tmp_path):
    # Pakeista 5 etape: anksčiau sugadintas failas tyliai virsdavo tuščia biblioteka.
    path = tmp_path / "blogas.json"
    path.write_text("{bad json", encoding="utf-8")
    with pytest.raises(StorageError):
        JsonStorage(str(path)).load()


def test_storage_saves_lithuanian_letters(tmp_path, library):
    path = tmp_path / "lib.json"
    JsonStorage(str(path)).save(library.items, library.members, library.loans)
    data = json.loads(path.read_text(encoding="utf-8"))
    assert data["items"][0]["title"] == "Altorių šešėly"


# ------------------------------------------------------------------ modeliai

def test_item_from_dict_unknown_type():
    item = item_from_dict({"type": "item", "item_id": "X9", "title": "T", "year": 2000, "copies": 2})
    assert type(item) is Item and item.available == 2


def test_loan_from_dict_without_return_date():
    loan = Loan.from_dict({"loan_id": "L1", "item_id": "B1", "member_id": "S1",
                           "loan_date": "2026-01-01", "due_date": "2026-01-22", "return_date": None})
    assert not loan.is_returned() and loan.renewals == 0


def test_str_representations(library):
    assert str(library.find_item("B3")) == "[B3] Refactoring (2018) - laisva 1/1"
    assert isinstance(library.find_item("B3"), Book)
    assert str(library.members[0]).endswith("(regular), skola 0.00 EUR")
