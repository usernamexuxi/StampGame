import tempfile
import unittest
from pathlib import Path

from post_stamp.best_score import load_best, save_best


class BestScoreTest(unittest.TestCase):
    def setUp(self):
        self.dir = tempfile.TemporaryDirectory()
        self.path = Path(self.dir.name) / "best.json"

    def tearDown(self):
        self.dir.cleanup()

    def test_파일이_없으면_None(self):
        self.assertIsNone(load_best(self.path))

    def test_깨진_파일이면_None(self):
        self.path.write_text("{not json", encoding="utf-8")
        with self.assertLogs("post_stamp.best_score", "WARNING"):
            self.assertIsNone(load_best(self.path))

    def test_저장한_값을_다시_읽는다(self):
        save_best(4321, self.path)
        self.assertEqual(load_best(self.path), 4321)

    def test_쓸_수_없는_경로여도_예외가_나지_않는다(self):
        with self.assertLogs("post_stamp.best_score", "WARNING"):
            save_best(1, Path(self.dir.name) / "없는폴더" / "best.json")


if __name__ == "__main__":
    unittest.main()
