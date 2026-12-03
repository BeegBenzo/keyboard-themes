"""Checks every theme: right size, valid colours and no hard flashes. Takes a few minutes."""
import extras, keys, run

for fn in keys.THEMES:
    prev = fn(0.0)
    for n in range(1, 760):
        cur = fn(n / 12)
        assert len(cur) == keys.ROWS and all(len(row) == keys.COLS and all(0 <= v <= 255 for px in row for v in px) for row in cur), fn.__name__
        assert max(abs(a - b) for ra, rb in zip(prev, cur) for pa, pb in zip(ra, rb) for a, b in zip(pa, pb)) <= 140, (fn.__name__, n)
        prev = cur
slots = [keys.slot_at(1800000000.0 + n * 600)[0] for n in range(300)]
assert len(set(slots)) > 10
extras.selftest()
assert isinstance(run.frame(), list)
at = lambda h, m, s=0: run.four20(run.dt.datetime(2026, 1, 1, h, m, s))
assert at(4, 20) == 0 and at(16, 21) == 60 and at(16, 24, 20) is None and at(16, 19, 59) is None and at(5, 20) is None
for n in range(0, 260, 7):
    assert len(keys.show_420(float(n), keys.show_order(len(keys.VARIANTS_420) - 1))) == keys.ROWS
print('all %d themes ok' % len(keys.THEMES))
