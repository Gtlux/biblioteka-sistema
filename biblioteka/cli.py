"""Konsolinė vartotojo sąsaja."""

from datetime import date

from biblioteka.library import Library, create_demo_library
from biblioteka.storage import JsonStorage, StorageError

MENU = """
========== BIBLIOTEKOS VALDYMO SISTEMA ==========
 1. Rodyti visus leidinius
 2. Ieškoti leidinių
 3. Pridėti leidinį
 4. Rodyti skaitytojus
 5. Registruoti skaitytoją
 6. Išduoti leidinį
 7. Grąžinti leidinį
 8. Pratęsti išdavimą
 9. Sumokėti baudą
10. Vėluojančių leidinių ataskaita
11. Skaitytojo ataskaita
12. Statistika
 0. Išeiti
"""


def ask(prompt, default=None):
    """Paklausia vartotojo; tuščias atsakymas grąžina numatytąją reikšmę."""
    value = input(prompt).strip()
    if value == "" and default is not None:
        return default
    return value


def ask_int(prompt, default=None):
    """Paklausia sveikojo skaičiaus; neteisingai įvedus grąžina None."""
    value = ask(prompt, default)
    try:
        return int(value)
    except (TypeError, ValueError):
        return None


def ask_date(prompt):
    """Paklausia datos; tuščia arba neteisinga reiškia šiandieną."""
    value = ask(prompt + " (YYYY-MM-DD, tuščia = šiandien): ", "")
    if value == "":
        return date.today()
    try:
        return date.fromisoformat(value)
    except ValueError:
        print("Neteisinga data, naudojama šiandienos data")
        return date.today()


def add_item_dialog(library):
    """Prideda knygą, žurnalą arba DVD."""
    kind = ask("Tipas (book/magazine/dvd): ")
    title = ask("Pavadinimas: ")
    year = ask_int("Metai: ")
    copies = ask_int("Egzempliorių skaičius [1]: ", "1")
    if not title or year is None or copies is None:
        print("Neteisingi duomenys")
        return
    if kind == "book":
        author = ask("Autorius: ")
        isbn = ask("ISBN: ")
        item = library.add_book(title, year, author, isbn, copies)
    elif kind == "magazine":
        issue = ask("Numeris: ")
        item = library.add_magazine(title, year, issue, copies)
    elif kind == "dvd":
        duration = ask_int("Trukmė (min.): ")
        item = library.add_dvd(title, year, duration, copies)
    else:
        print("Nežinomas tipas")
        return
    print("Pridėta:", item)


def search_dialog(library):
    """Paieškos dialogas."""
    query = ask("Paieškos frazė (tuščia = visi): ", "")
    item_type = ask("Tipas (book/magazine/dvd, tuščia = visi): ", "") or None
    only_available = ask("Tik laisvi? (t/n) [n]: ", "n").lower() == "t"
    sort_by = ask("Rikiuoti pagal (title/year/available) [title]: ", "title")
    results = library.search_items(query, item_type=item_type, only_available=only_available,
                                   sort_by=sort_by)
    if not results:
        print("Nieko nerasta")
    for item in results:
        print(item)


def print_result(result):
    """Atspausdina operacijos rezultatą (ok, pranešimas)."""
    ok, msg = result
    print(("OK: " if ok else "KLAIDA: ") + msg)


def show_items(library):
    """Parodo visus leidinius."""
    for item in library.items:
        print(item)


def show_members(library):
    """Parodo visus skaitytojus."""
    for member in library.members:
        print(member)


def register_dialog(library):
    """Registruoja naują skaitytoją."""
    name = ask("Vardas, pavardė: ")
    email = ask("El. paštas: ")
    member_type = ask("Tipas (regular/student/senior/staff) [regular]: ", "regular")
    try:
        member = library.register_member(name, email, member_type)
        print("Užregistruota:", member)
    except ValueError as e:
        print("Klaida:", e)


def checkout_dialog(library):
    """Išduoda leidinį."""
    member_id = ask("Skaitytojo ID: ")
    item_id = ask("Leidinio ID: ")
    print_result(library.checkout_item(member_id, item_id, ask_date("Išdavimo data")))


def return_dialog(library):
    """Parodo aktyvius išdavimus ir grąžina leidinį."""
    for loan in library.loans:
        if not loan.is_returned():
            print(loan.loan_id, loan.item_id, loan.member_id, "iki", loan.due_date)
    loan_id = ask("Išdavimo ID: ")
    print_result(library.return_item(loan_id, ask_date("Grąžinimo data")))


def renew_dialog(library):
    """Pratęsia išdavimą."""
    loan_id = ask("Išdavimo ID: ")
    print_result(library.renew_loan(loan_id, ask_date("Pratęsimo data")))


def pay_dialog(library):
    """Priima baudos mokėjimą."""
    member_id = ask("Skaitytojo ID: ")
    try:
        amount = float(ask("Suma: "))
    except ValueError:
        print("Neteisinga suma")
        return
    print_result(library.pay_fine(member_id, amount))


def overdue_dialog(library):
    """Parodo vėluojančių leidinių ataskaitą."""
    print(library.overdue_report(ask_date("Ataskaitos data")))


def member_report_dialog(library):
    """Parodo skaitytojo ataskaitą."""
    member_id = ask("Skaitytojo ID: ")
    print(library.member_report(member_id, ask_date("Ataskaitos data")))


def statistics_dialog(library):
    """Parodo statistiką."""
    for key, value in library.statistics().items():
        print(f"{key:>15}: {value}")


ACTIONS = {
    "1": show_items,
    "2": search_dialog,
    "3": add_item_dialog,
    "4": show_members,
    "5": register_dialog,
    "6": checkout_dialog,
    "7": return_dialog,
    "8": renew_dialog,
    "9": pay_dialog,
    "10": overdue_dialog,
    "11": member_report_dialog,
    "12": statistics_dialog,
}


def run(data_file="data/library.json"):
    """Paleidžia meniu ciklą, kol vartotojas pasirenka 0."""
    try:
        library = Library(JsonStorage(data_file))
    except StorageError as e:
        print("Klaida:", e)
        print("Programa sustabdyta, kad nebūtų perrašyti esami duomenys.")
        return
    if not library.items:
        print("Duomenų failas tuščias, įkeliami pavyzdiniai duomenys")
        create_demo_library(library)
    while True:
        print(MENU)
        choice = ask("Pasirinkimas: ")
        if choice == "0":
            print("Viso gero!")
            break
        action = ACTIONS.get(choice)
        if action is None:
            print("Neteisingas pasirinkimas")
        else:
            action(library)
