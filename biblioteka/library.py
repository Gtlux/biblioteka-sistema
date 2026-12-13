"""Pagrindinė bibliotekos logika: leidiniai, skaitytojai, išdavimai, baudos ir ataskaitos."""

import random
from datetime import date, timedelta

from biblioteka.models import DVD, Book, Item, Loan, Magazine, Member


class Library:
    """Bibliotekos valdymas. Saugo visus duomenis ir vykdo visas operacijas."""

    def __init__(self, storage=None):
        self.storage = storage
        self.items = []
        self.members = []
        self.loans = []
        self.log = []
        if storage:
            self.items, self.members, self.loans = storage.load()

    def save(self):
        if self.storage:
            self.storage.save(self.items, self.members, self.loans)

    # ------------------------------------------------------------------ leidiniai

    def add_book(self, title, year, author, isbn, copies=1):
        item_id = "B" + str(len([i for i in self.items if i.item_type() == "book"]) + 1)
        book = Book(item_id, title, year, author, isbn, copies)
        self.items.append(book)
        self.log.append("Pridėta knyga " + item_id)
        self.save()
        return book

    def add_magazine(self, title, year, issue, copies=1):
        item_id = "M" + str(len([i for i in self.items if i.item_type() == "magazine"]) + 1)
        magazine = Magazine(item_id, title, year, issue, copies)
        self.items.append(magazine)
        self.log.append("Pridėtas žurnalas " + item_id)
        self.save()
        return magazine

    def add_dvd(self, title, year, duration, copies=1):
        item_id = "D" + str(len([i for i in self.items if i.item_type() == "dvd"]) + 1)
        dvd = DVD(item_id, title, year, duration, copies)
        self.items.append(dvd)
        self.log.append("Pridėtas DVD " + item_id)
        self.save()
        return dvd

    def find_item(self, item_id):
        for i in self.items:
            if i.item_id == item_id:
                return i
        return None

    # ------------------------------------------------------------------ skaitytojai

    def register_member(self, name, email, member_type="regular"):
        if member_type not in ("regular", "student", "senior", "staff"):
            raise ValueError("Neteisingas skaitytojo tipas: " + member_type)
        if "@" not in email:
            raise ValueError("Neteisingas el. pašto adresas")
        member_id = "S" + str(random.randint(1000, 9999))
        while self.find_member(member_id):
            member_id = "S" + str(random.randint(1000, 9999))
        member = Member(member_id, name, email, member_type)
        self.members.append(member)
        self.log.append("Užregistruotas skaitytojas " + member_id)
        self.save()
        return member

    def find_member(self, member_id):
        for m in self.members:
            if m.member_id == member_id:
                return m
        return None

    def active_loans_of(self, member_id):
        result = []
        for loan in self.loans:
            if loan.member_id == member_id and not loan.is_returned():
                result.append(loan)
        return result

    # ------------------------------------------------------------------ išdavimas

    def checkout_item(self, member_id, item_id, today=None):
        """Išduoda leidinį skaitytojui. Grąžina (sėkmė, pranešimas)."""
        if today is None:
            today = date.today()
        member = self.find_member(member_id)
        item = self.find_item(item_id)
        if member is None:
            return False, "Skaitytojas nerastas"
        if item is None:
            return False, "Leidinys nerastas"
        if not member.active:
            return False, "Skaitytojo paskyra neaktyvi"
        if member.fines > 10:
            return False, "Skaitytojas turi nesumokėtų baudų virš 10 EUR"
        active = self.active_loans_of(member_id)
        if member.member_type == "student":
            limit = 5
        elif member.member_type == "senior":
            limit = 4
        elif member.member_type == "staff":
            limit = 10
        else:
            limit = 3
        if len(active) >= limit:
            return False, "Pasiektas išduodamų leidinių limitas (" + str(limit) + ")"
        for loan in active:
            if loan.days_overdue(today) > 0:
                return False, "Skaitytojas turi vėluojančių leidinių"
            if loan.item_id == item_id:
                return False, "Šis leidinys jau išduotas šiam skaitytojui"
        if not item.is_available():
            return False, "Leidinio laisvų egzempliorių nėra"
        if item.item_type() == "dvd" and member.member_type == "student":
            return False, "Studentams DVD neišduodami"
        days = item.loan_days()
        if member.member_type == "staff":
            days = days * 2
        elif member.member_type == "senior":
            days = days + 7
        loan_id = "L" + str(len(self.loans) + 1)
        loan = Loan(loan_id, item_id, member_id, today, today + timedelta(days=days))
        self.loans.append(loan)
        item.available -= 1
        self.log.append("Išduota " + item_id + " skaitytojui " + member_id)
        self.save()
        return True, "Išduota iki " + loan.due_date.isoformat() + " (išdavimo nr. " + loan_id + ")"

    def calculate_fine(self, loan, today=None):
        """Apskaičiuoja baudą už vėluojantį leidinį."""
        member = self.find_member(loan.member_id)
        item = self.find_item(loan.item_id)
        days = loan.days_overdue(today)
        if days == 0:
            return 0.0
        if item.item_type() == "book":
            rate = 0.20
        elif item.item_type() == "magazine":
            rate = 0.10
        elif item.item_type() == "dvd":
            rate = 1.00
        else:
            rate = 0.15
        fine = days * rate
        if member.member_type == "student":
            fine = fine * 0.5
        elif member.member_type == "senior":
            if days <= 3:
                fine = 0.0
            else:
                fine = (days - 3) * rate * 0.5
        elif member.member_type == "staff":
            fine = 0.0
        if days > 30:
            if member.member_type != "staff":
                fine = fine + 5.0
        if item.item_type() == "dvd":
            if fine > 30:
                fine = 30.0
        else:
            if fine > 15:
                fine = 15.0
        return round(fine, 2)

    def return_item(self, loan_id, today=None):
        if today is None:
            today = date.today()
        loan = None
        for l in self.loans:
            if l.loan_id == loan_id:
                loan = l
        if loan is None:
            return False, "Išdavimas nerastas"
        if loan.is_returned():
            return False, "Leidinys jau grąžintas"
        loan.return_date = today
        fine = self.calculate_fine(loan, today)
        member = self.find_member(loan.member_id)
        member.fines = round(member.fines + fine, 2)
        item = self.find_item(loan.item_id)
        item.available += 1
        self.log.append("Grąžinta " + loan.item_id)
        self.save()
        if fine > 0:
            return True, "Grąžinta pavėluotai. Bauda: " + str(fine) + " EUR"
        return True, "Grąžinta laiku"

    def renew_loan(self, loan_id, today=None):
        """Pratęsia išdavimo terminą."""
        if today is None:
            today = date.today()
        loan = None
        for l in self.loans:
            if l.loan_id == loan_id:
                loan = l
        if loan is None:
            return False, "Išdavimas nerastas"
        if loan.is_returned():
            return False, "Grąžinto leidinio pratęsti negalima"
        member = self.find_member(loan.member_id)
        item = self.find_item(loan.item_id)
        if member.member_type == "staff":
            max_renewals = 5
        elif member.member_type == "student" or member.member_type == "senior":
            max_renewals = 2
        else:
            max_renewals = 1
        if loan.renewals >= max_renewals:
            return False, "Pasiektas pratęsimų limitas"
        if loan.days_overdue(today) > 0:
            if member.member_type != "staff":
                return False, "Vėluojančio leidinio pratęsti negalima"
        if item.item_type() == "magazine":
            return False, "Žurnalų pratęsti negalima"
        if item.available == 0:
            for other in self.loans:
                if other.item_id == item.item_id and not other.is_returned():
                    if other.member_id != member.member_id and other.days_overdue(today) > 0:
                        return False, "Leidinio laukia kiti skaitytojai"
        loan.due_date = loan.due_date + timedelta(days=item.loan_days())
        loan.renewals += 1
        self.save()
        return True, "Pratęsta iki " + loan.due_date.isoformat()

    def pay_fine(self, member_id, amount):
        member = self.find_member(member_id)
        if member is None:
            return False, "Skaitytojas nerastas"
        if amount <= 0:
            return False, "Suma turi būti teigiama"
        if amount > member.fines:
            amount = member.fines
        member.fines = round(member.fines - amount, 2)
        self.save()
        return True, "Sumokėta " + str(amount) + " EUR, liko " + str(member.fines) + " EUR"

    # ------------------------------------------------------------------ paieška

    def search_items(self, query="", item_type=None, only_available=False,
                     year_from=None, year_to=None, sort_by="title", exclude=[]):
        """Ieško leidinių pagal pavadinimą, autorių ir kitus filtrus."""
        results = []
        q = query.lower().strip()
        for item in self.items:
            if item.item_id in exclude:
                continue
            if item_type and item.item_type() != item_type:
                continue
            if only_available and not item.is_available():
                continue
            if year_from and item.year < year_from:
                continue
            if year_to and item.year > year_to:
                continue
            if q:
                found = False
                if q in item.title.lower():
                    found = True
                elif isinstance(item, Book):
                    if q in item.author.lower() or q == item.isbn:
                        found = True
                elif isinstance(item, Magazine):
                    if q in str(item.issue).lower():
                        found = True
                if not found:
                    continue
            results.append(item)
        if sort_by == "title":
            results.sort(key=lambda x: x.title)
        elif sort_by == "year":
            results.sort(key=lambda x: x.year, reverse=True)
        elif sort_by == "available":
            results.sort(key=lambda x: x.available, reverse=True)
        return results

    # ------------------------------------------------------------------ ataskaitos

    def overdue_report(self, today=None):
        if today is None:
            today = date.today()
        lines = []
        lines.append("=" * 60)
        lines.append("VĖLUOJANČIŲ LEIDINIŲ ATASKAITA " + today.isoformat())
        lines.append("=" * 60)
        total = 0.0
        for loan in self.loans:
            if not loan.is_returned() and loan.days_overdue(today) > 0:
                member = self.find_member(loan.member_id)
                item = self.find_item(loan.item_id)
                fine = self.calculate_fine(loan, today)
                total += fine
                lines.append(loan.loan_id + ": " + item.title + " | " + member.name + " | vėluoja "
                             + str(loan.days_overdue(today)) + " d. | bauda " + str(fine) + " EUR")
        lines.append("-" * 60)
        lines.append("Iš viso numatomų baudų: " + str(round(total, 2)) + " EUR")
        return "\n".join(lines)

    def member_report(self, member_id, today=None):
        if today is None:
            today = date.today()
        member = self.find_member(member_id)
        if member is None:
            return "Skaitytojas nerastas"
        lines = []
        lines.append("=" * 60)
        lines.append("SKAITYTOJO ATASKAITA: " + member.name + " " + today.isoformat())
        lines.append("=" * 60)
        total = 0.0
        for loan in self.loans:
            if loan.member_id == member_id and not loan.is_returned():
                item = self.find_item(loan.item_id)
                fine = self.calculate_fine(loan, today)
                total += fine
                lines.append(loan.loan_id + ": " + item.title + " | grąžinti iki " + loan.due_date.isoformat()
                             + " | vėluoja " + str(loan.days_overdue(today)) + " d. | bauda " + str(fine) + " EUR")
        lines.append("-" * 60)
        lines.append("Sukauptos baudos: " + str(member.fines) + " EUR")
        lines.append("Numatomos baudos: " + str(round(total, 2)) + " EUR")
        return "\n".join(lines)

    def statistics(self):
        stats = {"items": len(self.items), "members": len(self.members), "active_loans": 0,
                 "books": 0, "magazines": 0, "dvds": 0, "other": 0, "total_fines": 0.0}
        for item in self.items:
            if item.item_type() == "book":
                stats["books"] += 1
            elif item.item_type() == "magazine":
                stats["magazines"] += 1
            elif item.item_type() == "dvd":
                stats["dvds"] += 1
            else:
                stats["other"] += 1
        for loan in self.loans:
            if not loan.is_returned():
                stats["active_loans"] += 1
        for m in self.members:
            stats["total_fines"] += m.fines
        stats["total_fines"] = round(stats["total_fines"], 2)
        return stats


def create_demo_library(library):
    """Užpildo biblioteką pavyzdiniais duomenimis."""
    library.add_book("Altorių šešėly", 1933, "Vincas Mykolaitis-Putinas", "9789986", 2)
    library.add_book("Clean Code", 2008, "Robert C. Martin", "9780132350884", 3)
    library.add_book("Refactoring", 2018, "Martin Fowler", "9780134757599", 1)
    library.add_magazine("Mokslas ir gyvenimas", 2024, "2024/05", 2)
    library.add_dvd("Tadas Blinda. Pradžia", 2011, 105, 1)
    library.items.append(Item("X1", "Žemėlapis: Vilnius", 2020, 1))
    library.register_member("Jonas Jonaitis", "jonas@example.com", "regular")
    library.register_member("Ona Onaitė", "ona@example.com", "student")
    library.register_member("Petras Petraitis", "petras@example.com", "senior")
    library.register_member("Rūta Rūtaitė", "ruta@example.com", "staff")
    library.save()
    return library
