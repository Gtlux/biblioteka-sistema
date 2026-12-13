"""Leidinių paieškos kriterijai."""

from dataclasses import dataclass

SORT_KEYS = {
    "title": (lambda item: item.title, False),
    "year": (lambda item: item.year, True),
    "available": (lambda item: item.available, True),
}


@dataclass(frozen=True)
class SearchCriteria:
    """Visi paieškos filtrai viename objekte."""

    query: str = ""
    item_type: str | None = None
    only_available: bool = False
    year_from: int | None = None
    year_to: int | None = None
    sort_by: str = "title"
    exclude: tuple = ()

    def accepts(self, item):
        """Ar leidinys tenkina visus filtrus ir paieškos frazę."""
        return (item.item_id not in self.exclude
                and self._passes_filters(item)
                and self._matches_query(item))

    def _passes_filters(self, item):
        """Tipo, prieinamumo ir metų filtrai."""
        return not (
            (self.item_type and item.item_type() != self.item_type)
            or (self.only_available and not item.is_available())
            or (self.year_from and item.year < self.year_from)
            or (self.year_to and item.year > self.year_to)
        )

    def _matches_query(self, item):
        """Paieškos frazė; tuščia frazė tinka visiems leidiniams."""
        text = self.query.lower().strip()
        return not text or item.matches(text)

    def sort(self, items):
        """Surikiuoja rezultatus; nežinomas raktas palieka pradinę tvarką."""
        if self.sort_by in SORT_KEYS:
            key, reverse = SORT_KEYS[self.sort_by]
            items.sort(key=key, reverse=reverse)
        return items
