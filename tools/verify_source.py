"""Opt-in, offline journal checks. Redirect the paper to standard input."""
import re
import subprocess
import sys


# Keys are printed journal pages. Use layout boundaries to skip in-text citations.
CAPTIONS = {
    2642: {1, 2},
    2643: {3, 4, 5},
    2644: {6, 7},
    2645: {8, 9, 10},
    2646: {11, 12, 13},
    2647: {14, 15, 16, 17},
    2648: {18, 19},
}
MARKERS = (
    "10.1109/JSSC.2006.884332", "vol. 41", "no. 12", "December 2006",
    "20-mW", "640-MHz", "CMOS", "ADC", "20-MHz", "80-dB", "12-bit", "ENOB",
    "Gerhard Mitteregger", "Christian Ebner", "Stephan Mechnig",
    "Thomas Blon", "Christophe Holuigue", "Ernesto Romani",
)


def check(text):
    pages = text.rstrip().split("\f")
    if len(pages) != 9:
        return ["page count"]
    first = " ".join(pages[0].lower().split())
    failed = []
    if not all(marker.lower() in first for marker in MARKERS):
        failed.append("bibliographic markers")
    for number, page in enumerate(pages, 2641):
        if not re.search(rf"\b{number}\b", page):
            failed.append(f"page number {number}")
        captions = re.findall(r"(?m)(?:^| {3,})Fig\.[ \t]*(\d+)\.", page)
        if set(map(int, captions)) != CAPTIONS.get(number, set()):
            failed.append(f"figure labels on p. {number}")
    if not re.search(r"\bTABLE\s+I\b", pages[6]):
        failed.append("table label on p. 2647")
    return failed


def main():
    if len(sys.argv) != 1 or sys.stdin.isatty():
        sys.exit('Usage: python tools/verify_source.py < "$PAPER"')
    try:
        result = subprocess.run(
            ["pdftotext", "-layout", "-enc", "UTF-8", "-", "-"],
            stdin=sys.stdin.buffer, stdout=subprocess.PIPE, stderr=subprocess.DEVNULL,
            timeout=60, check=True,
        )
    except (OSError, subprocess.SubprocessError):
        sys.exit("Extraction failed. Check the input and local Poppler installation.")
    failed = check(result.stdout.decode("utf-8", errors="replace"))
    if failed:
        sys.exit("Inspect manually. Checks inconclusive for " + ", ".join(failed))
    print("Matched journal markers, pp. 2641–2649, 19 figure labels and Table I.")
    print("Check equations, diagrams, tables and plot labels visually.")


if __name__ == "__main__":
    main()
