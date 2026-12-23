"""조회 안전 인수 테스트 (BDD: Given 택배사·DB 상황 / When 조회·갱신하면 / Then 결과).

- 택배사 요청에는 항상 제한 시간이 붙는다 (#20)
- 목록 시간은 최신 배송 이벤트 시간을 먼저 쓴다 (#21)
- 완료된 송장번호가 설정에 다시 들어와도 지운다 (#22)
- DB 조회가 실패하면 새 항목으로 등록하지 않는다 (#29)

실행: python -m unittest discover -s tests -v
"""
import sys
import types
import unittest
from datetime import datetime
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

import flaskfarm_stub  # noqa: E402
import samples  # noqa: E402
from test_carriers import FakeScraper  # noqa: E402

SITES = ("대한통운", "경동택배", "한진택배", "우체국택배", "롯데택배", "로젠택배")

# 택배사별로 요약·추적 요청이 모두 응답을 받는 예시
RESPONSES = {
    "대한통운": {"Waybil": samples.CJ_SUMMARY, "DetailList": samples.CJ_TRACKING},
    "경동택배": {"kdexp": samples.KYUNGDONG},
    "한진택배": {"hanjin": samples.HANJIN_HTML.format(date="2026-12-20")},
    "우체국택배": {"epost": samples.EPOST_HTML},
    "롯데택배": {"lotteglogis": samples.LOTTE_HTML},
    "로젠택배": {"ilogen": samples.LOGEN_HTML},
}


class RecordingScraper(FakeScraper):
    """요청마다 넘어온 키워드 인자를 기록한다."""

    def __init__(self, responses):
        super().__init__(responses)
        self.calls = []

    def get(self, url, **kwargs):
        self.calls.append(("get", url, kwargs))
        return self._pick(url)

    def post(self, url, data=None, **kwargs):
        self.calls.append(("post", url, kwargs))
        return self._pick(url)


class TimeoutScraper:
    """연결만 잡고 응답하지 않는 서버처럼 제한 시간이 지나면 예외를 낸다."""

    def get(self, url, **kwargs):
        raise TimeoutError(f"timed out ({kwargs.get('timeout')})")

    def post(self, url, data=None, **kwargs):
        raise TimeoutError(f"timed out ({kwargs.get('timeout')})")


class RequestTimeoutTest(unittest.TestCase):
    def test_given_each_carrier_then_every_request_has_timeout(self):
        carriers = flaskfarm_stub.load("carriers")
        for name, responses in RESPONSES.items():
            with self.subTest(carrier=name):
                scraper = RecordingScraper(responses)
                carriers.CARRIERS[name]().track(scraper, "1234")
                self.assertTrue(scraper.calls)
                for method, url, kwargs in scraper.calls:
                    self.assertEqual(kwargs.get("timeout"), carriers.REQUEST_TIMEOUT, f"{method} {url}")

    def test_given_server_times_out_then_track_returns_none_with_warning(self):
        carriers = flaskfarm_stub.load("carriers")
        for name in RESPONSES:
            with self.subTest(carrier=name):
                with self.assertLogs(flaskfarm_stub.LOGGER_NAME, "WARNING") as logs:
                    info, tracking = carriers.CARRIERS[name]().track(TimeoutScraper(), "1234")
                self.assertIsNone(info)
                self.assertIsNone(tracking)
                self.assertIn("timed out", "\n".join(logs.output))

    def test_given_one_carrier_times_out_then_next_tracking_number_still_checked(self):
        settings = {f"use_site_{s}": "False" for s in SITES}
        settings.update({"use_site_대한통운": "True", "tracking_no_대한통운": "1111,2222",
                         "use_delivery_tracking_alarm": "False"})
        mod_basic = flaskfarm_stub.load("mod_basic", settings)
        updates = []
        mod_basic.ModelItem.update = classmethod(lambda cls, data: updates.append(data) or {"code": "skip"})
        scrapers = iter([TimeoutScraper(), FakeScraper(RESPONSES["대한통운"])])
        mod_basic.cloudscraper.create_scraper = lambda: next(scrapers)
        with self.assertLogs(flaskfarm_stub.LOGGER_NAME, "WARNING"):
            mod_basic.ModuleBasic(mod_basic.P).scrap_items()
        self.assertEqual([u["track_no"] for u in updates], ["2222"])


class LatestEventTimeTest(unittest.TestCase):
    def test_given_summary_time_differs_from_latest_event_then_latest_event_time_used(self):
        settings = {f"use_site_{s}": "False" for s in SITES}
        settings.update({"use_site_경동택배": "True", "tracking_no_경동택배": "1234",
                         "use_delivery_tracking_alarm": "False"})
        mod_basic = flaskfarm_stub.load("mod_basic", settings)
        updates = []
        mod_basic.ModelItem.update = classmethod(lambda cls, data: updates.append(data) or {"code": "skip"})
        mod_basic.cloudscraper.create_scraper = lambda: FakeScraper(RESPONSES["경동택배"])
        mod_basic.ModuleBasic(mod_basic.P).scrap_items()
        # 샘플의 요약 시간(pd_dt)은 첫 접수 시각 12-19 10:00, 최신 이벤트는 12-20 15:30 배송완료
        self.assertEqual(updates[0]["status"], "배송완료")
        self.assertEqual(updates[0]["datetime"], datetime(2026, 12, 20, 15, 30))


