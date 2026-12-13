"""Konsolinė vartotojo sąsaja."""

from datetime import date

from biblioteka.library import Library, create_demo_library
from biblioteka.storage import JsonStorage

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
    value = input(prompt).strip()
    if value == "" and default is not None:
        return default
    return value


def ask_int(prompt, default=None):
    value = ask(prompt, default)
    try:
        return int(value)
    except Exception:
        return None


def ask_date(prompt):
    value = ask(prompt + " (YYYY-MM-DD, tuščia = šiandien): ", "")
    if value == "":
        return date.today()
    try:
        return date.fromisoformat(value)
    except ValueError:
        print("Neteisinga data, naudojama šiandienos data")
        return date.today()


def add_item_dialog(library):
    kind = ask("Tipas (book/magazine/dvd): ")
    title = ask("Pavadinimas: ")
    year = ask_int("Metai: ")
    copies = ask_int("Egzempliorių skaičius [1]: ", "1")
    if not title or year == None or copies == None:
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
    query = ask("Paieškos frazė (tuščia = visi): ", "")
    item_type = ask("Tipas (book/magazine/dvd, tuščia = visi): ", "") or None
    only_available = ask("Tik laisvi? (t/n) [n]: ", "n").lower() == "t"
    sort_by = ask("Rikiuoti pagal (title/year/available) [title]: ", "title")
    results = library.search_items(query, item_type, only_available, sort_by=sort_by)
    if not results:
        print("Nieko nerasta")
    for item in results:
        print(item)


def run(data_file="data/library.json"):
    library = Library(JsonStorage(data_file))
    if not library.items:
        print("Duomenų failas tuščias, įkeliami pavyzdiniai duomenys")
        create_demo_library(library)
    while True:
        print(MENU)
        choice = ask("Pasirinkimas: ")
        if choice == "1":
            for item in library.items:
                print(item)
        elif choice == "2":
            search_dialog(library)
        elif choice == "3":
            add_item_dialog(library)
        elif choice == "4":
            for m in library.members:
                print(m)
        elif choice == "5":
            name = ask("Vardas, pavardė: ")
            email = ask("El. paštas: ")
            member_type = ask("Tipas (regular/student/senior/staff) [regular]: ", "regular")
            try:
                member = library.register_member(name, email, member_type)
                print("Užregistruota:", member)
            except ValueError as e:
                print("Klaida:", e)
        elif choice == "6":
            member_id = ask("Skaitytojo ID: ")
            item_id = ask("Leidinio ID: ")
            today = ask_date("Išdavimo data")
            ok, msg = library.checkout_item(member_id, item_id, today)
            print(("OK: " if ok else "KLAIDA: ") + msg)
        elif choice == "7":
            for loan in library.loans:
                if not loan.is_returned():
                    print(loan.loan_id, loan.item_id, loan.member_id, "iki", loan.due_date)
            loan_id = ask("Išdavimo ID: ")
            today = ask_date("Grąžinimo data")
            ok, msg = library.return_item(loan_id, today)
            print(("OK: " if ok else "KLAIDA: ") + msg)
        elif choice == "8":
            loan_id = ask("Išdavimo ID: ")
            today = ask_date("Pratęsimo data")
            ok, msg = library.renew_loan(loan_id, today)
            print(("OK: " if ok else "KLAIDA: ") + msg)
        elif choice == "9":
            member_id = ask("Skaitytojo ID: ")
            try:
                amount = float(ask("Suma: "))
            except ValueError:
                print("Neteisinga suma")
                continue
            ok, msg = library.pay_fine(member_id, amount)
            print(("OK: " if ok else "KLAIDA: ") + msg)
        elif choice == "10":
            print(library.overdue_report(ask_date("Ataskaitos data")))
        elif choice == "11":
            member_id = ask("Skaitytojo ID: ")
            print(library.member_report(member_id, ask_date("Ataskaitos data")))
        elif choice == "12":
            for key, value in library.statistics().items():
                print(f"{key:>15}: {value}")
        elif choice == "0":
            print("Viso gero!")
            break
        else:
            print("Neteisingas pasirinkimas")
