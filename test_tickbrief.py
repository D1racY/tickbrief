import gzip
import io
import json
import tempfile
import unittest
from contextlib import redirect_stderr, redirect_stdout
from pathlib import Path
from unittest.mock import patch

from tickbrief import main, render, summarize


def warning(time="09:30:12", ms=2000):
    return (
        f"[{time}] [Server thread/WARN]: Can't keep up! "
        f"Is the server overloaded? Running {ms}ms or {ms // 50} ticks behind!\n"
    )


class TickBriefTests(unittest.TestCase):
    def test_empty(self):
        self.assertIsNone(summarize([])["p95_ms"])
        self.assertIn("No matching", render(summarize([])))

    def test_chat_and_bad_times(self):
        chat = "[12:00:00] [Server thread/INFO]: <player> " + warning()
        result = summarize([chat, warning("25:00:00"), warning("12:72:00")])
        self.assertEqual(result["warnings"], 0)
        self.assertNotIn("player", json.dumps(result))

    def test_old_format(self):
        line = ("[11:20:00] [Server thread/WARN]: Can't keep up! Did the system "
                "time change, or is the server overloaded? Running 3500ms 70 ticks behind")
        self.assertEqual(summarize([line])["peak"]["ticks"], 70)

    def test_nearest_rank(self):
        result = summarize(warning(ms=i * 1000) for i in range(1, 21))
        self.assertEqual(result["p95_ms"], 19000)
        self.assertEqual(result["peak"]["ms"], 20000)

    def test_rollover_and_ties(self):
        times = ["00:00:01", "23:59:55", "00:00:02", "00:00:50"]
        result = summarize(map(warning, times))
        self.assertEqual(result["busiest"], dict(day=1, minute="00:00", warnings=2))
        self.assertEqual(result["peak"]["time"], times[0])
        self.assertIn("D+1 00:00", render(result))

    def test_stdin_threshold(self):
        for threshold, expected in [(2000, 1), (2001, 0)]:
            with patch("sys.stdin", io.StringIO(warning())), redirect_stdout(io.StringIO()):
                self.assertEqual(main(["-", "--fail-ms", str(threshold)]), expected)

    def test_gzip_and_plain(self):
        with tempfile.TemporaryDirectory() as tmp:
            data = b"\xff\n" + warning().encode()
            for name, content in [("a.log", data), ("b.log.gz", gzip.compress(data))]:
                path = Path(tmp, name)
                path.write_bytes(content)
                with redirect_stdout(io.StringIO()) as out:
                    self.assertEqual(main([str(path), "--json"]), 0)
                self.assertEqual(json.loads(out.getvalue())["warnings"], 1)
                self.assertNotIn(tmp, out.getvalue())

    def test_corrupt_gzip(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp, "private.gz")
            path.write_bytes(b"invalid")
            with redirect_stderr(io.StringIO()) as err:
                self.assertEqual(main([str(path)]), 2)
            self.assertNotIn("private", err.getvalue())


if __name__ == "__main__":
    unittest.main()
