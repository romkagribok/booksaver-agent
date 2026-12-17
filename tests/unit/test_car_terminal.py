import pytest

from booksaver.domain.car_terminal import depot_relation, terminal_code

AIRPORT = "Milan Malpensa Airport"


@pytest.mark.parametrize(
    ("booked", "offered", "relation"),
    [
        (AIRPORT, "  milan\tmalpensa AIRPORT  ", "exact"),
        ("Milan Centrale", "milan centrale", "exact"),
        (f"{AIRPORT} T2", f"{AIRPORT}  t2", "exact"),
        (AIRPORT, f"{AIRPORT} T2", "terminal"),
        (AIRPORT, f"{AIRPORT} Terminal 2", "terminal"),
        (f"{AIRPORT} T1", f"{AIRPORT} T2", "terminal"),
        (f"{AIRPORT} T2", f"{AIRPORT} Terminal 2", "terminal"),
        (f"{AIRPORT} T2", AIRPORT, "different"),
        (AIRPORT, "Milan Linate Airport T2", "different"),
        (AIRPORT, "Milan Airport T2", "different"),
        (AIRPORT, "Malpensa Airport T2", "different"),
        (AIRPORT, "Milan-Malpensa Airport T2", "different"),
        ("Milan Centrale", "Milan Centrale T2", "different"),
        ("Airport", "Airport T2", "different"),
        (AIRPORT, f"{AIRPORT} T1/T2", "different"),
        (AIRPORT, f"{AIRPORT} Terminal 2 T2", "different"),
        (f"{AIRPORT} Terminals 1 and 2", f"{AIRPORT} T2", "different"),
        (AIRPORT, f"{AIRPORT} T2 Shuttle", "different"),
        ("Milan Shuttle Airport", "Milan Shuttle Airport T2", "different"),
    ],
)
def test_depot_relation(booked: str, offered: str, relation: str) -> None:
    assert depot_relation(booked, offered) == relation


@pytest.mark.parametrize(
    ("name", "code"),
    [
        (f"{AIRPORT} T2", "T2"),
        (f"{AIRPORT} terminal\t12", "T12"),
        (AIRPORT, None),
        ("Milan Centrale Terminal 2", None),
        ("Airport T2", None),
        (f"{AIRPORT} T0", None),
        (f"{AIRPORT} Terminal 02", None),
        (f"{AIRPORT} Terminal 2A", None),
        (f"{AIRPORT} Terminal 2 T2", None),
        (f"{AIRPORT} T1 T2", None),
        ("Milan T1 Malpensa Airport T2", None),
        (f"{AIRPORT} T2 Shuttle", None),
    ],
)
def test_terminal_code(name: str, code: str | None) -> None:
    assert terminal_code(name) == code


@pytest.mark.parametrize("changes", [
    {"supplier": "Other"},
    {"desk": "shuttle"},
    {"desk": "unknown"},
    {"drop_off_name": "Other Airport T2"},
    {"drop_off_name": "Test Airport Shuttle Bus"},
    {"transmission": "manual"},
    {"payment": "pay_at_pickup"},
    {"pick_up_local": (1, 28, 22, 0)},
    {"drop_off_local": (2, 1, 18, 0)},
    {"free_cancellation": False},
    {"unlimited_mileage": False},
    {"inclusions": ()},
])
def test_alternative_relaxes_only_the_terminal(changes):
    from dataclasses import replace

    from booksaver.domain.car_rental import is_terminal_alternative
    from tests.unit.test_car_reservation_facts import booked_facts, matching_offer

    alternative = matching_offer(pick_up_name="Test Airport T2", drop_off_name="Test Airport T2")
    assert is_terminal_alternative(booked_facts(), alternative)
    assert not is_terminal_alternative(booked_facts(), replace(alternative, **changes))
