"""주기 조회 인수 테스트 (BDD: Given 택배사 응답 / When 스케줄러가 조회하면 / Then DB 갱신 여부).

실행: python -m unittest discover -s tests -v
"""
import sys
import types
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

import flaskfarm_stub  # noqa: E402
import samples  # noqa: E402
from test_carriers import FakeScraper  # noqa: E402

SITES = ("대한통운", "경동택배", "한진택배", "우체국택배", "롯데택배", "로젠택배")


def run_scrap(responses):
    settings = {f"use_site_{s}": "False" for s in SITES}
    settings.update({"use_site_대한통운": "True", "tracking_no_대한통운": "1234",
                     "use_delivery_tracking_alarm": "False"})
    mod_basic = flaskfarm_stub.load("mod_basic", settings)
    updates = []
    mod_basic.ModelItem.update = classmethod(lambda cls, data: updates.append(data) or {"code": "skip"})
    mod_basic.cloudscraper.create_scraper = lambda: FakeScraper(responses)
    mod_basic.ModuleBasic(mod_basic.P).scrap_items()
    return updates


class ScrapTest(unittest.TestCase):
    def test_given_empty_responses_then_db_is_not_touched(self):
        with self.assertLogs(flaskfarm_stub.LOGGER_NAME, "WARNING"):
            updates = run_scrap({"Waybil": samples.CJ_EMPTY, "DetailList": samples.CJ_EMPTY})
        self.assertEqual(updates, [])

    def test_given_valid_responses_then_db_gets_latest_status(self):
        updates = run_scrap({"Waybil": samples.CJ_SUMMARY, "DetailList": samples.CJ_TRACKING})
        self.assertEqual(len(updates), 1)
        self.assertEqual(updates[0]["status"], "배송완료")
        self.assertEqual(updates[0]["title"], "운동화")



def run_scrap_with_model(responses, site, stored):
    """실제 model.update()와 알림 경로로 한 번 조회한다. stored: DB에 이미 있는 항목 목록."""
    settings = {f"use_site_{s}": "False" for s in SITES}
    settings.update({f"use_site_{site}": "True", f"tracking_no_{site}": "1234",
                     "use_delivery_tracking_alarm": "True", "alarm_message_template": "",
                     "alarm_message_template_start": "", "alarm_message_template_end": ""})
    mod_basic = flaskfarm_stub.load("mod_basic", settings)
    mod_basic.ModelItem.get_by_track_no = classmethod(lambda cls, track_no, site_name=None: stored)
    mod_basic.cloudscraper.create_scraper = lambda: FakeScraper(responses)
    mod_basic.ModuleBasic(mod_basic.P).scrap_items()
    return flaskfarm_stub.FakeToolNotify.sent


class ScrapWithModelTest(unittest.TestCase):
    def test_given_known_status_and_empty_tracking_then_status_kept_without_notification(self):
        item = types.SimpleNamespace(site_name="대한통운", title="운동화", track_no="1234", status="배송출발",
                                     datetime=None, alarm_status=False, tracking_location="",
                                     save=lambda: None)
        sent = run_scrap_with_model({"Waybil": samples.CJ_SUMMARY, "DetailList": samples.CJ_EMPTY},
                                    "대한통운", [item])
        self.assertEqual(item.status, "배송출발")
        self.assertEqual(sent, [])

    def test_given_new_item_without_status_then_registered_as_unknown(self):
        sent = run_scrap_with_model({"Waybil": samples.CJ_SUMMARY, "DetailList": samples.CJ_EMPTY},
                                    "대한통운", [])
        saved = flaskfarm_stub.FakeModelBase.saved
        self.assertEqual([i.status for i in saved], ["상태정보없음"])
        self.assertEqual(len(sent), 1)

    def test_given_unparsable_time_then_no_current_time_and_no_none_in_message(self):
        with self.assertLogs(flaskfarm_stub.LOGGER_NAME, "WARNING"):
            sent = run_scrap_with_model({"hanjin": samples.HANJIN_HTML.format(date="2026-13-45")},
                                        "한진택배", [])
        saved = flaskfarm_stub.FakeModelBase.saved
        self.assertEqual(len(saved), 1)
        self.assertIsNone(saved[0].datetime)
        self.assertEqual(len(sent), 1)
        self.assertNotIn("None", sent[0])

    def test_given_unparsable_json_time_then_item_still_saved_without_time(self):
        tracking = {"data": {"svcOutList": [
            {"workDt": "2026/12/20", "workHms": "15:30:00.0", "crgStDnm": "배송출발", "branNm": "부산"}]}}
        with self.assertLogs(flaskfarm_stub.LOGGER_NAME, "WARNING"):
            run_scrap_with_model({"Waybil": samples.CJ_SUMMARY, "DetailList": tracking}, "대한통운", [])
        saved = flaskfarm_stub.FakeModelBase.saved
        self.assertEqual([(i.status, i.datetime) for i in saved], [("배송출발", None)])


if __name__ == "__main__":
    unittest.main()
