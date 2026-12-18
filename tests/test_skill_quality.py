import json, pathlib, re, unittest
ROOT=pathlib.Path(__file__).resolve().parents[1]
class SkillQualityTests(unittest.TestCase):
 def test_skill_metadata_and_sections(self):
  files=sorted((ROOT/"skills").glob("*/SKILL.md")); self.assertGreaterEqual(len(files),18); names=set()
  for path in files:
   text=path.read_text(encoding="utf-8"); self.assertTrue(text.startswith("---\n"),path)
   meta=dict(line.split(":",1) for line in text.split("---",2)[1].splitlines() if ":" in line)
   name=meta.get("name","").strip(); self.assertEqual(name,path.parent.name); self.assertNotIn(name,names); names.add(name)
   self.assertRegex(meta.get("version","").strip(),r"^\d+\.\d+\.\d+$")
   self.assertIn(meta.get("status","").strip(),{"draft","reviewed","validated","stable","deprecated"})
   body=text.split("---",2)[2].lower()
   for section in ("purpose","workflow","validation"): self.assertRegex(body,rf"(?m)^#+\s+.*{section}.*$")
 def test_source_registry(self):
  rows=json.loads((ROOT/"sources/official-sources.json").read_text(encoding="utf-8")); self.assertGreaterEqual(len(rows),10); ids=set()
  for row in rows:
   self.assertNotIn(row["id"],ids); ids.add(row["id"]); self.assertTrue(row["url"].startswith("https://")); self.assertTrue(row["supports"])
if __name__=="__main__": unittest.main()
