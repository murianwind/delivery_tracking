"""배송 완료 판정 인수 테스트 (BDD: Given 택배사 상태 문구 / When 완료인지 판정하면 / Then 결과).

실행: python -m unittest discover -s tests -v
"""
import sys
import types
import unittest
from datetime import datetime
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

import flaskfarm_stub  # noqa: E402
from text_utils import is_delivered  # noqa: E402

DELIVERED = ["배송완료", "배달완료", "배달 완료", "<strong>배송완료</strong>하였습니다.",
             "고객님께 물품을 전달 하였습니다.", "배송이 완료되었습니다.", "배달이 완료되었습니다."]
IN_TRANSIT = ["집화완료", "집하완료", "상차완료", "간선하차완료", "접수완료", "배송출발",
              "배달준비", "상품 이동중", "", "   ", None]


class IsDeliveredTest(unittest.TestCase):
    def test_given_delivered_phrases_then_true(self):
        for status in DELIVERED:
            with self.subTest(status=status):
                self.assertTrue(is_delivered(status))

    def test_given_in_transit_phrases_then_false(self):
        for status in IN_TRANSIT:
            with self.subTest(status=status):
                self.assertFalse(is_delivered(status))


def load_model(stored, tracking_no="1234,5678"):
    model = flaskfarm_stub.load("model", {"tracking_no_대한통운": tracking_no})
    model.ModelItem.get_by_track_no = classmethod(lambda cls, track_no, site_name=None: stored)
    return model


def stored_item(status):
    item = types.SimpleNamespace(site_name="대한통운", title="운동화", track_no="1234", status=status,
                                 datetime=None, alarm_status=False, tracking_location="", saves=0)
    item.save = lambda: setattr(item, "saves", item.saves + 1)
    return item


def update_data(status):
    return {"site_name": "대한통운", "title": "운동화", "track_no": "1234", "status": status,
            "datetime": "2026-12-20 15:30", "tracking_location": "서울"}


class UpdateCompletionTest(unittest.TestCase):
    def test_given_intermediate_complete_phrase_then_keeps_tracking(self):
        item = stored_item("집화처리")
        model = load_model([item])
        result = model.ModelItem.update(update_data("상차완료"))
        self.assertEqual(result["code"], "update")
        self.assertFalse(item.alarm_status)
        self.assertEqual(model.P.ModelSetting.get("tracking_no_대한통운"), "1234,5678")

    def test_given_delivered_phrase_then_completes_and_stops_tracking(self):
        item = stored_item("배송출발")
        model = load_model([item])
        result = model.ModelItem.update(update_data("배달 완료"))
        self.assertEqual(result["code"], "remove")
        self.assertTrue(item.alarm_status)
        self.assertEqual(model.P.ModelSetting.get("tracking_no_대한통운"), "5678")

    def test_given_already_completed_same_status_then_skip(self):
        item = stored_item("배송완료")
        item.alarm_status = True
        model = load_model([item])
        self.assertEqual(model.ModelItem.update(update_data("배송완료"))["code"], "skip")


    def test_given_same_status_and_missing_time_then_time_filled_without_notification(self):
        item = stored_item("배송출발")
        model = load_model([item])
        result = model.ModelItem.update(update_data("배송출발"))
        self.assertEqual(result["code"], "skip")
        self.assertEqual(item.datetime, datetime(2026, 12, 20, 15, 30))
        self.assertEqual(item.saves, 1)

    def test_given_completed_item_with_missing_time_then_time_filled_and_skip(self):
        item = stored_item("배송완료")
        item.alarm_status = True
        model = load_model([item])
        result = model.ModelItem.update(update_data("배송완료"))
        self.assertEqual(result["code"], "skip")
        self.assertEqual(item.datetime, datetime(2026, 12, 20, 15, 30))
        self.assertEqual(item.saves, 1)

    def test_given_same_status_and_known_time_then_time_unchanged(self):
        item = stored_item("배송출발")
        item.datetime = datetime(2026, 12, 19, 9, 0)
        model = load_model([item])
        model.ModelItem.update(update_data("배송출발"))
        self.assertEqual(item.datetime, datetime(2026, 12, 19, 9, 0))
        self.assertEqual(item.saves, 0)


class UpdateResultContractTest(unittest.TestCase):
    """scrap_items와 process_discord_data는 update()의 결과를 'code'를 가진 dict로 바로 읽는다."""

    def test_given_each_update_path_then_result_has_code(self):
        def done_item():
            item = stored_item("배송완료")
            item.alarm_status = True
            return item

        rename = {"id": 1, "title": "새 이름"}
        cases = [
            ("error", [], rename),
            ("rename", [stored_item("집화처리")], rename),
            ("skip", None, update_data("배송중")),
            ("skip", [stored_item("집화처리")], update_data(None)),
            ("skip", [done_item()], update_data("배송완료")),
            ("skip", [stored_item("배송중")], update_data("상태정보없음")),
            ("remove", [stored_item("배송중")], update_data("배송완료")),
            ("skip", [stored_item("배송중")], update_data("배송중")),
            ("update", [stored_item("집화처리")], update_data("배송중")),
            ("insert", [], update_data("배송중")),
        ]
        for number, (code, stored, data) in enumerate(cases):
            with self.subTest(number=number, code=code):
                model = load_model(stored)
                model.ModelItem.get_by_id = classmethod(lambda cls, id: stored)
                self.assertEqual(model.ModelItem.update(data)["code"], code)


if __name__ == "__main__":
    unittest.main()
