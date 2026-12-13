"""Paprasti patikrinimo testai, kad sistema veikia (išsamūs testai bus rašomi 2 namų darbe)."""

from datetime import date, timedelta

from biblioteka.library import Library, create_demo_library


def make_library():
    return create_demo_library(Library())


def member_of_type(library, member_type):
    return next(m for m in library.members if m.member_type == member_type)


def test_demo_data_loaded():
    stats = make_library().statistics()
    assert stats["items"] == 6
    assert stats["members"] == 4


def test_checkout_and_return_on_time():
    library = make_library()
    member = member_of_type(library, "regular")
    ok, _ = library.checkout_item(member.member_id, "B2", date(2026, 1, 1))
    assert ok
    ok, msg = library.return_item("L1", date(2026, 1, 10))
    assert ok and msg == "Grąžinta laiku"
    assert member.fines == 0


def test_late_return_creates_fine():
    library = make_library()
    member = member_of_type(library, "regular")
    start = date(2026, 1, 1)
    library.checkout_item(member.member_id, "B2", start)
    library.return_item("L1", start + timedelta(days=21 + 10))
    assert member.fines == 2.0  # 10 d. * 0.20 EUR


def test_search_by_author():
    results = make_library().search_items("fowler")
    assert [i.item_id for i in results] == ["B3"]
