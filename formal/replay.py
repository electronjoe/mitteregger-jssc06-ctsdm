"""Optional second solver for the actual SMT-LIB exported by formal.smt."""
from collections import Counter
from pathlib import Path
import sys

import cvc5


def check(text):
    totals = Counter()
    for part in text.split('(reset)'):
        if not part.strip():
            continue
        solver = cvc5.Solver()
        solver.setOption('produce-proofs', 'true')
        solver.setOption('check-proofs', 'true')
        solver.setOption('check-models', 'true')
        parser = cvc5.InputParser(solver)
        parser.setStringInput(cvc5.InputLanguage.SMT_LIB_2_6, part, 'obligation')
        expected = part.strip().splitlines()[0].split()[-1]
        results = []
        while True:
            cmd = parser.nextCommand()
            if cmd.isNull():
                break
            name = cmd.getCommandName()
            if name not in ('set-logic', 'declare-fun', 'assert', 'check-sat'):
                raise ValueError(name)
            output = cmd.invoke(solver, parser.getSymbolManager()).strip()
            if output:
                results.append(output)
        if results != [expected]:
            raise ArithmeticError((part.strip().splitlines()[0], results))
        totals[expected] += 1
    if totals != {'sat': 64, 'unsat': 120}:
        raise ArithmeticError(totals)
    print('cvc5', cvc5.__version__, dict(totals))


if __name__ == '__main__':
    check(Path(sys.argv[1]).read_text())
