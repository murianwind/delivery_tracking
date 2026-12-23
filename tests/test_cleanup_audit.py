"""정리 인수 테스트 (BDD: Given 택배사 목록·소스 / When 모듈을 만들거나 읽으면 / Then 결과).

- 택배사별 설정 키와 조회 대상은 CARRIERS 하나에서 만든다 (#25)
- 설정 화면에 쓰이지 않는 웹 푸시·핫딜 스크립트가 없다 (#26)
- 쓰지 않는 임포트와 설정 키가 없다 (#28)

실행: python -m unittest discover -s tests -v
"""
import ast
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

import flaskfarm_stub  # noqa: E402
import samples  # noqa: E402
from test_carriers import FakeScraper  # noqa: E402

ROOT = Path(__file__).resolve().parents[1]


class CarrierListTest(unittest.TestCase):
    def test_given_carriers_then_setting_keys_made_for_each(self):
        mod_basic = flaskfarm_stub.load("mod_basic", {})
        db_default = mod_basic.ModuleBasic(mod_basic.P).db_default
        for name in mod_basic.CARRIERS:
            with self.subTest(carrier=name):
                self.assertEqual(db_default[f"use_site_{name}"], "True")
                self.assertEqual(db_default[f"tracking_no_{name}"], "")
        site_keys = {k for k in db_default if k.startswith(("use_site_", "tracking_no_"))}
        self.assertEqual(len(site_keys), 2 * len(mod_basic.CARRIERS))

    def test_given_new_carrier_added_to_carriers_then_settings_and_scheduler_include_it(self):
        mod_basic = flaskfarm_stub.load("mod_basic", {})
        mod_basic.CARRIERS["새택배"] = mod_basic.CARRIERS["대한통운"]
        module = mod_basic.ModuleBasic(mod_basic.P)
        self.assertIn("use_site_새택배", module.db_default)
        self.assertIn("tracking_no_새택배", module.db_default)
        mod_basic.P.ModelSetting.values.update(
            {f"use_site_{name}": "False" for name in mod_basic.CARRIERS})
        mod_basic.P.ModelSetting.values.update(
            {"use_site_새택배": "True", "tracking_no_새택배": "1234", "use_delivery_tracking_alarm": "False"})
        updates = []
        mod_basic.ModelItem.update = classmethod(lambda cls, data: updates.append(data) or {"code": "skip"})
        mod_basic.cloudscraper.create_scraper = lambda: FakeScraper(
            {"Waybil": samples.CJ_SUMMARY, "DetailList": samples.CJ_TRACKING})
        module.scrap_items()
        self.assertEqual([u["site_name"] for u in updates], ["새택배"])

    def test_given_carrier_with_underscore_name_then_still_checked(self):
        mod_basic = flaskfarm_stub.load("mod_basic", {})
        mod_basic.CARRIERS["A_택배"] = mod_basic.CARRIERS["대한통운"]
        module = mod_basic.ModuleBasic(mod_basic.P)
        mod_basic.P.ModelSetting.values.update(
            {f"use_site_{name}": "False" for name in mod_basic.CARRIERS})
        mod_basic.P.ModelSetting.values.update(
            {"use_site_A_택배": "True", "tracking_no_A_택배": "1234", "use_delivery_tracking_alarm": "False"})
        updates = []
        mod_basic.ModelItem.update = classmethod(lambda cls, data: updates.append(data) or {"code": "skip"})
        mod_basic.cloudscraper.create_scraper = lambda: FakeScraper(
            {"Waybil": samples.CJ_SUMMARY, "DetailList": samples.CJ_TRACKING})
        module.scrap_items()
        self.assertEqual([u["site_name"] for u in updates], ["A_택배"])


class DeadCodeTest(unittest.TestCase):
    def test_given_setting_template_then_no_web_push_or_hotdeal_script(self):
        text = (ROOT / "templates" / "delivery_tracking_basic_setting.html").read_text(encoding="utf-8")
        for word in ("urlBase64ToUint8Array", "registerServiceWorker", "service-worker.js",
                     "use_hotdeal", "use_delivery_tracking'", "#use_delivery_tracking)", "btnWebPush",
                     "btnAllowWebPushThisDevice"):
            with self.subTest(word=word):
                self.assertNotIn(word, text)
        self.assertIn("div_setting_", text)

    def test_given_model_then_only_desc_imported_from_sqlalchemy(self):
        tree = ast.parse((ROOT / "model.py").read_text(encoding="utf-8"))
        names = [alias.name for node in ast.walk(tree)
                 if isinstance(node, ast.ImportFrom) and node.module == "sqlalchemy"
                 for alias in node.names]
        self.assertEqual(names, ["desc"])

    def test_given_db_default_then_no_unused_notify_mode(self):
        mod_basic = flaskfarm_stub.load("mod_basic", {})
        self.assertNotIn("notify_mode", mod_basic.ModuleBasic(mod_basic.P).db_default)


if __name__ == "__main__":
    unittest.main()
