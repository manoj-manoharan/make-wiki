import base64
import hashlib
import json
from pathlib import Path
import re
import subprocess
import sys
from tempfile import TemporaryDirectory
import unittest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))
import build
import reformat


class Wiki(unittest.TestCase):
    def setUp(self):
        temp = TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.tmp = Path(temp.name)
        self.source = "A & B\r\n\r\n</script>\n```\n# Heading\n" + "α" * 1540
        (self.tmp / "raw.txt").write_bytes(self.source.encode())
        self.input = self.tmp / "input.json"
        self.input.write_text(json.dumps({"purpose": "Find B", "texts": [
            {"title": "A", "path": "raw.txt"}, {"title": "B", "text": "Beta"}]}))
        self.plan = [
            dict(id="home", title="Home", body="[A](a) and [B](b)", sources=["1.1", "2.1"]),
            dict(id="a", title="A", body="[See B](b)", sources=["1.2"]),
            dict(id="b", title="B", body="Beta", sources=["2.1"])]
        self.data = build.read_inputs(self.input)
        self.data["nodes"] = build.validate(self.plan, self.data)

    def test_graph(self):
        self.assertEqual(list(build.outline(self.data["nodes"])),
                         [("home", []), ("a", ["home"]), ("b", ["home"])])
        for changes in [dict(body="[Cycle](home)"), dict(body="[Broken](missing)"),
                        dict(sources=[]), dict(sources=["3.1"]), dict(id="../bad"),
                        dict(id="home"), dict(id="original")]:
            with self.subTest(changes=changes), self.assertRaises(ValueError):
                build.validate(self.plan[:2]+[dict(self.plan[-1], **changes)], self.data)
        with self.assertRaises(ValueError):
            build.validate(self.plan + [dict(self.plan[2], id="lost")], self.data)

    def test_outputs(self):
        page = self.tmp / "out.html"
        build.export(self.data, page, "html")
        with self.assertRaises(ValueError):
            build.export(self.data, page, "html")
        restored = reformat.extract(page)
        self.assertEqual(restored, self.data)
        self.assertEqual("".join(restored["texts"][0]["sections"]), self.source)
        text = build.render_markdown(restored)
        self.assertIn("````text\n</script>", text)
        self.assertLess(text.index("# Original texts"), text.index("</script>"))
        self.assertIn("[§ 1.2](#s1-2)", text)
        self.assertIn('id="s1-2"', text)
        repo = self.tmp / "wiki"
        build.export(restored, repo, "git")
        self.assertEqual((repo/"sources/1.txt").read_bytes(), self.source.encode())
        self.assertIn("[See B](../pages/b.md)", (repo/"pages/a.md").read_text())
        for file in repo.rglob("*.md"):
            if file.parent.name == "sources":
                continue
            for target in re.findall(r"\]\(([^)]+)\)", file.read_text()):
                name, _, anchor = target.partition("#")
                linked = file.parent / name
                self.assertTrue(linked.exists(), target)
                if anchor:
                    self.assertIn(f'id="{anchor}"', linked.read_text())
        for cmd in (["status", "--porcelain"], ["remote"]):
            self.assertFalse(subprocess.check_output(["git", *cmd], cwd=repo, timeout=5))

    def test_presets(self):
        preset = self.tmp / "review.json"
        config = build.settings(dict(build.load(self.input), wiki_type="comparison", audience="analysts"))
        build.write_preset(preset, config)
        self.assertFalse({"purpose", "texts"} & build.load(preset).keys())
        next_path = self.tmp / "intent.json"
        build.write_preset(next_path, config, True)
        saved = build.load(next_path)
        overridden = build.settings({"format": "git", "purpose": "New"}, saved)
        self.assertEqual(overridden["purpose"], "New")
        self.assertEqual(overridden["audience"], "analysts")
        self.assertEqual(build.load(next_path)["format"], "html")
        self.assertEqual(build.settings({}, saved)["purpose"], "Find B")
        with self.assertRaises(ValueError):
            build.settings({"wiki_type":"custom"})
        self.assertEqual(build.settings({"wiki_type":"custom","structure":"Group by author"})["structure"],
                         "Group by author")

    def test_examples(self):
        here = ROOT / "examples/apollo-13"
        source = build.read_inputs(here/"input.json")
        self.assertEqual(len(source["texts"][0]["sections"]), 152)
        pdf = base64.b64decode(source["texts"][0]["pdf"])
        self.assertEqual(hashlib.sha256(pdf).hexdigest(),
                         "bfaba1243bc424e99465d01bb2ba1c8ca83617d7951fb70d9e22a92d771fb665")
        kinds = set(build.WIKI_TYPES) - {"auto", "custom"}
        self.assertEqual({p.stem for p in (here/"plans").glob("*.json")}, kinds)
        for kind in kinds:
            plan = here/f"plans/{kind}.json"
            data = reformat.extract(here/f"{kind}.html")
            self.assertEqual(data["purpose"], source["purpose"])
            self.assertEqual(data["wiki_type"], kind)
            self.assertTrue(data["texts"] == source["texts"])
            self.assertTrue(data["nodes"] == build.validate(build.load(plan), source, plan.parent))
            self.assertIn(f'href="{kind}.html"', (here/"index.html").read_text())


if __name__ == "__main__":
    unittest.main()
