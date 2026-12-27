"""Conditional first-passage probabilities, not a full campaign simulation."""
from __future__ import print_function
from collections import defaultdict


def recover(states):
    result = defaultdict(float)
    for relation, mass in states.items():
        if relation <= -50 or relation >= 0:
            result[relation] += mass
            continue
        chance = -relation / 300.0
        result[relation] += mass * (1 - chance)
        result[relation + 1 or 1] += mass * chance
    return result


def crossing(loss, rounds):
    states = {0: 1.0}
    for turn in range(1, rounds + 1):
        updated = defaultdict(float)
        for relation, mass in states.items():
            # Absorb at the first crisis check, before either recovery roll.
            value = relation if relation <= -50 else relation - loss
            updated[value or 1] += mass
        states = recover(recover(updated))
        assert abs(sum(states.values()) - 1) < 1e-10
        yield sum(p for r, p in states.items() if r <= -50)


if __name__ == "__main__":
    print("loss rounds days first_hit_by_round")
    for loss, turns in [(4, (13, 14)), (2, (27, 30))]:
        values = list(crossing(loss, max(turns)))
        assert all(a <= b + 1e-12 for a, b in zip(values, values[1:]))
        for turn in turns:
            print("%d %d %.1f %.2f%%" % (
                loss, turn, turn * (387 - 238) * 0.5 / 24,
                100 * values[turn - 1]))
