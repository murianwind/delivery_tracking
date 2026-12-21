"""주기 조회 인수 테스트 (BDD: Given 택배사 응답 / When 스케줄러가 조회하면 / Then DB 갱신 여부).

실행: python -m unittest discover -s tests -v
"""
import sys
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


if __name__ == "__main__":
    unittest.main()
