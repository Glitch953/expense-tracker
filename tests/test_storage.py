import csv

import pytest

from storage import ExpenseStore, format_amount, parse_amount, parse_date


@pytest.fixture
def store(tmp_path):
    s = ExpenseStore(tmp_path / "test.db")
    yield s
    s.close()


def test_amounts_are_exact():
    assert parse_amount("0.1") + parse_amount("0.2") == parse_amount("0.3")
    assert format_amount(parse_amount("1234.5")) == "1,234.500"


@pytest.mark.parametrize("bad", ["", "abc", "0", "-5", "nan", "inf", "1.0001", "1e999"])
def test_bad_amounts(bad):
    with pytest.raises(ValueError):
        parse_amount(bad)


def test_bad_date():
    with pytest.raises(ValueError):
        parse_date("2026-02-30")


def test_add_edit_delete(store):
    i = store.add("2026-12-01", "Food", 2500, "lunch")
    store.update(i, "2026-12-02", "Fun", 3000, "cinema")
    assert store.get(i) == (i, "2026-12-02", "Fun", 3000, "cinema")
    store.delete(i)
    assert store.list() == []


def test_month_filter_and_totals(store):
    store.add("2026-11-30", "Food", 1000)
    store.add("2026-12-01", "Food", 2000)
    store.add("2026-12-05", "Bills", 9000)
    assert store.months() == ["2026-12", "2026-11"]
    assert store.totals_by_category("2026-12") == [("Bills", 9000), ("Food", 2000)]


def test_export(store, tmp_path):
    store.add("2026-12-01", "Food", 2500, "=1+1")
    store.add("2026-12-02", "Food", 1000, "قهوة")
    out = tmp_path / "out.csv"
    store.export_csv(out)
    with open(out, encoding="utf-8-sig", newline="") as f:
        rows = list(csv.reader(f))
    assert rows[1] == ["2026-12-02", "Food", "1.000", "قهوة"]
    assert rows[2][3] == "'=1+1"
