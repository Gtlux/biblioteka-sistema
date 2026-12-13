"""Duomenų saugojimas JSON faile."""

import json
import os

from biblioteka.models import Loan, Member, item_from_dict


class StorageError(Exception):
    """Duomenų failo nepavyko nuskaityti (pvz. jis sugadintas)."""


class JsonStorage:
    """Įrašo ir nuskaito bibliotekos duomenis iš JSON failo."""

    def __init__(self, path):
        self.path = path

    def load(self):
        """Grąžina (leidiniai, skaitytojai, išdavimai); jei failo nėra - tušti sąrašai.

        Sugadintas failas nėra perrašomas: iškeliama StorageError.
        """
        if not os.path.exists(self.path):
            return [], [], []
        try:
            with open(self.path, encoding="utf-8") as f:
                raw = json.load(f)
        except (OSError, json.JSONDecodeError) as e:
            raise StorageError(f"Nepavyko nuskaityti duomenų failo {self.path}: {e}") from e
        items = [item_from_dict(d) for d in raw.get("items", [])]
        members = [Member(**d) for d in raw.get("members", [])]
        loans = [Loan.from_dict(d) for d in raw.get("loans", [])]
        return items, members, loans

    def save(self, items, members, loans):
        """Įrašo visus duomenis į JSON failą."""
        data = {
            "items": [i.to_dict() for i in items],
            "members": [m.to_dict() for m in members],
            "loans": [loan.to_dict() for loan in loans],
        }
        with open(self.path, "w", encoding="utf-8") as f:
            json.dump(data, f, indent=2)
