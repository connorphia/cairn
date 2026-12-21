import json
import tempfile
import unittest
from pathlib import Path

import _path  # noqa: F401

try:
    from PIL import Image
    import img
    HAVE_PIL = True
except ImportError:  # pragma: no cover
    HAVE_PIL = False


@unittest.skipUnless(HAVE_PIL, "需要 Pillow")
class ImgTools(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.dir = Path(self.tmp.name)
        # 白底 400×300，中间一个黑色方块 (100,50)-(200,150)
        im = Image.new("RGB", (400, 300), (255, 255, 255))
        for x in range(100, 200):
            for y in range(50, 150):
                im.putpixel((x, y), (0, 0, 0))
        self.src = self.dir / "src.png"
        im.save(self.src)

    def run_cmd(self, *argv):
        import io
        from contextlib import redirect_stdout
        buf = io.StringIO()
        with redirect_stdout(buf):
            code = img.main(list(argv))
        return code, json.loads(buf.getvalue().strip().splitlines()[-1])

    def test_info(self):
        _, out = self.run_cmd("info", str(self.src))
        self.assertEqual((out["width"], out["height"]), (400, 300))
        self.assertEqual(out["advice"], "upscale")  # 长边不足 800px

    def test_upscale(self):
        out_path = self.dir / "big.png"
        _, out = self.run_cmd("upscale", str(self.src), "--out", str(out_path), "--factor", "2")
        self.assertEqual((out["width"], out["height"]), (800, 600))
        with Image.open(out_path) as pic:
            self.assertEqual(pic.size, (800, 600))

    def test_crop_box(self):
        out_path = self.dir / "crop.png"
        _, out = self.run_cmd("crop", str(self.src), "--box", "80,30,220,170", "--out", str(out_path))
        self.assertEqual((out["width"], out["height"]), (140, 140))
        self.assertEqual(out["box"], [80, 30, 220, 170])

    def test_crop_box_is_clamped(self):
        _, out = self.run_cmd("crop", str(self.src), "--box", "-50,-50,9999,9999", "--out", str(self.dir / "c.png"))
        self.assertEqual(out["box"], [0, 0, 400, 300])

    def test_crop_invalid_box(self):
        with self.assertRaises(SystemExit):
            self.run_cmd("crop", str(self.src), "--box", "200,150,100,50", "--out", str(self.dir / "c.png"))

    def test_crop_nbox(self):
        _, out = self.run_cmd("crop", str(self.src), "--nbox", "0.25,0,0.5,0.5", "--out", str(self.dir / "c.png"))
        self.assertEqual(out["box"], [100, 0, 200, 150])

    def test_crop_trim_removes_white_margin(self):
        # 故意把框放大一圈，--trim 应该把白边收掉，只留 pad
        _, out = self.run_cmd("crop", str(self.src), "--box", "40,10,260,190", "--trim", "--pad", "12",
                              "--out", str(self.dir / "c.png"))
        self.assertEqual(out["box"], [88, 38, 212, 162])
        self.assertEqual((out["width"], out["height"]), (124, 124))
        self.assertTrue(out["trimmed"])

    def test_tile_coverage_and_overlap(self):
        tall = self.dir / "tall.png"
        Image.new("RGB", (100, 300), (255, 255, 255)).save(tall)
        _, out = self.run_cmd("tile", str(tall), "--n", "3", "--overlap", "20", "--outdir", str(self.dir / "tiles"))
        boxes = [t["box"] for t in out["tiles"]]
        self.assertEqual(out["count"], 3)
        self.assertEqual(boxes[0][1], 0)
        self.assertEqual(boxes[-1][3], 300)
        for prev, nxt in zip(boxes, boxes[1:]):  # 相邻两条有重叠，且没有缝隙
            self.assertLess(nxt[1], prev[3])
            self.assertGreaterEqual(prev[3] - nxt[1], 20)
        for t in out["tiles"]:
            self.assertTrue(Path(t["path"]).is_file())

    def test_default_outputs_go_to_tempdir_not_next_to_source(self):
        import tempfile
        _, out = self.run_cmd("crop", str(self.src), "--box", "10,10,60,60")
        self.assertEqual(Path(out["out"]).parent.root, Path(tempfile.gettempdir()).root)
        _, out = self.run_cmd("tile", str(self.src), "--n", "2")
        self.assertEqual(Path(out["outdir"]).root, Path(tempfile.gettempdir()).root)
        self.assertEqual(sorted(p.name for p in self.dir.iterdir()), ["src.png"])  # 原图旁边干干净净

    def test_bare_filename_out_goes_to_workdir_not_cwd(self):
        # --out 只给文件名时不能落到当前目录：harness 的当前目录往往就是笔记库根目录
        import os
        cwd = os.getcwd()
        self.addCleanup(os.chdir, cwd)
        os.chdir(self.dir)
        base = Path(tempfile.gettempdir()) / "obsidian-screenshot-to-markdown"
        _, out = self.run_cmd("crop", str(self.src), "--box", "10,10,60,60", "--out", "r3.png")
        self.assertEqual(Path(out["out"]), (base / "src" / "r3.png").resolve())
        self.assertTrue(Path(out["out"]).is_file())
        _, out = self.run_cmd("grid", str(self.src), "--out", "grid.png", "--step", "50")
        self.assertEqual(Path(out["out"]), (base / "src" / "grid.png").resolve())
        self.assertEqual(img.resolve_out("shot.png"), base / "shot.png")  # clip 没有原图
        self.assertEqual(img.resolve_out("./r3.png", str(self.src)), base / "src" / "r3.png")
        # 带了目录的路径（包括相对路径）照给定的写法
        self.assertEqual(img.resolve_out("sub/r3.png", str(self.src)), Path("sub/r3.png"))
        self.assertEqual(sorted(p.name for p in self.dir.iterdir()), ["src.png"])  # 当前目录里什么都没多出来

    def test_grid_keeps_size(self):
        out_path = self.dir / "grid.png"
        _, out = self.run_cmd("grid", str(self.src), "--out", str(out_path), "--step", "50")
        self.assertEqual((out["width"], out["height"]), (400, 300))
        with Image.open(out_path) as pic:
            self.assertEqual(pic.size, (400, 300))

    def test_flat_open_flattens_alpha(self):
        rgba = self.dir / "rgba.png"
        Image.new("RGBA", (10, 10), (0, 0, 0, 0)).save(rgba)
        self.assertEqual(img.open_flat(str(rgba)).mode, "RGB")


if __name__ == "__main__":
    unittest.main()
