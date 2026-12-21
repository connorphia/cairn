import importlib
import tempfile
import unittest
from pathlib import Path
from unittest import mock

import _path  # noqa: F401
mount = importlib.import_module("skills-mount")  # 文件名带连字符，不能直接 import

SKILL_DIR = Path(__file__).resolve().parent.parent


class DiscoveryAndCheck(unittest.TestCase):
    def test_library_finds_this_skill(self):
        skills = dict((s.name, (c, s)) for c, s in mount.discover_skills())
        self.assertIn("obsidian-screenshot-to-markdown", skills)
        self.assertEqual(skills["obsidian-screenshot-to-markdown"], ("obsidian", SKILL_DIR))

    def test_infra_dirs_are_not_skills(self):
        names = {s.name for _, s in mount.discover_skills()}
        self.assertTrue({"bin", "docs", "template"}.isdisjoint(names), names)

    def test_category_from_metadata_or_name_prefix(self):
        with tempfile.TemporaryDirectory() as d:
            plain = Path(d) / "writing-draft"
            plain.mkdir()
            (plain / "SKILL.md").write_text("---\nname: writing-draft\ndescription: x\n---\n", encoding="utf-8")
            self.assertEqual(mount.category_of(plain), "writing")
            declared = Path(d) / "demo-skill"
            declared.mkdir()
            (declared / "SKILL.md").write_text(
                "---\nname: demo-skill\ndescription: x\nmetadata:\n  category: writing\n---\n", encoding="utf-8")
            self.assertEqual(mount.category_of(declared), "writing")
            errors, warns = mount.check_skill(declared)
            self.assertEqual(errors, [])
            self.assertTrue(any("没有以 writing- 开头" in w for w in warns))

    def test_real_skill_passes_check(self):
        errors, warns = mount.check_skill(SKILL_DIR)
        self.assertEqual(errors, [])
        self.assertEqual(warns, [])

    def check(self, text, name="demo-skill"):
        with tempfile.TemporaryDirectory() as d:
            skill = Path(d) / name
            skill.mkdir()
            (skill / "SKILL.md").write_text(text, encoding="utf-8")
            return mount.check_skill(skill)

    def test_check_detects_spec_violations(self):
        errors, _ = self.check("---\nname: other-name\ndescription: x\n---\nbody\n")
        self.assertTrue(any("不一致" in e for e in errors))
        errors, _ = self.check("---\nname: Demo_Skill\ndescription: x\n---\nbody\n", name="Demo_Skill")
        self.assertTrue(any("不合规" in e for e in errors))
        errors, _ = self.check("---\nname: demo-skill\n---\nbody\n")
        self.assertTrue(any("description" in e for e in errors))
        errors, _ = self.check("---\nname: demo-skill\ndescription: " + "x" * 1025 + "\n---\nbody\n")
        self.assertTrue(any("1024" in e for e in errors))
        errors, _ = self.check("no frontmatter\n")
        self.assertTrue(any("frontmatter" in e for e in errors))

    def test_check_detects_dangling_reference_and_unknown_keys(self):
        errors, warns = self.check("---\nname: demo-skill\ndescription: x\nwhen_to_use: y\n---\n见 references/nope.md\n")
        self.assertTrue(any("不存在的文件" in e for e in errors))
        self.assertTrue(any("非规范字段" in w for w in warns))

    def test_check_accepts_spec_fields_and_folded_description(self):
        text = ("---\nname: demo-skill\ndescription: >\n  a long description\n  in two lines\n"
                "license: MIT\ncompatibility: none\nmetadata:\n  category: x\n---\nbody\n")
        errors, warns = self.check(text)
        self.assertEqual(errors, [])
        self.assertTrue(any("多行" in w for w in warns))


