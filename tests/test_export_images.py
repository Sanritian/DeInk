import json
import tempfile
import unittest
from dataclasses import replace
from pathlib import Path
from unittest.mock import patch

from PIL import Image

from app.config import settings
from app.pipeline import PageInfo, export_images, stack_long_image


class ExportImagesTest(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.root = Path(self.temp.name)
        self.cfg = replace(settings, data_dir=self.root, enhance_print_background=False)
        self.job_id, self.owner = "1234567890abcdef", "10000000000"
        self.job = self.root / "jobs/by-user" / self.owner / self.job_id
        (self.job / "cleaned_pages").mkdir(parents=True)
        (self.job / "question_pages").mkdir(parents=True)
        Image.new("RGB", (100, 100), "white").save(self.job / "cleaned_pages/page-001.png")
        Image.new("RGB", (120, 140), "black").save(self.job / "question_pages/page-001.png")
        meta = {
            "job_id": self.job_id,
            "pages": [
                vars(PageInfo(1, "original", "cleaned", 100, 100, "/q/1", 120, 140)),
            ],
            "questions": [
                {"id": "p1-q1", "page": 1, "index": 1, "label": "1", "bbox": [20, 30, 80, 60], "text": "", "source": "tencent"},
                {"id": "p1-q2", "page": 1, "index": 2, "label": "2", "bbox": [10, 70, 60, 100], "text": "", "source": "tencent"},
            ],
        }
        (self.job / "meta.json").write_text(json.dumps(meta))

    def tearDown(self):
        self.temp.cleanup()

    def test_single_question_uses_question_image_and_expanded_bbox(self):
        result = export_images(self.job_id, self.owner, ["p1-q1"], cfg=self.cfg)
        self.assertEqual([item["page"] for item in result], [1])
        # bbox expanded by 14 px padding inside 120x140 canvas
        self.assertEqual((result[0]["width"], result[0]["height"]), (88, 58))
        image_path = self.job / "images" / "page-001.png"
        self.assertTrue(image_path.exists())
        with Image.open(image_path) as saved:
            self.assertEqual(saved.size, (88, 58))
            self.assertEqual(saved.getpixel((0, 0)), (0, 0, 0))

    def test_selected_questions_on_same_page_are_stacked_into_one_long_image(self):
        regions = [
            {"id": "r1", "page": 1, "bbox": [20, 30, 80, 60], "label": "1", "question_ids": ["p1-q1"]},
            {"id": "r2", "page": 1, "bbox": [10, 70, 60, 100], "label": "2", "question_ids": ["p1-q2"]},
        ]
        result = export_images(self.job_id, self.owner, [], regions, cfg=self.cfg)
        self.assertEqual(len(result), 1)
        expected_height = 58 + 58 + 24
        self.assertEqual(result[0]["height"], expected_height)
        self.assertEqual(result[0]["width"], 88)

    def test_full_export_writes_one_png_per_cleaned_page(self):
        result = export_images(self.job_id, self.owner, [], [], cfg=self.cfg)
        self.assertEqual([item["page"] for item in result], [1])
        with Image.open(self.job / "images" / "page-001.png") as saved:
            self.assertEqual(saved.size, (100, 100))
            self.assertEqual(saved.getpixel((0, 0)), (255, 255, 255))

    def test_previous_images_are_removed_on_re_export(self):
        (self.job / "images").mkdir()
        Image.new("RGB", (10, 10), "red").save(self.job / "images/page-002.png")
        export_images(self.job_id, self.owner, ["p1-q1"], cfg=self.cfg)
        self.assertFalse((self.job / "images/page-002.png").exists())
        self.assertTrue((self.job / "images/page-001.png").exists())

    def test_stack_long_image_centers_narrower_images_on_white(self):
        wide = Image.new("RGB", (40, 10), "black")
        narrow = Image.new("RGB", (20, 10), "black")
        stacked = stack_long_image([wide, narrow], gap=4)
        self.assertEqual(stacked.size, (40, 24))
        self.assertEqual(stacked.getpixel((0, 14)), (255, 255, 255))
        self.assertEqual(stacked.getpixel((10, 14)), (0, 0, 0))
        self.assertEqual(stacked.getpixel((20, 14)), (0, 0, 0))

    def test_missing_question_image_raises_clear_error(self):
        (self.job / "question_pages/page-001.png").unlink()
        with self.assertRaisesRegex(RuntimeError, "选题图片不存在"):
            export_images(self.job_id, self.owner, ["p1-q1"], cfg=self.cfg)


if __name__ == "__main__":
    unittest.main()
