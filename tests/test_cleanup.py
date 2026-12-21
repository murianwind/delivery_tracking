"""정리 항목 인수 테스트 (BDD: Given 설정·명령 / When 처리하면 / Then 결과).

실행: python -m unittest discover -s tests -v
"""
import sys
import types
import unittest
from unittest import mock
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(Path(__file__).resolve().parent))
sys.path.insert(0, str(ROOT))

import flaskfarm_stub  # noqa: E402
from text_utils import split_track_nos  # noqa: E402


class SplitTrackNosTest(unittest.TestCase):
    def test_given_setting_text_then_numbers_without_blanks(self):
        cases = {"": [], None: [], "1234": ["1234"], " 12 34 , 5678,,": ["1234", "5678"], ",": []}
        for raw, expected in cases.items():
            with self.subTest(raw=raw):
                self.assertEqual(split_track_nos(raw), expected)


def stored_item(id=1, track_no="1234"):
    return types.SimpleNamespace(id=id, site_name="대한통운", title="운동화", track_no=track_no,
                                 status="배송중", alarm_status=False, save=lambda: None)


class RemoveTrackingNoTest(unittest.TestCase):
    def load(self, tracking_no):
        settings = {} if tracking_no is None else {"tracking_no_대한통운": tracking_no}
        model = flaskfarm_stub.load("model", settings)
        return model

    def test_given_manual_complete_then_number_removed_from_setting(self):
        model = self.load("1234, 5678")
        model.ModelItem.get_by_id = classmethod(lambda cls, id: [stored_item()])
        self.assertEqual(model.ModelItem.mark_complete(1)["ret"], "success")
        self.assertEqual(model.P.ModelSetting.get("tracking_no_대한통운"), "5678")

    def test_given_manual_complete_for_unlisted_number_then_setting_unchanged(self):
        model = self.load("5678")
        model.ModelItem.get_by_id = classmethod(lambda cls, id: [stored_item()])
        model.ModelItem.mark_complete(1)
        self.assertEqual(model.P.ModelSetting.get("tracking_no_대한통운"), "5678")

    def test_given_empty_setting_then_no_warning_and_setting_unchanged(self):
        model = self.load("")
        model.ModelItem.get_by_id = classmethod(lambda cls, id: [stored_item()])
        with self.assertNoLogs(flaskfarm_stub.LOGGER_NAME, "WARNING"):
            self.assertEqual(model.ModelItem.mark_complete(1)["ret"], "success")
        self.assertEqual(model.P.ModelSetting.get("tracking_no_대한통운"), "")

    def test_given_missing_setting_key_then_warns_and_still_completes(self):
        model = self.load(None)
        item = stored_item()
        model.ModelItem.get_by_id = classmethod(lambda cls, id: [item])
        with self.assertLogs(flaskfarm_stub.LOGGER_NAME, "WARNING"):
            self.assertEqual(model.ModelItem.mark_complete(1)["ret"], "success")
        self.assertTrue(item.alarm_status)


class TestCommandTest(unittest.TestCase):
    def test_given_test_command_then_no_dummy_payload(self):
        mod_basic = flaskfarm_stub.load("mod_basic")
        ret = mod_basic.ModuleBasic(mod_basic.P).process_command("test", "", "", "", None)
        self.assertNotIn("data", ret)
        self.assertNotIn("title", ret)


class RequirementsTest(unittest.TestCase):
    def test_given_requirements_then_cloudscraper_has_lower_and_upper_bound(self):
        lines = (ROOT / "requirements.txt").read_text(encoding="utf-8").splitlines()
        spec = next(line for line in lines if line.strip().startswith("cloudscraper"))
        self.assertRegex(spec, r">=\s*1\.2\.71")
        self.assertRegex(spec, r"<\s*2")



class AutoInstallTest(unittest.TestCase):
    """__init__.py: cloudscraper 가 없을 때만 requirements.txt 로 설치한다."""

    def run_init(self, cloudscraper_module):
        path = ROOT / "__init__.py"
        code = compile(path.read_text(encoding="utf-8"), str(path), "exec")
        with mock.patch.dict(sys.modules, {"cloudscraper": cloudscraper_module}), \
                mock.patch("subprocess.run") as run:
            exec(code, {"__file__": str(path), "__name__": "plugin_init_under_test"})
        return run

    def test_given_cloudscraper_missing_then_installs_from_requirements_once(self):
        run = self.run_init(None)  # sys.modules 값이 None 이면 import 가 ImportError 를 낸다
        run.assert_called_once()
        self.assertEqual(run.call_args.args[0],
                         [sys.executable, "-m", "pip", "install", "-r", str(ROOT / "requirements.txt")])

    def test_given_cloudscraper_installed_then_no_install(self):
        run = self.run_init(types.SimpleNamespace())
        run.assert_not_called()

if __name__ == "__main__":
    unittest.main()
