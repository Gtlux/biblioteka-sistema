"""Duomenų saugojimas JSON faile."""

import json
import os

from biblioteka.models import Loan, Member, item_from_dict


class JsonStorage:
    """Įrašo ir nuskaito bibliotekos duomenis iš JSON failo."""

    def __init__(self, path):
        self.path = path

    def load(self):
        if not os.path.exists(self.path):
            return [], [], []
        try:
            f = open(self.path)
            raw = json.load(f)
            f.close()
        except:
            print("Klaida skaitant duomenų failą, pradedama tuščia biblioteka")
            return [], [], []
        items = [item_from_dict(d) for d in raw.get("items", [])]
        members = [Member(**d) for d in raw.get("members", [])]
        loans = [Loan.from_dict(d) for d in raw.get("loans", [])]
        return items, members, loans

    def save(self, items, members, loans):
        data = {
            "items": [i.to_dict() for i in items],
            "members": [m.to_dict() for m in members],
            "loans": [l.to_dict() for l in loans],
        }
        with open(self.path, "w") as f:
            json.dump(data, f, indent=2)
