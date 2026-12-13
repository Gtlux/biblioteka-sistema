"""Skaitytojų tipų taisyklės: limitai, terminai, pratęsimai ir baudų nuolaidos.

Visos taisyklės, kurios priklauso nuo skaitytojo tipo, surašytos vienoje vietoje.
Naujas skaitytojo tipas pridedamas tik į POLICIES žodyną.
"""

from dataclasses import dataclass

MAX_UNPAID_FINES = 10          # EUR, nuo kurios sumos leidiniai neišduodami
LONG_OVERDUE_DAYS = 30         # po tiek dienų pridedama papildoma bauda
LONG_OVERDUE_PENALTY = 5.0     # EUR


@dataclass(frozen=True)
class MemberPolicy:
    """Vieno skaitytojo tipo taisyklės."""

    loan_limit: int
    max_renewals: int
    loan_days_factor: int = 1
    extra_loan_days: int = 0
    fine_free_days: int = 0
    fine_factor: float = 1.0
    long_overdue_penalty: bool = True
    renew_when_overdue: bool = False
    can_borrow_dvd: bool = True

    def loan_days(self, item_days):
        """Išdavimo terminas dienomis pagal leidinio standartinį terminą."""
        return item_days * self.loan_days_factor + self.extra_loan_days

    def fine(self, days_overdue, daily_rate):
        """Bauda prieš maksimalios baudos ribą."""
        if days_overdue <= self.fine_free_days:
            return 0.0
        fine = (days_overdue - self.fine_free_days) * daily_rate * self.fine_factor
        if days_overdue > LONG_OVERDUE_DAYS and self.long_overdue_penalty:
            fine += LONG_OVERDUE_PENALTY
        return fine


POLICIES = {
    "regular": MemberPolicy(loan_limit=3, max_renewals=1),
    "student": MemberPolicy(loan_limit=5, max_renewals=2, fine_factor=0.5, can_borrow_dvd=False),
    "senior": MemberPolicy(loan_limit=4, max_renewals=2, extra_loan_days=7,
                           fine_free_days=3, fine_factor=0.5),
    "staff": MemberPolicy(loan_limit=10, max_renewals=5, loan_days_factor=2, fine_factor=0.0,
                          long_overdue_penalty=False, renew_when_overdue=True),
}

MEMBER_TYPES = tuple(POLICIES)


def policy_for(member_type):
    """Grąžina skaitytojo tipo taisykles; nežinomam tipui taikomos paprasto skaitytojo."""
    return POLICIES.get(member_type, POLICIES["regular"])
