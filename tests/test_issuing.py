"""Narys 1: išdavimo, grąžinimo, pratęsimo ir baudų testai.

Testai užfiksuoja dabartinę elgseną prieš pertvarkymą (characterization tests).
"""

from datetime import timedelta

import pytest

from biblioteka.models import Loan
from tests.conftest import START


def add_books(library, count):
    return [library.add_book(f"Knyga {i}", 2020, "Autorius", f"ISBN{i}").item_id for i in range(count)]


# ------------------------------------------------------------------ checkout_item

def test_checkout_unknown_member(library):
    assert library.checkout_item("S0000", "B1", START) == (False, "Skaitytojas nerastas")


def test_checkout_unknown_item(library, members):
    assert library.checkout_item(members["regular"], "B99", START) == (False, "Leidinys nerastas")


def test_checkout_inactive_member(library, members):
    library.find_member(members["regular"]).active = False
    assert library.checkout_item(members["regular"], "B1", START) == (False, "Skaitytojo paskyra neaktyvi")


def test_checkout_blocked_by_fines(library, members):
    library.find_member(members["regular"]).fines = 10.5
    ok, msg = library.checkout_item(members["regular"], "B1", START)
    assert not ok and "baudų" in msg


def test_checkout_allowed_with_fines_exactly_10(library, members):
    library.find_member(members["regular"]).fines = 10
    ok, _ = library.checkout_item(members["regular"], "B1", START)
    assert ok


@pytest.mark.parametrize(("member_type", "limit"), [("regular", 3), ("student", 5), ("senior", 4), ("staff", 10)])
def test_checkout_limit_by_member_type(library, members, member_type, limit):
    member_id = members[member_type]
    for item_id in add_books(library, limit):
        assert library.checkout_item(member_id, item_id, START)[0]
    extra = add_books(library, 1)[0]
    assert library.checkout_item(member_id, extra, START) == (
        False, f"Pasiektas išduodamų leidinių limitas ({limit})")


def test_checkout_blocked_by_overdue_loan(library, members):
    library.checkout_item(members["regular"], "B1", START)
    ok, msg = library.checkout_item(members["regular"], "B2", START + timedelta(days=30))
    assert (ok, msg) == (False, "Skaitytojas turi vėluojančių leidinių")


def test_checkout_same_item_twice(library, members):
    library.checkout_item(members["regular"], "B1", START)
    assert library.checkout_item(members["regular"], "B1", START) == (
        False, "Šis leidinys jau išduotas šiam skaitytojui")


def test_checkout_no_free_copies(library, members):
    library.checkout_item(members["regular"], "B3", START)
    assert library.checkout_item(members["senior"], "B3", START) == (
        False, "Leidinio laisvų egzempliorių nėra")


def test_checkout_dvd_not_for_students(library, members):
    assert library.checkout_item(members["student"], "D1", START) == (False, "Studentams DVD neišduodami")


@pytest.mark.parametrize(("member_type", "item_id", "days"), [
    ("regular", "B1", 21), ("regular", "M1", 7), ("regular", "D1", 5), ("regular", "X1", 14),
    ("student", "B1", 21), ("senior", "B1", 28), ("staff", "B1", 42), ("staff", "D1", 10),
])
def test_checkout_due_date(library, members, member_type, item_id, days):
    ok, msg = library.checkout_item(members[member_type], item_id, START)
    loan = library.loans[-1]
    assert ok
    assert loan.due_date == START + timedelta(days=days)
    assert msg == f"Išduota iki {loan.due_date.isoformat()} (išdavimo nr. L1)"


def test_checkout_decreases_available(library, members):
    before = library.find_item("B2").available
    library.checkout_item(members["regular"], "B2", START)
    assert library.find_item("B2").available == before - 1


# ------------------------------------------------------------------ calculate_fine

@pytest.mark.parametrize(("item_id", "member_type", "days", "fine"), [
    ("B1", "regular", 0, 0.0),
    ("B1", "regular", 10, 2.0),
    ("B1", "regular", 31, 11.2),     # +5 EUR už ilgą vėlavimą
    ("B1", "regular", 100, 15.0),    # maksimali bauda
    ("M1", "regular", 10, 1.0),
    ("X1", "regular", 10, 1.5),
    ("D1", "regular", 10, 10.0),
    ("D1", "regular", 31, 30.0),     # DVD maksimali bauda
    ("B1", "student", 10, 1.0),
    ("X1", "student", 3, 0.22),
    ("M1", "student", 100, 10.0),
    ("B1", "senior", 3, 0.0),        # pirmos 3 d. nemokamai
    ("B1", "senior", 10, 0.7),
    ("X1", "senior", 10, 0.53),
    ("D1", "senior", 31, 19.0),
    ("B1", "staff", 100, 0.0),
    ("D1", "staff", 31, 0.0),
])
def test_calculate_fine(library, members, item_id, member_type, days, fine):
    loan = Loan("T", item_id, members[member_type], START, START, START + timedelta(days=days))
    assert library.calculate_fine(loan) == fine


