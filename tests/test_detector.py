"""Run:  python -m unittest -v"""
import base64
import io
import unittest
import zipfile

from app import run_request
from benchmark import run
from detector.compare import find_passages
from detector.engine import analyze, level_of
from detector.reader import ReadError, extract_text, read_folder
from detector.reworded import stem
from detector.textproc import clean, tokenize

LONG = " ".join(f"alpha{i}" for i in range(60))
OTHER = " ".join(f"beta{i}" for i in range(60))


def encoded(data):
    return base64.b64encode(data).decode()


class TextTests(unittest.TestCase):
    def test_case_and_punctuation_are_ignored(self):
        self.assertEqual([t[0] for t in tokenize("Hello, WORLD!  --  ok.")], ["hello", "world", "ok"])

    def test_indian_language_words_stay_whole(self):
        self.assertEqual(len(tokenize("నీటి చక్రం")), 2)

    def test_hidden_tricks_are_undone(self):
        self.assertEqual(clean("wаter drop​lets"), ("water droplets", 1, 1))

    def test_real_foreign_words_are_not_flagged(self):
        self.assertEqual(clean("сорока")[2], 0)


class MatchTests(unittest.TestCase):
    def test_finds_a_shared_passage(self):
        a = "x y the quick brown fox jumps z".split()
        b = "the quick brown fox jumps q".split()
        self.assertEqual(find_passages(a, b, 3), [(2, 0, 5)])

    def test_moved_blocks_are_both_found(self):
        a = "a b c d e f g h".split()
        b = "e f g h a b c d".split()
        self.assertEqual(find_passages(a, b, 4), [(0, 4, 4), (4, 0, 4)])

    def test_no_word_is_counted_twice(self):
        passages = find_passages(["a"] * 20, ["a"] * 10, 3)
        self.assertLessEqual(sum(p[2] for p in passages), 10)


class RewordedTests(unittest.TestCase):
    def test_word_endings_do_not_hide_a_match(self):
        self.assertEqual({stem("warm"), stem("warms"), stem("warmed"), stem("warming")}, {"warm"})

    def test_one_word_in_four_changed_is_flagged(self):
        a = "Heavy rain fills the village tank before farmers begin sowing their paddy fields each year."
        b = "Heavy showers fills the village pond before farmers start sowing their paddy plots each year."
        pair = analyze([("a", a), ("b", b)], {"min_words": 5})["pairs"][0]
        self.assertGreater(pair["reworded"], 90)


    def test_partly_copied_sentence_is_still_checked(self):
        a = ("The old water tank near the village school collects heavy rain which farmers "
             "later use for watering their paddy fields during summer.")
        b = ("The old water tank near our village school gathers heavy rain that farmers "
             "afterwards use to water paddy fields in summer.")
        pair = analyze([("a", a), ("b", b)], {"min_words": 5})["pairs"][0]
        self.assertGreater(pair["score"], 0)
        self.assertGreater(pair["reworded"], 0)
        self.assertLessEqual(pair["share_a"] + pair["reworded"], 105)  # no word counted twice

    def test_copied_and_reworded_text_add_up_to_a_flag(self):
        self.assertEqual(level_of(20, 10, 12), "Medium")
        self.assertEqual(level_of(20, 10, 5), "Low")


class AccuracyTests(unittest.TestCase):
    """Guards against a future change quietly making detection worse."""

    def test_benchmark_stays_accurate(self):
        results = run()
        for kind, (correct, total, expected) in results.items():
            if not expected:
                self.assertEqual(correct, total, f"false alarm in: {kind}")
        caught = sum(r[0] for r in results.values() if r[2])
        total = sum(r[1] for r in results.values() if r[2])
        self.assertGreaterEqual(caught / total, 0.9)


