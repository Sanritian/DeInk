import base64
import io
import json
import tempfile
import unittest
from dataclasses import replace
from pathlib import Path

from PIL import Image, ImageDraw

from app.config import settings
from app.pipeline import PageInfo, manual_erase_page, restore_auto_clean


def mask_data_url(rectangles, size=(100, 100)):
    mask = Image.new("L", size, 0)
    draw = ImageDraw.Draw(mask)
    for rect in rectangles:
        draw.rectangle(rect, fill=255)
    buffer = io.BytesIO()
    mask.save(buffer, format="PNG")
    return "data:image/png;base64," + base64.b64encode(buffer.getvalue()).decode()


class ManualEraseTest(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.root = Path(self.temp.name)
        self.cfg = replace(settings, data_dir=self.root, enhance_print_background=False)
        self.job_id, self.owner = "1234567890abcdef", "10000000000"
        self.job = self.root / "jobs/by-user" / self.owner / self.job_id
        (self.job / "cleaned_pages").mkdir(parents=True)
        (self.job / "pages").mkdir()

        page = Image.new("RGB", (100, 100), "white")
        draw = ImageDraw.Draw(page)
        draw.rectangle((10, 40, 30, 45), fill=(0, 0, 0))  # printed text, keep
        draw.rectangle((60, 40, 95, 45), fill=(0, 0, 0))  # handwriting, erase
        page.save(self.job / "cleaned_pages/page-001.png")

        (self.job / "question_pages").mkdir()
        Image.new("RGB", (10, 10)).save(self.job / "question_pages/page-001.png")
        (self.job / "images").mkdir()
        Image.new("RGB", (10, 10)).save(self.job / "images/page-001.png")
        (self.job / "output.pdf").write_bytes(b"%PDF")

        meta = {
            "job_id": self.job_id,
            "pages": [
                {
                    **vars(PageInfo(1, "original", "cleaned", 100, 100, "/q/1", 100, 100)),
                }
            ],
            "questions": [{"id": "p1-q1", "page": 1, "index": 1, "label": "1", "bbox": [1, 1, 5, 5], "text": "", "source": "tencent"}],
            "questions_detected": True,
            "last_export": {"created_at": 1, "regions": [], "question_ids": []},
        }
        (self.job / "meta.json").write_text(json.dumps(meta))

    def tearDown(self):
        self.temp.cleanup()

    def test_erase_removes_painted_area_and_keeps_rest(self):
        mask = mask_data_url([(55, 35, 99, 50)])
        meta = manual_erase_page(self.job_id, self.owner, 1, mask, cfg=self.cfg)
        with Image.open(self.job / "cleaned_pages/page-001.png") as erased:
            # painted handwriting region is now paper-like
            pixel = erased.getpixel((75, 42))
            self.assertTrue(all(channel > 240 for channel in pixel), pixel)
            # printed text outside the mask is untouched
            self.assertEqual(erased.getpixel((20, 42)), (0, 0, 0))
        self.assertTrue(meta["pages"][0]["manual_erased"])
        self.assertTrue((self.job / "auto_cleaned_pages/page-001.png").exists())

    def test_erase_invalidates_detection_and_exports(self):
        mask = mask_data_url([(55, 35, 99, 50)])
        meta = manual_erase_page(self.job_id, self.owner, 1, mask, cfg=self.cfg)
        self.assertEqual(meta["questions"], [])
        self.assertFalse(meta["questions_detected"])
        self.assertNotIn("last_export", meta)
        self.assertIsNone(meta["pages"][0]["question_image_url"])
        self.assertIsNone(meta["pages"][0]["question_width"])
        self.assertFalse((self.job / "question_pages").exists())
        self.assertFalse((self.job / "images").exists())
        self.assertFalse((self.job / "output.pdf").exists())

    def test_second_erase_keeps_original_auto_clean_backup(self):
        manual_erase_page(self.job_id, self.owner, 1, mask_data_url([(55, 35, 99, 50)]), cfg=self.cfg)
        original_backup = (self.job / "auto_cleaned_pages/page-001.png").read_bytes()
        manual_erase_page(self.job_id, self.owner, 1, mask_data_url([(0, 0, 50, 10)]), cfg=self.cfg)
        self.assertEqual((self.job / "auto_cleaned_pages/page-001.png").read_bytes(), original_backup)

    def test_empty_mask_is_rejected(self):
        with self.assertRaisesRegex(ValueError, "没有需要擦除"):
            manual_erase_page(self.job_id, self.owner, 1, mask_data_url([]), cfg=self.cfg)

    def test_invalid_mask_is_rejected(self):
        with self.assertRaisesRegex(ValueError, "擦除蒙版数据不合法"):
            manual_erase_page(self.job_id, self.owner, 1, "data:image/png;base64,AAAA", cfg=self.cfg)

    def test_unknown_page_is_rejected(self):
        with self.assertRaisesRegex(ValueError, "第 2 页不存在"):
            manual_erase_page(self.job_id, self.owner, 2, mask_data_url([(0, 0, 10, 10)]), cfg=self.cfg)

    def test_restore_brings_back_auto_clean_image(self):
        original = (self.job / "cleaned_pages/page-001.png").read_bytes()
        manual_erase_page(self.job_id, self.owner, 1, mask_data_url([(55, 35, 99, 50)]), cfg=self.cfg)
        self.assertNotEqual((self.job / "cleaned_pages/page-001.png").read_bytes(), original)
        meta = restore_auto_clean(self.job_id, self.owner, 1, cfg=self.cfg)
        self.assertEqual((self.job / "cleaned_pages/page-001.png").read_bytes(), original)
        self.assertFalse(meta["pages"][0]["manual_erased"])
        self.assertFalse((self.job / "auto_cleaned_pages/page-001.png").exists())

    def test_erase_cleans_ink_fringe_and_tail_left_by_brush(self):
        page_dir = self.job / "cleaned_pages"
        page = Image.new("RGB", (160, 140), (250, 248, 244))
        draw = ImageDraw.Draw(page)
        # thick marker stroke y 45..65; nearby printed rule at y 120 should survive
        draw.rectangle((30, 45, 135, 65), fill=(15, 15, 15))
        draw.rectangle((20, 120, 140, 132), fill=(20, 20, 20))
        page.save(page_dir / "page-001.png")
        (self.job / "pages/page-001.png").write_bytes((page_dir / "page-001.png").read_bytes())

        # brush stroke width 18 offset to y=50 (covers 41..59): bottom 6px of ink is left outside mask
        mask = Image.new("L", (160, 140), 0)
        ImageDraw.Draw(mask).line((25, 50, 140, 50), fill=255, width=18)
        buffer = io.BytesIO()
        mask.save(buffer, format="PNG")
        mask_url = "data:image/png;base64," + base64.b64encode(buffer.getvalue()).decode()

        manual_erase_page(self.job_id, self.owner, 1, mask_url, cfg=self.cfg)
        with Image.open(page_dir / "page-001.png") as erased:
            erased = erased.convert("RGB")
            handwriting_zone = erased.crop((15, 35, 150, 80))
            residual = [pixel for pixel in handwriting_zone.getdata() if min(pixel) < 200]
            self.assertEqual(residual, [], f"erased stroke left {len(residual)} dark pixels")
            # printed rule far from the painted area is untouched
            self.assertEqual(erased.getpixel((80, 126)), (20, 20, 20))

    def test_restore_without_backup_is_rejected(self):
        with self.assertRaisesRegex(ValueError, "没有手动擦除记录"):
            restore_auto_clean(self.job_id, self.owner, 1, cfg=self.cfg)


if __name__ == "__main__":
    unittest.main()
