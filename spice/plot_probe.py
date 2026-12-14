"""Plot the second-sample error using only the verified pilot measurements."""
import csv
from pathlib import Path

import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from matplotlib.lines import Line2D

from check_archive import check

HERE = Path(__file__).resolve().parent
INK, MUTED, GRID = '#142d42', '#405b6e', '#d9e1e5'
CASES = ['area', 'tuned', 'late', 'load']
LABELS = ['Pulse area alone', 'Three tuned gains', 'Tuned + 2 ps copy delay', 'Tuned + 1% final capacitance']
EDGES = [(0.001, '1 fs', '#005b9a', 'o'), (20., '20 ps', '#ae4118', 'D')]


def label(x):
    if abs(x) < .0005:
        return '≈ 0'
    return f'{x:+.3f}'.replace('-', '−')


def main():
    source = HERE / 'results.csv'
    check(source)
    with source.open(newline='') as stream:
        data = {(row['case'], float(row['edge_ps'])): 100*float(row['ngspice'])
                for row in csv.DictReader(stream)
                if float(row['max_step_ps']) == .1 and int(row['sample']) == 2}
    fig = plt.figure(figsize=(13.4, 5.65), facecolor='white')
    fig.text(.035, .905, 'Feedback error at the second sample', color=INK, weight='bold', size=22)
    fig.text(.035, .835, 'One forced code, then zero. Only the switching edge duration changes between markers.',
             color=MUTED, size=13)
    ax = fig.add_axes([.28, .245, .487, .495])
    ax.set(xlim=(-.84, 4.68), ylim=(-.5, 3.5), yticks=[], xticks=[-.5, 0, 1, 2, 3, 4])
    ax.set_xticklabels(['−0.5', '0', '+1', '+2', '+3', '+4'])
    ax.tick_params(length=0, labelsize=12, pad=9, colors=MUTED)
    ax.spines[:].set_visible(False)
    ax.set_axisbelow(True)
    ax.grid(axis='x', color=GRID, lw=.85)
    ax.axvline(0, color=MUTED, lw=1.4)
    ax.set_xlabel('Paired output minus direct output (% of modeled DAC peak)',
                  labelpad=11, fontsize=12, color=INK)
    for k, (_, title, color, marker) in enumerate(EDGES):
        x = .818 + .098*k
        fig.add_artist(Line2D([x-.028], [.767], marker=marker, markersize=8, color=color,
                              transform=fig.transFigure))
        fig.text(x-.014, .767, title, va='center', weight='bold', size=13, color=color)
    for i, (name, title) in enumerate(zip(CASES, LABELS)):
        y = 3-i
        if i % 2:
            ax.axhspan(y-.5, y+.5, color='#f1f5f7', zorder=-2)
        ax.text(-.021, y, title, ha='right', va='center', transform=ax.get_yaxis_transform(),
                color=INK, size=13)
        pair = [data[name, edge] for edge, *_ in EDGES]
        ax.plot(pair, [y, y], color='#7a8e9c', lw=2.5)
        for k, (value, (_, _, color, marker)) in enumerate(zip(pair, EDGES)):
            ax.plot(value, y, marker=marker, color=color, ms=11, mec='white', mew=1)
            fig.text(.857 + .098*k, .245 + .495*(y+.5)/4, label(value),
                     va='center', ha='right', color=color, size=14, family='monospace')
    fig.text(.035, .04, 'Open-loop E1 model  •  ngspice 44.2  •  0.1 ps maximum step  •  Illustrative perturbations',
             color=MUTED, size=11.5)
    fig.savefig(HERE / 'sample-two.png', dpi=155)
    plt.close(fig)


if __name__ == '__main__':
    main()
