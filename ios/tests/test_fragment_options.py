"""Check the two PI ordering paths with the stock fragment definitions, offline."""
import unittest
from copy import deepcopy
from pathlib import Path

from maa.resource import Resource

from ios.runner import ASSETS, CONFIG, Catalog, Session, Size


class FragmentOptions(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.catalog = Catalog(ASSETS / "interface.json", CONFIG)
        cls.session = Session(Path(__file__).parent)
        cls.size = Size(1558, 720)
        cls.overlay = cls.session.prepare_overrides(cls.size)

    def test_all_plant_choices_centered_without_changing_pi_recognition(self):
        colors = ["紫卡", "蓝卡", "绿卡", "白卡"]
        options = {"选择植物碎片_ref": colors + ["跳过可升阶植物"]}
        for color in colors:
            key = f"碎片挑战_{color}_ref"
            options[key] = [case["name"] for case in self.catalog.options[key]["cases"]]
        task = self.catalog.plan("fragment", {"tasks": {"碎片挑战(beta)": options}})[0]
        original = deepcopy(task.override)
        plants = [name for name in original if name.startswith("碎片挑战_检索")]
        self.assertEqual(len(plants), 55)
        self.assertEqual(original["碎片挑战_读描述_ref"]["custom_recognition"], "FragmentRankFilter")
        for width, x in ((960, 79), (1280, 239), (1558, 378)):
            with self.subTest(width=width):
                expected = deepcopy(original)
                for name in plants:
                    expected[name]["roi"] = [x, 531, 802, 53]
                changes = deepcopy(original)
                self.session.adapt_fragment_options(task.entry, Size(width, 720), changes)
                self.assertEqual(changes, expected)

    def test_preserves_upstream_ocr_adjustments(self):
        task = self.catalog.plan("fragment_daily", {})[0]
        node = task.override["碎片挑战_检索蒲公英_ref"]
        node["roi"] = [245, 530, 800, 50]
        self.session.adapt_fragment_options(task.entry, self.size, task.override)
        self.assertEqual(node["roi"], [384, 530, 800, 50])

    def test_daily_shortcut_and_empty_fragment_remain_distinct(self):
        daily, empty = self.catalog.plan(["fragment_daily", "fragment"], {})
        self.assertEqual(daily.entry, empty.entry)
        for task, count in ((daily, 11), (empty, 0)):
            self.session.adapt_fragment_options(task.entry, self.size, task.override)
            selected = [v for k, v in task.override.items() if k.startswith("碎片挑战_检索")]
            self.assertEqual(len(selected), count)
            self.assertTrue(all(v["roi"] == [378, 531, 802, 53] for v in selected))
            self.assertEqual("碎片挑战_未选目标_ref" in task.override, bool(count))

    def test_mxu_after_pi_only_patches_selected_ocr(self):
        # Maa exposes the same v2 node data in Resource and Context.
        resource = Resource()
        resource.use_cpu()
        self.assertTrue(resource.post_bundle(ASSETS / "resource").wait().succeeded)
        task = self.catalog.plan("fragment", {"tasks": {"碎片挑战(beta)": {
            "选择植物碎片_ref": ["紫卡", "跳过可升阶植物"], "碎片挑战_紫卡_ref": ["蒲公英"]
        }}})[0]
        self.assertTrue(resource.override_pipeline(task.override))
        selected = "碎片挑战_检索蒲公英_ref"
        skipped = "碎片挑战_检索烈焰菇_ref"
        rank = "碎片挑战_读描述_ref"
        before = {k: resource.get_node_data(k)["recognition"] for k in (selected, skipped, rank)}
        self.assertEqual(before[selected]["param"]["roi"], [239, 531, 802, 53])
        self.assertEqual(before[skipped]["type"], "Or")
        self.assertEqual(before[rank]["type"], "Custom")
        changes = deepcopy(self.overlay)
        self.session.adapt_fragment_options(task.entry, self.size, changes, resource)
        self.assertEqual(changes[selected], {"roi": [378, 531, 802, 53]})
        self.assertNotIn(skipped, changes)
        self.assertNotIn(rank, changes)
        self.assertTrue(resource.override_pipeline(changes))
        before[selected]["param"]["roi"] = [378, 531, 802, 53]
        for name, expected in before.items():
            self.assertEqual(resource.get_node_data(name)["recognition"], expected)
