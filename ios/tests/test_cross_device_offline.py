"""Cross-device offline tests validating profile selection and strict status separation."""
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from ios.geometry import CoordinateProvider, LayoutProvider, Size, VerificationStatus


class CrossDeviceOfflineTests(unittest.TestCase):
    def test_profile_selection_and_status_separation(self):
        provider = LayoutProvider()
        cases = [
            (Size(960, 720), "tablet-classic", VerificationStatus.SIMULATED),
            (Size(1031, 720), "tablet-wide", VerificationStatus.SIMULATED),
            (Size(1036, 720), "tablet-wide", VerificationStatus.SIMULATED),
            (Size(1040, 720), "tablet-wide", VerificationStatus.SIMULATED),
            (Size(1045, 720), "tablet-wide", VerificationStatus.SIMULATED),
            (Size(1096, 720), "tablet-mini", VerificationStatus.SIMULATED),
            (Size(1103, 720), "tablet-mini", VerificationStatus.SIMULATED),
            (Size(1280, 720), "phone-classic", VerificationStatus.SIMULATED),
            (Size(1281, 720), "phone-classic", VerificationStatus.SIMULATED),
            (Size(1558, 720), "phone-wide", VerificationStatus.VERIFIED_LIVE),
            (Size(1559, 720), "phone-wide", VerificationStatus.SIMULATED),
            (Size(1560, 720), "phone-wide", VerificationStatus.SIMULATED),
            (Size(1561, 720), "phone-wide", VerificationStatus.SIMULATED),
            (Size(1563, 720), "phone-wide", VerificationStatus.SIMULATED),
            (Size(1564, 720), "phone-wide", VerificationStatus.SIMULATED),
            (Size(1565, 720), "phone-wide", VerificationStatus.SIMULATED),
            (Size(1440, 720), "phone-wide", VerificationStatus.SIMULATED),  # unknown width
        ]
        for size, expected_profile, expected_status in cases:
            with self.subTest(size=f"{size.w}x{size.h}"):
                snap = provider.resolve(size, "battle")
                self.assertEqual(snap.profile_name, expected_profile)
                self.assertEqual(snap.status, expected_status)
                coords = CoordinateProvider.resolve_coords(snap)
                camera = {"神器_初始化_相机复制", "神器_初始化_相机粘贴"}
                self.assertEqual(len(coords.keys() - camera), 97)
                x, y = coords["神器_初始化_神器位置"]
                cx_copy, cy_copy = coords["神器_初始化_相机复制"]
                cx_paste, cy_paste = coords["神器_初始化_相机粘贴"]
                self.assertLessEqual(abs(cx_copy - (x - 51)), 0 if size.w == 1558 else 1)
                self.assertEqual(cy_copy, y - 103)
                self.assertLessEqual(abs(cx_paste - (x + 47)), 0 if size.w == 1558 else 1)
                self.assertEqual(cy_paste, y - 110)
                for key, (x, y) in coords.items():
                    self.assertTrue(0 <= x < size.w and 0 <= y < size.h, (key, x, y, size))

    def test_runtime_points_match_their_scenes(self):
        provider = LayoutProvider()
        for w in (960, 1280, 1558, 1561, 1565):
            size = Size(w, 720)
            base = CoordinateProvider.resolve_coords(provider.resolve(size, "battle"))
            popup = CoordinateProvider.resolve_coords(provider.resolve(size, "battle", ("artifact_popup",)))
            selection = provider.resolve(size, "selection")
            for name in ("神器_初始化_相机复制", "神器_初始化_相机粘贴"):
                self.assertLessEqual(abs(popup[name][0] - base[name][0]), 1)
                self.assertEqual(popup[name][1], base[name][1])
            cancel = base["选卡_取消_槽3"]
            self.assertEqual(cancel, CoordinateProvider.resolve_coords(selection)["选卡_取消_槽3"])
            for slot in range(1, 9):
                x, y = base[f"槽{slot}切换形态"]
                self.assertEqual(y, base[f"slot_{slot}"][1])
                self.assertGreater(x, base[f"slot_{slot}"][0])
            self.assertLess(base["滑飞弹点位1"][0], base["滑飞弹点位2"][0])

    def test_all_upstream_coordinate_keys_present_and_in_bounds(self):
        import json
        coords_json = json.loads((ROOT / "agent/assets/resource/coords.json").read_text(encoding="utf-8"))
        provider = LayoutProvider()
        for w in (960, 1031, 1036, 1040, 1045, 1096, 1103, 1280, 1281,
                  1558, 1559, 1560, 1561, 1563, 1564, 1565, 1440):
            size = Size(w, 720)
            ios_coords = CoordinateProvider.resolve_coords(provider.resolve(size, "battle"))
            missing = [k for k in coords_json if k not in ios_coords]
            self.assertEqual(missing, [], f"Missing coords at {w}x720: {missing}")
            for k in coords_json:
                x, y = ios_coords[k]
                self.assertTrue(0 <= x < size.w and 0 <= y < size.h, (k, x, y, size))

        for name in ("battle.json", "selection.json", "artifact_popup.json"):
            data = json.loads((ROOT / "ios/profiles/phone-wide/scenes" / name).read_text(encoding="utf-8"))
            for k, v in data.get("points", {}).items():
                self.assertIsNotNone(v.get("ref_point"), f"{name}:{k} ref_point is null")
                self.assertNotEqual(v.get("status"), "unverified", f"{name}:{k} is unverified")


if __name__ == "__main__":
    unittest.main()