class EngineTests(unittest.TestCase):
    def test_identical_files_score_100(self):
        pair = analyze([("a", LONG), ("b", LONG)])["pairs"][0]
        self.assertEqual((pair["score"], pair["level"]), (100, "High"))

    def test_different_files_score_0(self):
        self.assertEqual(analyze([("a", LONG), ("b", OTHER)])["pairs"][0]["score"], 0)

    def test_empty_and_short_files_are_not_scored(self):
        report = analyze([("a", ""), ("b", "hi sir"), ("c", "hi sir"), ("d", LONG)])
        self.assertEqual(report["pairs"], [])
        self.assertEqual(len(report["set_aside"]), 3)
        self.assertEqual(report["identical_short"], [["b", "c"]])

    def test_question_text_is_ignored(self):
        question = " ".join(f"q{i}" for i in range(30))
        files = [("a", f"{question} {LONG}"), ("b", f"{question} {OTHER}")]
        self.assertEqual(analyze(files, {"question": question})["pairs"][0]["score"], 0)

    def test_text_shared_by_everyone_is_ignored(self):
        shared = " ".join(f"s{i}" for i in range(20))
        files = [(str(n), shared + " " + " ".join(f"u{n}x{i}" for i in range(60))) for n in range(6)]
        self.assertEqual(max(p["score"] for p in analyze(files)["pairs"]), 0)

    def test_bad_settings_fall_back_safely(self):
        pair = analyze([("a", LONG), ("b", LONG)], {"phrase_length": "abc", "min_words": -5})["pairs"][0]
        self.assertEqual(pair["score"], 100)

    def test_two_files_with_the_same_name(self):
        report = analyze([("a", LONG), ("a", OTHER)])
        self.assertEqual(report["files"], ["a", "a (2)"])

    def test_very_long_file_is_set_aside(self):
        huge = "word " * 30001
        report = analyze([("big", huge), ("a", LONG)])
        self.assertIn("Longer than", report["set_aside"][0]["reason"])

    def test_no_files(self):
        self.assertEqual(analyze([])["pairs"], [])


class ReaderTests(unittest.TestCase):
    def test_docx(self):
        xml = ('<w:document xmlns:w="http://schemas.openxmlformats.org/wordprocessingml/2006/main">'
               "<w:body><w:p><w:r><w:t>Hello docx</w:t></w:r></w:p></w:body></w:document>")
        buffer = io.BytesIO()
        with zipfile.ZipFile(buffer, "w") as archive:
            archive.writestr("word/document.xml", xml)
        self.assertEqual(extract_text("a.docx", buffer.getvalue()), "Hello docx")

    def test_damaged_and_unsupported_files(self):
        for name, data in [("a.docx", b"junk"), ("a.pdf", b"junk"), ("a.exe", b"x"), ("a.txt", b"\x00\x01")]:
            with self.assertRaises(ReadError, msg=name):
                extract_text(name, data)

    def test_missing_folder(self):
        for path in ["no/such/folder/here", "", '""']:
            with self.assertRaises(ReadError, msg=path):
                read_folder(path)

    def test_upload_with_one_bad_file_still_works(self):
        report = run_request({"source": "upload", "files": [
            {"name": "a.txt", "data": encoded(LONG.encode())},
            {"name": "b.txt", "data": encoded(LONG.encode())},
            {"name": "c.pdf", "data": encoded(b"junk")}]})
        self.assertEqual((len(report["pairs"]), len(report["skipped"])), (1, 1))


class SampleTests(unittest.TestCase):
    """The demo data has a known right answer, so we can check the ranking."""

    @classmethod
    def setUpClass(cls):
        cls.report = run_request({"source": "sample"})
        cls.score = {frozenset((p["a"][:-4], p["b"][:-4])): p["score"] for p in cls.report["pairs"]}

    def test_copies_rank_above_independent_work(self):
        copied = self.score[frozenset(("asha", "bharat"))]
        partial = self.score[frozenset(("asha", "charan"))]
        independent = self.score[frozenset(("deepa", "esha"))]
        self.assertGreater(copied, 60)
        self.assertGreater(copied, partial)
        self.assertGreater(partial, 30)
        self.assertEqual(independent, 0)

    def test_disguised_copy_is_caught(self):
        self.assertEqual(self.score[frozenset(("asha", "gita"))], 100)
        self.assertEqual([w["name"] for w in self.report["disguise_warnings"]], ["gita.txt"])

    def test_reworded_copy_is_caught(self):
        pair = next(p for p in self.report["pairs"] if (p["a"], p["b"]) == ("asha.txt", "kiran.txt"))
        self.assertEqual(pair["score"], 0)  # exact matching alone misses it
        self.assertGreater(pair["reworded"], 70)
        self.assertEqual(pair["level"], "Medium")

    def test_independent_work_is_not_called_reworded(self):
        independent = {"deepa.txt", "esha.txt", "farhan.txt"}
        for pair in self.report["pairs"]:
            if pair["a"] in independent or pair["b"] in independent:
                self.assertEqual((pair["score"], pair["reworded"]), (0, 0), pair)

    def test_group_and_problem_files(self):
        self.assertEqual(self.report["groups"], [["asha.txt", "bharat.txt", "charan.txt", "gita.txt", "kiran.txt"]])
        self.assertEqual(len(self.report["set_aside"]), 2)
        self.assertEqual(len(self.report["skipped"]), 1)


if __name__ == "__main__":
    unittest.main()
