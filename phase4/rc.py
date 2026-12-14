"""CLI for the differential active-RC tests. Run from the repository root."""
import argparse
import json

from .rc_forced import suite


ACTIONS = ("forced", "unseen", "charge", "amplifiers", "closed", "switch")


def execute(action):
    if action == "charge":
        from .rc_charge import charges
        charges()
    elif action == "amplifiers":
        from .rc_amp import amplifiers
        amplifiers()
    elif action == "switch":
        from .rc_switch import switched
        switched()
    elif action == "closed":
        from .rc_closed import closed
        closed()
    else:
        result = suite(action)
        print(json.dumps(result, indent=2))
        if not result["pass"]:
            raise SystemExit("active-RC gate failed")
        if action == "smoke":
            from .rc_closed import Solver, cases, record, validate
            for name, _, drive, amp, kwargs in list(cases())[:2]:
                _, info = record(name, 8, drive, amp, Solver(step_ps=2.), **kwargs)
                validate(info)
                print(name, "first split", info["first_split"])


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("action", choices=["smoke", *ACTIONS, "all"])
    args = parser.parse_args()
    for action in ACTIONS if args.action == "all" else (args.action,):
        execute(action)


if __name__ == "__main__":
    main()
