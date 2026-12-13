"""Pagrindinė bibliotekos logika: leidiniai, skaitytojai, išdavimai, baudos ir ataskaitos."""

import random
from datetime import date, timedelta

from biblioteka import reports
from biblioteka.models import DVD, Book, Item, Loan, Magazine, Member
from biblioteka.policies import MAX_UNPAID_FINES, MEMBER_TYPES, policy_for
from biblioteka.search import SearchCriteria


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
        if member_type not in MEMBER_TYPES:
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

    def _find_loan(self, loan_id):
        for loan in self.loans:
            if loan.loan_id == loan_id:
                return loan
        return None

    def checkout_item(self, member_id, item_id, today=None):
        """Išduoda leidinį skaitytojui. Grąžina (sėkmė, pranešimas)."""
        today = today or date.today()
        member = self.find_member(member_id)
        item = self.find_item(item_id)
        error = self._checkout_error(member, item, today)
        if error:
            return False, error
        loan = self._create_loan(member, item, today)
        return True, f"Išduota iki {loan.due_date.isoformat()} (išdavimo nr. {loan.loan_id})"

    def _checkout_error(self, member, item, today):
        """Grąžina priežastį, kodėl leidinio išduoti negalima, arba None."""
        if member is None:
            return "Skaitytojas nerastas"
        if item is None:
            return "Leidinys nerastas"
        return self._member_error(member, item.item_id, today) or self._item_error(member, item)

    def _member_error(self, member, item_id, today):
        """Tikrina skaitytojo būklę: aktyvumą, skolas, limitą ir esamus išdavimus."""
        if not member.active:
            return "Skaitytojo paskyra neaktyvi"
        if member.fines > MAX_UNPAID_FINES:
            return f"Skaitytojas turi nesumokėtų baudų virš {MAX_UNPAID_FINES} EUR"
        active = self.active_loans_of(member.member_id)
        limit = policy_for(member.member_type).loan_limit
        if len(active) >= limit:
            return f"Pasiektas išduodamų leidinių limitas ({limit})"
        for loan in active:
            if loan.days_overdue(today) > 0:
                return "Skaitytojas turi vėluojančių leidinių"
            if loan.item_id == item_id:
                return "Šis leidinys jau išduotas šiam skaitytojui"
        return None

    @staticmethod
    def _item_error(member, item):
        """Tikrina, ar leidinys laisvas ir ar jį galima išduoti šiam skaitytojui."""
        if not item.is_available():
            return "Leidinio laisvų egzempliorių nėra"
        if item.item_type() == "dvd" and not policy_for(member.member_type).can_borrow_dvd:
            return "Studentams DVD neišduodami"
        return None

    @staticmethod
    def _due_date(member, item, today):
        """Grąžinimo data pagal leidinio terminą ir skaitytojo taisykles."""
        days = policy_for(member.member_type).loan_days(item.loan_days())
        return today + timedelta(days=days)

    def _create_loan(self, member, item, today):
        """Sukuria išdavimą, sumažina laisvų egzempliorių skaičių ir išsaugo."""
        loan_id = "L" + str(len(self.loans) + 1)
        loan = Loan(loan_id, item.item_id, member.member_id, today,
                    self._due_date(member, item, today))
        self.loans.append(loan)
        item.available -= 1
        self.log.append("Išduota " + item.item_id + " skaitytojui " + member.member_id)
        self.save()
        return loan

    def calculate_fine(self, loan, today=None):
        """Apskaičiuoja baudą už vėluojantį leidinį."""
        days = loan.days_overdue(today)
        if days == 0:
            return 0.0
        member = self.find_member(loan.member_id)
        item = self.find_item(loan.item_id)
        fine = policy_for(member.member_type).fine(days, item.fine_rate())
        return round(min(fine, item.max_fine()), 2)

    def return_item(self, loan_id, today=None):
        """Grąžina leidinį ir priskaičiuoja baudą, jei vėluota."""
        today = today or date.today()
        loan = self._find_loan(loan_id)
        if loan is None:
            return False, "Išdavimas nerastas"
        if loan.is_returned():
            return False, "Leidinys jau grąžintas"
        loan.return_date = today
        fine = self.calculate_fine(loan, today)
        member = self.find_member(loan.member_id)
        member.fines = round(member.fines + fine, 2)
        self.find_item(loan.item_id).available += 1
        self.log.append("Grąžinta " + loan.item_id)
        self.save()
        if fine > 0:
            return True, "Grąžinta pavėluotai. Bauda: " + str(fine) + " EUR"
        return True, "Grąžinta laiku"

    def renew_loan(self, loan_id, today=None):
        """Pratęsia išdavimo terminą."""
        today = today or date.today()
        loan = self._find_loan(loan_id)
        error = self._renew_error(loan, today)
        if error:
            return False, error
        loan.due_date = loan.due_date + timedelta(days=self.find_item(loan.item_id).loan_days())
        loan.renewals += 1
        self.save()
        return True, "Pratęsta iki " + loan.due_date.isoformat()

    def _renew_error(self, loan, today):
        """Grąžina priežastį, kodėl išdavimo pratęsti negalima, arba None."""
        if loan is None:
            return "Išdavimas nerastas"
        if loan.is_returned():
            return "Grąžinto leidinio pratęsti negalima"
        member = self.find_member(loan.member_id)
        item = self.find_item(loan.item_id)
        policy = policy_for(member.member_type)
        if loan.renewals >= policy.max_renewals:
            return "Pasiektas pratęsimų limitas"
        if loan.days_overdue(today) > 0 and not policy.renew_when_overdue:
            return "Vėluojančio leidinio pratęsti negalima"
        if not item.can_renew():
            return "Žurnalų pratęsti negalima"
        if item.available == 0 and self._others_waiting(item, member, today):
            return "Leidinio laukia kiti skaitytojai"
        return None

    def _others_waiting(self, item, member, today):
        """Ar kitas skaitytojas vėluoja grąžinti tą patį leidinį (t. y. jo laukiama)."""
        return any(other.item_id == item.item_id and not other.is_returned()
                   and other.member_id != member.member_id and other.days_overdue(today) > 0
                   for other in self.loans)

    def pay_fine(self, member_id, amount):
        """Sumažina skaitytojo skolą nurodyta suma (ne daugiau nei skola)."""
        member = self.find_member(member_id)
        if member is None:
            return False, "Skaitytojas nerastas"
        if amount <= 0:
            return False, "Suma turi būti teigiama"
        amount = min(amount, member.fines)
        member.fines = round(member.fines - amount, 2)
        self.save()
        return True, "Sumokėta " + str(amount) + " EUR, liko " + str(member.fines) + " EUR"

    # ------------------------------------------------------------------ paieška

    def search_items(self, query="", **filters):
        """Ieško leidinių pagal frazę ir filtrus (žr. SearchCriteria)."""
        exclude = tuple(filters.pop("exclude", None) or ())
        criteria = SearchCriteria(query, exclude=exclude, **filters)
        return criteria.sort([item for item in self.items if criteria.accepts(item)])

    # ------------------------------------------------------------------ ataskaitos

    def overdue_report(self, today=None):
        """Visų vėluojančių išdavimų ataskaita."""
        return reports.overdue_report(self, today or date.today())

    def member_report(self, member_id, today=None):
        """Vieno skaitytojo aktyvių išdavimų ataskaita."""
        return reports.member_report(self, member_id, today or date.today())

    def statistics(self):
        """Bendra bibliotekos statistika."""
        return reports.statistics(self)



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
