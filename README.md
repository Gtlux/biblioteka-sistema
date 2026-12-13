# Bibliotekos valdymo sistema

Nedidelė objektinė Python konsolinė programa, skirta Programų sistemų kokybės 1 ir 2 namų darbams.
Leidiniai (knygos, žurnalai, DVD), skaitytojai, išdavimas, grąžinimas, pratęsimas, baudos, paieška ir ataskaitos.
Duomenys saugomi JSON faile `data/library.json`.

## Paleidimas

```bash
python main.py                 # Python 3.10+
```

## Kokybės įrankiai

```bash
python -m venv .venv
# Windows: .venv\Scripts\activate    Linux/macOS: source .venv/bin/activate
pip install -r requirements-dev.txt
python tools/run_analysis.py   # visi įrankiai, rezultatai -> rezultatai/
```

Atskiros komandos: `radon cc biblioteka -s -a`, `radon mi biblioteka -s`, `complexipy biblioteka`,
`python tools/oo_metrics.py biblioteka`, `pylint biblioteka main.py`, `ruff check`, `bandit -r biblioteka`,
`python -m pytest`, `coverage run -m pytest && coverage report -m`.

## Struktūra

```
main.py                  paleidimo taškas
biblioteka/models.py     Item, Book, Magazine, DVD, Member, Loan
biblioteka/library.py    Library: pagrindinė logika
biblioteka/policies.py   skaitytojų tipų taisyklės (limitai, terminai, baudos)
biblioteka/reports.py    ataskaitos (ReportFormatter) ir statistika
biblioteka/search.py     paieškos kriterijai (SearchCriteria)
biblioteka/storage.py    JsonStorage: JSON saugojimas
biblioteka/cli.py        konsolinis meniu
tests/                   testai (pytest)
tools/oo_metrics.py      WMC, DIT, NOC, CBO, RFC, LCOM4 skaičiavimas
tools/run_analysis.py    visų analizės įrankių paleidimas
```
