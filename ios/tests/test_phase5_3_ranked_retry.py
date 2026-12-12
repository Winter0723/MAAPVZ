"""Verify same-level ranked retry does not take a free-floating menu or a paid skip."""
import json
from pathlib import Path
import subprocess
import sys
import unittest
import numpy as np
from unittest.mock import patch
from ios.tools import phase5_3_ranked149 as h

ROOT=Path(__file__).resolve().parents[2]


class RankedRetryTests(unittest.TestCase):
    def test_single_level_isolation(self):
        run="20261212-140803-470527"
        p=subprocess.run([sys.executable,"-B","-X","utf8","ios/tools/phase5_3_ranked149.py",
                          "--retry-failed","65","--checkpoint-run",run],
                         cwd=ROOT,capture_output=True,encoding="utf-8",timeout=20)
        self.assertEqual(p.returncode,0,p.stderr)
        o=json.loads(p.stdout)[0]["override"]
        self.assertEqual(o[h.LOAD]["custom_action_param"]["起始关卡"],65)
        self.assertEqual(o[h.LOAD]["next"],[h.BEGIN])
        self.assertEqual(o[h.BEGIN]["max_hit"],1)
        self.assertEqual(o[h.BEGIN]["expected"],["^开始挑战$"])
        self.assertGreater(o[h.BEGIN]["roi"][0],920)
        self.assertFalse(o[h.RETRY_PLAN]["custom_action_param"]["计数"])
        for n in (*h.SETTLE,h.ADV,h.DEFEAT,h.BACK):
            self.assertEqual((o[n]["action"],o[n]["next"]),("DoNothing",[]))
        for n in h.STRICT_OFF:
            self.assertFalse(o[n]["enabled"])

    def test_green_button_and_title(self):
        img=np.zeros((720,1558,3),dtype=np.uint8)
        with patch.object(h,"ocr",return_value=True) as o:
            self.assertFalse(h.ranked_failed_menu(None,img,65))
            self.assertEqual(o.call_count,0)
            img[617:671,997:1204,1]=255
            self.assertTrue(h.ranked_failed_menu(None,img,65))
            self.assertEqual(o.call_count,5)
            central=o.call_args_list[1].args[-1]
            self.assertIn("65",central)
            self.assertNotIn("sS]",central)
        with patch.object(h,"ocr",side_effect=[True,False]):
            self.assertFalse(h.ranked_failed_menu(None,img,65))

if __name__=="__main__":
    unittest.main()

