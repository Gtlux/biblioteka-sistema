"""Bibliotekos sistemos duomenų modeliai: leidiniai, skaitytojai ir išdavimai."""

from datetime import date


class Item:
    """Bazinė klasė visiems bibliotekos leidiniams."""

    def __init__(self, item_id, title, year, copies=1):
        self.item_id = item_id
        self.title = title
        self.year = year
        self.copies = copies
        self.available = copies

    def item_type(self):
        return "item"

    def loan_days(self):
        """Standartinis išdavimo terminas dienomis."""
        return 14

    def fine_rate(self):
        """Bauda už vieną vėlavimo dieną (EUR)."""
        return 0.15

    def max_fine(self):
        """Didžiausia galima bauda už vieną išdavimą (EUR)."""
        return 15.0

    def can_renew(self):
        """Ar leidinio išdavimą galima pratęsti."""
        return True

    def is_available(self):
        return self.available > 0

    def matches(self, text):
        """Ar leidinys atitinka paieškos frazę (frazė jau mažosiomis raidėmis)."""
        return text in self.title.lower()

    def to_dict(self):
        return {
            "type": self.item_type(),
            "item_id": self.item_id,
            "title": self.title,
            "year": self.year,
            "copies": self.copies,
            "available": self.available,
        }

    def __str__(self):
        return f"[{self.item_id}] {self.title} ({self.year}) - laisva {self.available}/{self.copies}"


class Book(Item):
    """Knyga su autoriumi ir ISBN."""

    def __init__(self, item_id, title, year, author, isbn, copies=1):
        super().__init__(item_id, title, year, copies)
        self.author = author
        self.isbn = isbn

    def item_type(self):
        return "book"

    def loan_days(self):
        return 21

    def fine_rate(self):
        return 0.20

    def matches(self, text):
        return super().matches(text) or text in self.author.lower() or text == self.isbn

    def to_dict(self):
        data = super().to_dict()
        data["author"] = self.author
        data["isbn"] = self.isbn
        return data


class Magazine(Item):
    """Žurnalas su numeriu."""

    def __init__(self, item_id, title, year, issue, copies=1):
        super().__init__(item_id, title, year, copies)
        self.issue = issue

    def item_type(self):
        return "magazine"

    def loan_days(self):
        return 7

    def fine_rate(self):
        return 0.10

    def can_renew(self):
        return False

    def matches(self, text):
        return super().matches(text) or text in str(self.issue).lower()

    def to_dict(self):
        data = super().to_dict()
        data["issue"] = self.issue
        return data


class DVD(Item):
    """Filmas DVD diske."""

    def __init__(self, item_id, title, year, duration, copies=1):
        super().__init__(item_id, title, year, copies)
        self.duration = duration

    def item_type(self):
        return "dvd"

    def loan_days(self):
        return 5

    def fine_rate(self):
        return 1.00

    def max_fine(self):
        return 30.0

    def to_dict(self):
        data = super().to_dict()
        data["duration"] = self.duration
        return data


class Member:
    """Bibliotekos skaitytojas."""

    def __init__(self, member_id, name, email, member_type="regular", fines=0.0, active=True):
        self.member_id = member_id
        self.name = name
        self.email = email
        self.member_type = member_type  # regular, student, senior, staff
        self.fines = fines
        self.active = active

    def to_dict(self):
        return {
            "member_id": self.member_id,
            "name": self.name,
            "email": self.email,
            "member_type": self.member_type,
            "fines": self.fines,
            "active": self.active,
        }

    def __str__(self):
        return f"[{self.member_id}] {self.name} <{self.email}> ({self.member_type}), skola {self.fines:.2f} EUR"


class Loan:
    """Leidinio išdavimas skaitytojui."""

    def __init__(self, loan_id, item_id, member_id, loan_date, due_date, return_date=None, renewals=0):
        self.loan_id = loan_id
        self.item_id = item_id
        self.member_id = member_id
        self.loan_date = loan_date
        self.due_date = due_date
        self.return_date = return_date
        self.renewals = renewals

    def is_returned(self):
        return self.return_date is not None

    def days_overdue(self, today=None):
        if today is None:
            today = date.today()
        end = self.return_date if self.return_date else today
        delta = (end - self.due_date).days
        if delta > 0:
            return delta
        return 0

    def to_dict(self):
        return {
            "loan_id": self.loan_id,
            "item_id": self.item_id,
            "member_id": self.member_id,
            "loan_date": self.loan_date.isoformat(),
            "due_date": self.due_date.isoformat(),
            "return_date": self.return_date.isoformat() if self.return_date else None,
            "renewals": self.renewals,
        }

    @staticmethod
    def from_dict(data):
        return Loan(
            data["loan_id"],
            data["item_id"],
            data["member_id"],
            date.fromisoformat(data["loan_date"]),
            date.fromisoformat(data["due_date"]),
            date.fromisoformat(data["return_date"]) if data["return_date"] else None,
            data.get("renewals", 0),
        )


def item_from_dict(data):
    """Sukuria tinkamo tipo leidinį iš žodyno."""
    t = data["type"]
    if t == "book":
        item = Book(data["item_id"], data["title"], data["year"], data["author"], data["isbn"], data["copies"])
    elif t == "magazine":
        item = Magazine(data["item_id"], data["title"], data["year"], data["issue"], data["copies"])
    elif t == "dvd":
        item = DVD(data["item_id"], data["title"], data["year"], data["duration"], data["copies"])
    else:
        item = Item(data["item_id"], data["title"], data["year"], data["copies"])
    item.available = data.get("available", item.copies)
    return item