def test_calculate_fine_for_active_loan_uses_today(library, members):
    loan = Loan("T", "B1", members["regular"], START, START)
    assert library.calculate_fine(loan, START + timedelta(days=5)) == 1.0


# ------------------------------------------------------------------ return_item

def test_return_unknown_loan(library):
    assert library.return_item("L99", START) == (False, "Išdavimas nerastas")


def test_return_on_time(library, members):
    library.checkout_item(members["regular"], "B2", START)
    assert library.return_item("L1", START + timedelta(days=3)) == (True, "Grąžinta laiku")
    assert library.find_item("B2").available == 3


def test_return_late_adds_fine(library, members):
    library.checkout_item(members["regular"], "B2", START)
    ok, msg = library.return_item("L1", START + timedelta(days=31))
    assert (ok, msg) == (True, "Grąžinta pavėluotai. Bauda: 2.0 EUR")
    assert library.find_member(members["regular"]).fines == 2.0


def test_return_twice(library, members):
    library.checkout_item(members["regular"], "B2", START)
    library.return_item("L1", START)
    assert library.return_item("L1", START) == (False, "Leidinys jau grąžintas")


# ------------------------------------------------------------------ renew_loan

def test_renew_unknown_loan(library):
    assert library.renew_loan("L99", START) == (False, "Išdavimas nerastas")


def test_renew_returned_loan(library, members):
    library.checkout_item(members["regular"], "B1", START)
    library.return_item("L1", START)
    assert library.renew_loan("L1", START) == (False, "Grąžinto leidinio pratęsti negalima")


def test_renew_extends_due_date(library, members):
    library.checkout_item(members["regular"], "B1", START)
    assert library.renew_loan("L1", START) == (True, "Pratęsta iki 2026-02-12")
    assert library.loans[0].renewals == 1


@pytest.mark.parametrize(("member_type", "max_renewals"), [("regular", 1), ("student", 2), ("senior", 2), ("staff", 5)])
def test_renew_limit_by_member_type(library, members, member_type, max_renewals):
    library.checkout_item(members[member_type], "B1", START)
    for _ in range(max_renewals):
        assert library.renew_loan("L1", START)[0]
    assert library.renew_loan("L1", START) == (False, "Pasiektas pratęsimų limitas")


def test_renew_overdue_rejected(library, members):
    library.checkout_item(members["regular"], "B1", START)
    assert library.renew_loan("L1", START + timedelta(days=30)) == (
        False, "Vėluojančio leidinio pratęsti negalima")


def test_renew_overdue_allowed_for_staff(library, members):
    library.checkout_item(members["staff"], "B1", START)
    ok, _ = library.renew_loan("L1", START + timedelta(days=60))
    assert ok


def test_renew_magazine_rejected(library, members):
    library.checkout_item(members["regular"], "M1", START)
    assert library.renew_loan("L1", START) == (False, "Žurnalų pratęsti negalima")


def test_renew_rejected_when_others_wait(library, members):
    library.checkout_item(members["regular"], "B3", START)       # L1, vienintelis egzempliorius
    library.find_item("B3").available = 0
    library.loans.append(Loan("L2", "B3", members["senior"], START, START))  # kitas vėluojantis
    assert library.renew_loan("L1", START + timedelta(days=5)) == (False, "Leidinio laukia kiti skaitytojai")


def test_renew_allowed_when_no_copies_but_nobody_overdue(library, members):
    library.checkout_item(members["regular"], "B3", START)
    ok, _ = library.renew_loan("L1", START + timedelta(days=5))
    assert ok


# ------------------------------------------------------------------ pay_fine

def test_pay_fine_unknown_member(library):
    assert library.pay_fine("S0000", 5) == (False, "Skaitytojas nerastas")


def test_pay_fine_not_positive(library, members):
    assert library.pay_fine(members["regular"], 0) == (False, "Suma turi būti teigiama")


def test_pay_fine_partial_and_overpay(library, members):
    library.find_member(members["regular"]).fines = 5.0
    assert library.pay_fine(members["regular"], 2) == (True, "Sumokėta 2 EUR, liko 3.0 EUR")
    assert library.pay_fine(members["regular"], 10) == (True, "Sumokėta 3.0 EUR, liko 0.0 EUR")
