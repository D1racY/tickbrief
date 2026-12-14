"""Summarize Minecraft Java server lag warnings offline. Python 3.10+."""

import argparse
import gzip
import json
import re
import sys
import zlib
from collections import Counter
from contextlib import nullcontext
from pathlib import Path


# Anchor at the logger prefix so a line of player chat cannot match a warning.
WARNING = re.compile(
    r"^\[(?P<clock>(?:[01]\d|2[0-3]):[0-5]\d:[0-5]\d)\]"
    r" \[Server thread/WARN\](?: \[[^\]\r\n]+\])?: "
    r"Can't keep up! (?:Is the server overloaded\?|"
    r"Did the system time change, or is the server overloaded\?) "
    r"Running (?P<ms>\d{1,12})ms (?:or )?(?P<ticks>\d{1,12}) ticks? behind!?\s*$",
    re.ASCII,
)


def summarize(lines):
    """Group warnings by minute, keeping repeated clock minutes on separate days."""
    minutes = Counter()
    delays = []
    last_time = None
    day = total = 0
    peak = busiest = None
    for total, line in enumerate(lines, start=1):
        match = WARNING.match(line)
        if not match:
            continue
        clock = match["clock"]
        if last_time is not None and clock < last_time:
            day += 1
        last_time = clock
        delay = int(match["ms"])
        delays.append(delay)
        if peak is None or delay > peak["ms"]:
            peak = dict(day=day, time=clock, ms=delay, ticks=int(match["ticks"]))
        minutes[day, clock[:5]] += 1

    if minutes:
        (day, minute), count = minutes.most_common(1)[0]
        busiest = dict(day=day, minute=minute, warnings=count)
    delays.sort()
    # Nearest rank, converted to a zero-based index.
    p95 = delays[(95 * len(delays) - 1) // 100] if delays else None
    return dict(lines=total, warnings=len(delays), p95_ms=p95, peak=peak, busiest=busiest)


def render(report):
    text = f"{report['warnings']} warnings / {report['lines']} lines"
    peak, busy = report["peak"], report["busiest"]
    if peak is None:
        return text + "\nNo matching lag warnings."
    return (
        text + f"\nP95 delay: {report['p95_ms']} ms"
        f"\nPeak: {peak['ms']} ms ({peak['ticks']} ticks) at D+{peak['day']} {peak['time']}"
        f"\nBusiest minute: D+{busy['day']} {busy['minute']} ({busy['warnings']} warnings)"
    )


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("log", help="plain log, .gz archive, or - for standard input")
    parser.add_argument("--json", action="store_true", help="emit machine-readable output")
    parser.add_argument("--fail-ms", type=int, help="exit 1 if peak delay reaches this many ms")
    args = parser.parse_args(argv)
    if args.fail_ms is not None and args.fail_ms < 1:
        parser.error("--fail-ms must be positive")
    try:
        if args.log == "-":
            source = nullcontext(sys.stdin)
        else:
            path = Path(args.log)
            reader = gzip.open if path.suffix.lower() == ".gz" else open
            source = reader(path, "rt", encoding="utf-8-sig", errors="replace")
        with source as lines:
            report = summarize(lines)
    except (OSError, EOFError, zlib.error):
        print("Cannot read input. Check the file and gzip format.", file=sys.stderr)
        return 2
    print(json.dumps(report) if args.json else render(report))
    peak = report["peak"]
    if args.fail_ms is not None and peak and peak["ms"] >= args.fail_ms:
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
