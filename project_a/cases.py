"""Independent fixture oracle: tax at band entry plus incremental tax."""

from decimal import Decimal as D, ROUND_HALF_UP


def expected(x, y, new):
    age = x.get("age", 35)
    first = 500000 if age >= 80 else 300000 if age >= 60 else 250000
    if new:
        t = x["salary"] - 75000
        bands = (
            [
                (300000, 0, 5),
                (700000, 20000, 10),
                (1000000, 50000, 15),
                (1200000, 80000, 20),
                (1500000, 140000, 30),
            ]
            if y == 2024
            else [
                (400000, 0, 5),
                (800000, 20000, 10),
                (1200000, 60000, 15),
                (1600000, 120000, 20),
                (2000000, 200000, 25),
                (2400000, 300000, 30),
            ]
        )
    else:
        t = x["salary"] - 50000 - x.get("allowed", 0)
        a = (500000 - first) // 20
        bands = [(first, 0, 5), (500000, a, 20), (1000000, a + 100000, 30)]
    t = max(0, (t + 5) // 10 * 10)

    def base(v):
        return max([D(0)] + [D(b) + D(v - l) * r / 100 for l, b, r in bands if v >= l])

    if new:
        tax = min(base(t), D(max(0, t - (700000 if y == 2024 else 1200000))))
    else:
        tax = base(t) if t > 500000 else D(0)
    prior = 100
    for limit, factor in [
        (5000000, 110),
        (10000000, 115),
        (20000000, 125),
        (50000000, 137),
    ]:
        if t <= limit or (new and factor == 137):
            break
        tax = min(base(t) * factor / 100, base(limit) * prior / 100 + t - limit)
        prior = factor
    return int((tax * D("0.104")).quantize(D(1), rounding=ROUND_HALF_UP)) * 10


def cases():
    for y in (2024, 2025):
        for boundary in [
            0,
            250000,
            300000,
            400000,
            500000,
            700000,
            800000,
            1000000,
            1200000,
            1500000,
            1600000,
            2000000,
            2400000,
            5000000,
            10000000,
            20000000,
            50000000,
        ]:
            for offset in (50000, 75000):
                for delta in (-100, -10, -5, -1, 0, 1, 5, 10, 100, 25000):
                    yield y, dict(salary=boundary + offset + delta, age=35)
        for age in (59, 60, 79, 80):
            for field, cap in [
                ("c80", 150000),
                ("nps", 50000),
                ("health", 50000 if age >= 60 else 25000),
                ("parents", 50000),
                ("interest", 200000),
            ]:
                for d in (-10, 0, 10):
                    yield y, dict(
                        salary=1700000,
                        age=age,
                        senior_parent=True,
                        allowed=cap + min(d, 0),
                        **{field: cap + d}
                    )
        for metro, amount in [(True, 300000), (False, 240000)]:
            yield y, dict(
                salary=1800000,
                age=31,
                basic=600000,
                hra=350000,
                rent=420000,
                metro=metro,
                allowed=amount,
            )
