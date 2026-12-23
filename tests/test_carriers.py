"""택배사 조회 인수 테스트 (BDD: Given 택배사 응답 / When 조회하면 / Then 요약·최신 상태).

네트워크 대신 tests/samples.py 의 응답 예시를 돌려주는 가짜 scraper 를 쓴다.
실행: python -m unittest discover -s tests -v
"""
import sys
import unittest
from datetime import datetime
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

import flaskfarm_stub  # noqa: E402
import samples  # noqa: E402


class FakeResponse:
    def __init__(self, body):
        self.body = body

    @property
    def text(self):
        return self.body

    def json(self):
        if isinstance(self.body, Exception):
            raise self.body
        return self.body


class FakeScraper:
    """URL에 들어 있는 글자로 응답을 고른다."""

    def __init__(self, responses):
        self.responses = responses

    def _pick(self, url):
        for part, body in self.responses.items():
            if part in url:
                return FakeResponse(body)
        raise AssertionError(f"예상하지 못한 요청: {url}")

    def get(self, url, **kwargs):
        return self._pick(url)

    def post(self, url, data=None, **kwargs):
        return self._pick(url)


def track(name, responses):
    carriers = flaskfarm_stub.load("carriers")
    return carriers.CARRIERS[name]().track(FakeScraper(responses), "1234")


class HtmlCarrierTest(unittest.TestCase):
    def test_given_hanjin_page_then_latest_event_without_tags(self):
        info, tracking = track("한진택배", {"hanjin": samples.HANJIN_HTML.format(date="2026-12-20")})
        self.assertEqual(info["item_name"], "운동화")
        self.assertEqual(info["datetime"], datetime(2026, 12, 20, 15, 30))
        self.assertEqual(tracking["tracking_status"], "고객님께 물품을 전달 하였습니다.")
        self.assertEqual(tracking["tracking_location"], "부산대리점")

    def test_given_epost_page_then_last_row_is_latest(self):
        info, tracking = track("우체국택배", {"epost": samples.EPOST_HTML})
        self.assertEqual(info["item_name"], "소포")
        self.assertEqual(tracking["tracking_status"], "배달완료")
        self.assertEqual(tracking["datetime"], datetime(2026, 12, 20, 15, 30))
        self.assertIn("부산우체국", tracking["tracking_location"])

    def test_given_lotte_page_then_first_row_is_latest(self):
        info, tracking = track("롯데택배", {"lotte": samples.LOTTE_HTML})
        self.assertEqual(info["status"], "배달완료")
        self.assertEqual(tracking["tracking_status"], "배달 완료")
        self.assertEqual(tracking["datetime"], datetime(2026, 12, 20, 15, 30))
        self.assertEqual(tracking["tracking_location"], "부산지점")

    def test_given_logen_page_then_last_row_is_latest(self):
        info, tracking = track("로젠택배", {"ilogen": samples.LOGEN_HTML})
        self.assertEqual(info["item_name"], "의류")
        self.assertEqual(info["datetime"], datetime(2026, 12, 20, 15, 30))
        self.assertEqual(tracking["tracking_status"].strip(), "배송완료")
        self.assertEqual(tracking["tracking_location"], "부산지점")

    def test_given_page_without_matches_then_none_and_one_warning(self):
        with self.assertLogs(flaskfarm_stub.LOGGER_NAME, "WARNING") as logs:
            info, tracking = track("롯데택배", {"lotte": "<html>조회 결과가 없습니다</html>"})
        self.assertIsNone(info)
        self.assertIsNone(tracking)
        self.assertEqual(len(logs.records), 1)


class JsonCarrierTest(unittest.TestCase):
    def test_given_cj_responses_then_summary_and_latest_event(self):
        info, tracking = track("대한통운", {"Waybil": samples.CJ_SUMMARY, "DetailList": samples.CJ_TRACKING})
        self.assertEqual(info["item_name"], "운동화")
        self.assertEqual(tracking["tracking_status"], "배송완료")
        self.assertEqual(tracking["datetime"], datetime(2026, 12, 20, 15, 30))
        self.assertEqual(tracking["tracking_location"], "부산")

    def test_given_kyungdong_response_then_summary_and_latest_event(self):
        info, tracking = track("경동택배", {"kdexp": samples.KYUNGDONG})
        self.assertEqual(info["item_name"], "의류")
        self.assertEqual(info["datetime"], datetime(2026, 12, 19, 10, 0))
        self.assertEqual(tracking["tracking_status"], "배송완료")
        self.assertEqual(tracking["datetime"], datetime(2026, 12, 20, 15, 30))

    def test_given_empty_json_responses_then_none_and_one_warning(self):
        cases = {
            "대한통운": {"Waybil": samples.CJ_EMPTY, "DetailList": samples.CJ_EMPTY},
            "경동택배": {"kdexp": samples.KYUNGDONG_EMPTY},
        }
        for name, responses in cases.items():
            with self.subTest(name):
                with self.assertLogs(flaskfarm_stub.LOGGER_NAME, "WARNING") as logs:
                    info, tracking = track(name, responses)
                self.assertIsNone(info)
                self.assertIsNone(tracking)
                self.assertEqual(len(logs.records), 1)

    def test_given_summary_only_then_tracking_is_none(self):
        info, tracking = track("대한통운", {"Waybil": samples.CJ_SUMMARY, "DetailList": samples.CJ_EMPTY})
        self.assertEqual(info["item_name"], "운동화")
        self.assertIsNone(tracking)

    def test_given_broken_json_then_none(self):
        with self.assertLogs(flaskfarm_stub.LOGGER_NAME, "WARNING"):
            info, tracking = track("경동택배", {"kdexp": ValueError("not json")})
        self.assertIsNone(info)
        self.assertIsNone(tracking)


class DatetimeParseTest(unittest.TestCase):
    def test_given_unparsable_date_then_none_and_warning(self):
        with self.assertLogs(flaskfarm_stub.LOGGER_NAME, "WARNING") as logs:
            info, _ = track("한진택배", {"hanjin": samples.HANJIN_HTML.format(date="2026-13-45")})
        self.assertIsNone(info["datetime"])
        self.assertTrue(any("2026-13-45" in r.getMessage() for r in logs.records))


    def test_given_unparsable_summary_time_then_none_and_tracking_time_kept(self):
        response = {"info": dict(samples.KYUNGDONG["info"], pd_dt="12월 19일 10시"),
                    "items": samples.KYUNGDONG["items"]}
        with self.assertLogs(flaskfarm_stub.LOGGER_NAME, "WARNING"):
            info, tracking = track("경동택배", {"kdexp": response})
        self.assertIsNone(info["datetime"])
        self.assertEqual(tracking["datetime"], datetime(2026, 12, 20, 15, 30))


if __name__ == "__main__":
    unittest.main()
