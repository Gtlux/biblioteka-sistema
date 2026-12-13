"""Bibliotekos ataskaitos ir statistika."""

LINE_WIDTH = 60
TYPE_KEYS = {"book": "books", "magazine": "magazines", "dvd": "dvds"}


def money(value):
    """Suma su valiuta, pvz. „2.0 EUR“."""
    return str(value) + " EUR"


class ReportFormatter:
    """Surenka ataskaitos eilutes: antraštė, įrašai ir suvestinė."""

    def __init__(self, title):
        self.lines = ["=" * LINE_WIDTH, title, "=" * LINE_WIDTH]

    def row(self, *fields):
        """Viena ataskaitos eilutė; laukai atskiriami „ | “."""
        self.lines.append(" | ".join(fields))

    def finish(self, *summary):
        """Prideda skirtuką ir suvestinės eilutes, grąžina visą tekstą."""
        self.lines.append("-" * LINE_WIDTH)
        self.lines.extend(summary)
        return "\n".join(self.lines)


def overdue_report(library, today):
    """Sudaro vėluojančių leidinių ataskaitą."""
    report = ReportFormatter("VĖLUOJANČIŲ LEIDINIŲ ATASKAITA " + today.isoformat())
    total = 0.0
    for loan in library.loans:
        days = loan.days_overdue(today)
        if loan.is_returned() or days <= 0:
            continue
        fine = library.calculate_fine(loan, today)
        total += fine
        report.row(f"{loan.loan_id}: {library.find_item(loan.item_id).title}",
                   library.find_member(loan.member_id).name,
                   f"vėluoja {days} d.", "bauda " + money(fine))
    return report.finish("Iš viso numatomų baudų: " + money(round(total, 2)))


def member_report(library, member_id, today):
    """Sudaro vieno skaitytojo ataskaitą."""
    member = library.find_member(member_id)
    if member is None:
        return "Skaitytojas nerastas"
    report = ReportFormatter("SKAITYTOJO ATASKAITA: " + member.name + " " + today.isoformat())
    total = 0.0
    for loan in library.active_loans_of(member_id):
        fine = library.calculate_fine(loan, today)
        total += fine
        report.row(f"{loan.loan_id}: {library.find_item(loan.item_id).title}",
                   "grąžinti iki " + loan.due_date.isoformat(),
                   f"vėluoja {loan.days_overdue(today)} d.", "bauda " + money(fine))
    return report.finish("Sukauptos baudos: " + money(member.fines),
                         "Numatomos baudos: " + money(round(total, 2)))


def statistics(library):
    """Suskaičiuoja leidinių, skaitytojų, išdavimų ir baudų statistiką."""
    stats = {"items": len(library.items), "members": len(library.members),
             "active_loans": sum(1 for loan in library.loans if not loan.is_returned()),
             "books": 0, "magazines": 0, "dvds": 0, "other": 0,
             "total_fines": round(sum(m.fines for m in library.members), 2)}
    for item in library.items:
        stats[TYPE_KEYS.get(item.item_type(), "other")] += 1
    return stats