class MountSandbox(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        root = Path(self.tmp.name)
        self.lib = root / "skills"                    # 技能目录：扁平，技能直接放在下面
        self.skill = self.lib / "demo-skill"
        self.skill.mkdir(parents=True)
        (self.skill / "SKILL.md").write_text("---\nname: demo-skill\ndescription: x\n---\nbody\n", encoding="utf-8")
        (self.skill / "scripts").mkdir()
        (self.skill / "scripts" / "a.py").write_text("print(1)\n", encoding="utf-8")
        self.home = root / "home"
        self.roots = {h: self.home / h / "skills" for h in ("alpha", "beta", "gamma")}
        manifest = self.lib.parent / ".mount-manifest.json"
        registry = {
            "alpha": (str(self.roots["alpha"]), "always", ""),
            "beta": (str(self.roots["beta"]), "if-parent", ""),
            "gamma": (str(self.roots["gamma"]), "opt-in", ""),
        }
        for patch in (mock.patch.object(mount, "SKILLS_ROOT", self.lib),
                      mock.patch.object(mount, "MANIFEST", manifest),
                      mock.patch.object(mount, "HARNESSES", registry)):
            patch.start()
            self.addCleanup(patch.stop)
        # patch 停止的顺序与 addCleanup 的后进先出一致，无需额外处理

    def mount(self, harness, mode="link"):
        manifest = mount.load_manifest()
        result = mount.mount_one(self.skill, harness, mode, manifest)
        mount.save_manifest(manifest)
        return result

    def unmount(self, harness):
        manifest = mount.load_manifest()
        result = mount.unmount_one(self.skill, harness, manifest)
        mount.save_manifest(manifest)
        return result

    def test_default_harness_selection(self):
        self.assertEqual(mount.select_harnesses([]), ["alpha"])           # beta 的上级目录还不存在
        self.roots["beta"].parent.mkdir(parents=True)
        self.assertEqual(mount.select_harnesses([]), ["alpha", "beta"])  # beta 装了就纳入
        self.assertEqual(mount.select_harnesses(["gamma"]), ["gamma"])
        with self.assertRaises(SystemExit):
            mount.select_harnesses(["nope"])

    def test_link_mount_is_idempotent_and_recorded(self):
        self.assertEqual(self.mount("alpha"), "已联接")
        link = self.roots["alpha"] / "demo-skill"
        self.assertTrue(mount.is_link(link))
        self.assertTrue((link / "SKILL.md").is_file())
        self.assertEqual(self.mount("alpha"), "已是联接")
        self.assertEqual(mount.load_manifest()["mounts"][str(link)]["mode"], "link")

    def test_link_sees_source_changes(self):
        self.mount("alpha")
        (self.skill / "NEW.md").write_text("x", encoding="utf-8")
        self.assertTrue((self.roots["alpha"] / "demo-skill" / "NEW.md").is_file())

    def test_unmount_link_keeps_source(self):
        self.mount("alpha")
        self.assertEqual(self.unmount("alpha"), "已卸载（联接）")
        self.assertFalse((self.roots["alpha"] / "demo-skill").exists())
        self.assertTrue((self.skill / "SKILL.md").is_file())
        self.assertEqual(mount.load_manifest()["mounts"], {})

    def test_copy_mount_and_unmount(self):
        self.assertEqual(self.mount("alpha", "copy"), "已复制")
        target = self.roots["alpha"] / "demo-skill"
        self.assertFalse(mount.is_link(target))
        self.assertTrue((target / "scripts" / "a.py").is_file())
        (self.skill / "scripts" / "a.py").write_text("print(2)\n", encoding="utf-8")
        self.assertEqual(self.mount("alpha", "copy"), "已复制")  # 重新复制，内容更新
        self.assertEqual((target / "scripts" / "a.py").read_text(), "print(2)\n")
        self.assertEqual(self.unmount("alpha"), "已卸载（副本）")
        self.assertFalse(target.exists())
        self.assertTrue((self.skill / "SKILL.md").is_file())

    def test_switch_between_modes(self):
        self.mount("alpha", "copy")
        self.assertEqual(self.mount("alpha", "link"), "已联接")
        self.assertTrue(mount.is_link(self.roots["alpha"] / "demo-skill"))
        self.assertEqual(self.mount("alpha", "copy"), "已复制")
        self.assertFalse(mount.is_link(self.roots["alpha"] / "demo-skill"))

    def test_foreign_directory_is_never_touched(self):
        target = self.roots["alpha"] / "demo-skill"
        target.mkdir(parents=True)
        (target / "keep.txt").write_text("mine", encoding="utf-8")
        self.assertIn("跳过", self.mount("alpha"))
        self.assertIn("跳过", self.mount("alpha", "copy"))
        self.assertIn("跳过", self.unmount("alpha"))
        self.assertEqual((target / "keep.txt").read_text(), "mine")

    def test_foreign_link_is_never_touched(self):
        other = self.home / "elsewhere"
        other.mkdir(parents=True)
        target = self.roots["alpha"] / "demo-skill"
        target.parent.mkdir(parents=True)
        mount.make_link(other, target)
        self.assertIn("跳过", self.mount("alpha"))
        self.assertTrue(mount.resolves_to(target, other))

    def test_recorded_copy_that_changed_is_not_deleted(self):
        self.mount("alpha", "copy")
        target = self.roots["alpha"] / "demo-skill"
        (target / "SKILL.md").write_text("---\nname: someone-else\ndescription: x\n---\n", encoding="utf-8")
        self.assertIn("跳过", self.unmount("alpha"))
        self.assertTrue(target.exists())

    def test_unmount_without_mount_is_harmless(self):
        self.roots["gamma"].mkdir(parents=True)
        self.assertEqual(self.unmount("gamma"), "未挂载")

    def test_run_mount_reports_and_persists(self):
        import io
        from contextlib import redirect_stdout
        args = mock.Mock(harness=None, skill=None, mode="link")
        buf = io.StringIO()
        with redirect_stdout(buf):
            self.assertEqual(mount.run_mount(args, keep_modes=False), 0)
        self.assertIn("alpha", buf.getvalue())
        self.assertTrue(mount.is_link(self.roots["alpha"] / "demo-skill"))
        self.assertEqual(len(mount.load_manifest()["mounts"]), 1)
        with redirect_stdout(io.StringIO()):
            mount.run_mount(args, keep_modes=True)   # sync：幂等
        self.assertEqual(len(mount.load_manifest()["mounts"]), 1)
        args.skill = ["missing-skill"]
        with self.assertRaises(SystemExit):
            mount.run_mount(args, keep_modes=False)


if __name__ == "__main__":
    unittest.main()