def stored_item(status, alarm_status=False):
    item = types.SimpleNamespace(site_name="대한통운", title="운동화", track_no="1234", status=status,
                                 datetime=datetime(2026, 12, 20, 15, 30), alarm_status=alarm_status,
                                 tracking_location="", saves=0)
    item.save = lambda: setattr(item, "saves", item.saves + 1)
    return item


def update_data(status):
    return {"site_name": "대한통운", "title": "운동화", "track_no": "1234", "status": status,
            "datetime": "2026-12-20 15:30", "tracking_location": "서울"}


def load_model(stored, tracking_no):
    model = flaskfarm_stub.load("model", {"tracking_no_대한통운": tracking_no})
    model.ModelItem.get_by_track_no = classmethod(lambda cls, track_no, site_name=None: stored)
    return model


class CompletedNumberReaddedTest(unittest.TestCase):
    def test_given_completed_number_back_in_settings_then_removed_without_notification(self):
        item = stored_item("배송완료", alarm_status=True)
        model = load_model([item], "1234,5678")
        result = model.ModelItem.update(update_data("배송완료"))
        self.assertEqual(result["code"], "skip")
        self.assertEqual(model.P.ModelSetting.get("tracking_no_대한통운"), "5678")

    def test_given_completed_number_not_in_settings_then_settings_unchanged(self):
        item = stored_item("배송완료", alarm_status=True)
        model = load_model([item], "5678")
        self.assertEqual(model.ModelItem.update(update_data("배송완료"))["code"], "skip")
        self.assertEqual(model.P.ModelSetting.get("tracking_no_대한통운"), "5678")


    def test_given_manually_completed_number_back_and_carrier_delivered_then_removed_without_notification(self):
        item = stored_item("배송이 완료되었습니다. (수동 처리)", alarm_status=True)
        model = load_model([item], "1234,5678")
        result = model.ModelItem.update(update_data("배송완료"))
        self.assertEqual(result["code"], "skip")
        self.assertEqual(item.status, "배송이 완료되었습니다. (수동 처리)")
        self.assertEqual(model.P.ModelSetting.get("tracking_no_대한통운"), "5678")

    def test_given_manually_completed_number_back_and_carrier_in_transit_then_kept_completed(self):
        item = stored_item("배송이 완료되었습니다. (수동 처리)", alarm_status=True)
        model = load_model([item], "1234,5678")
        result = model.ModelItem.update(update_data("배송출발"))
        self.assertEqual(result["code"], "skip")
        self.assertEqual(item.status, "배송이 완료되었습니다. (수동 처리)")
        self.assertTrue(item.alarm_status)
        self.assertEqual(item.saves, 0)
        self.assertEqual(model.P.ModelSetting.get("tracking_no_대한통운"), "5678")

    def test_given_completed_number_back_and_status_unknown_then_removed(self):
        item = stored_item("배송완료", alarm_status=True)
        model = load_model([item], "1234,5678")
        self.assertEqual(model.ModelItem.update(update_data("상태정보없음"))["code"], "skip")
        self.assertEqual(model.P.ModelSetting.get("tracking_no_대한통운"), "5678")

    def test_given_manually_completed_number_back_then_scheduler_sends_no_notification(self):
        item = stored_item("배송이 완료되었습니다. (수동 처리)", alarm_status=True)
        settings = {f"use_site_{s}": "False" for s in SITES}
        settings.update({"use_site_대한통운": "True", "tracking_no_대한통운": "1234",
                         "use_delivery_tracking_alarm": "True", "alarm_message_template": "",
                         "alarm_message_template_end": ""})
        mod_basic = flaskfarm_stub.load("mod_basic", settings)
        mod_basic.ModelItem.get_by_track_no = classmethod(lambda cls, track_no, site_name=None: [item])
        mod_basic.cloudscraper.create_scraper = lambda: FakeScraper(RESPONSES["대한통운"])
        mod_basic.ModuleBasic(mod_basic.P).scrap_items()
        self.assertEqual(flaskfarm_stub.FakeToolNotify.sent, [])
        self.assertEqual(mod_basic.P.ModelSetting.get("tracking_no_대한통운"), "")


class LookupFailureTest(unittest.TestCase):
    def test_given_db_lookup_fails_then_not_registered_as_new(self):
        model = load_model(None, "1234")
        result = model.ModelItem.update(update_data("배송출발"))
        self.assertEqual(result["code"], "skip")
        self.assertEqual(flaskfarm_stub.FakeModelBase.saved, [])

    def test_given_db_lookup_fails_then_no_start_notification(self):
        settings = {f"use_site_{s}": "False" for s in SITES}
        settings.update({"use_site_대한통운": "True", "tracking_no_대한통운": "1234",
                         "use_delivery_tracking_alarm": "True", "alarm_message_template_start": ""})
        mod_basic = flaskfarm_stub.load("mod_basic", settings)
        mod_basic.ModelItem.get_by_track_no = classmethod(lambda cls, track_no, site_name=None: None)
        mod_basic.cloudscraper.create_scraper = lambda: FakeScraper(RESPONSES["대한통운"])
        mod_basic.ModuleBasic(mod_basic.P).scrap_items()
        self.assertEqual(flaskfarm_stub.FakeToolNotify.sent, [])
        self.assertEqual(flaskfarm_stub.FakeModelBase.saved, [])

    def test_given_no_stored_item_then_registered_as_new(self):
        model = load_model([], "1234")
        self.assertEqual(model.ModelItem.update(update_data("배송출발"))["code"], "insert")
        self.assertEqual(len(flaskfarm_stub.FakeModelBase.saved), 1)


if __name__ == "__main__":
    unittest.main()
