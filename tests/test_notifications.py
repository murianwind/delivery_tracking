"""알림 발송 인수 테스트 (BDD: Given 알림 템플릿 설정 / When 상태 변화를 알리면 / Then 발송 문구).

FlaskFarm 대신 tests/flaskfarm_stub.py 의 가짜 객체로 mod_basic 을 불러온다.
실행: python -m unittest discover -s tests -v
"""
import sys
import unittest
from datetime import datetime
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

import flaskfarm_stub  # noqa: E402

UPDATE = {"site_name": "대한통운", "title": "운동화", "track_no": "1234", "status": "배송완료",
          "datetime": "2026-12-20 10:00", "tracking_location": "서울"}


def load(template_key="", template=""):
    settings = {"use_delivery_tracking_alarm": "True", "alarm_message_template": "",
                "alarm_message_template_start": "", "alarm_message_template_end": ""}
    if template_key:
        settings[template_key] = template
    mod_basic = flaskfarm_stub.load("mod_basic", settings)
    return mod_basic.ModuleBasic(mod_basic.P)


class NotificationTemplateTest(unittest.TestCase):
    def test_given_valid_end_template_then_sends_filled_message(self):
        module = load("alarm_message_template_end", "완료: {title} ({track_no})")
        module.process_discord_data(UPDATE, {"code": "remove", "title": "운동화"})
        self.assertEqual(flaskfarm_stub.FakeToolNotify.sent, ["완료: 운동화 (1234)"])

    def test_given_no_template_then_sends_default_message(self):
        module = load()
        module.process_discord_data(UPDATE, {"code": "remove", "title": "운동화"})
        self.assertEqual(len(flaskfarm_stub.FakeToolNotify.sent), 1)
        self.assertTrue(flaskfarm_stub.FakeToolNotify.sent[0].startswith("[추적 완료]"))

    def test_given_broken_template_then_sends_default_message_and_warns(self):
        cases = [("alarm_message_template_end", "remove", "[추적 완료]"),
                 ("alarm_message_template_start", "insert", "[추적 시작]"),
                 ("alarm_message_template", "update", "[상태 변경]")]
        for key, code, prefix in cases:
            for template in ("{price}", "{title", "{title.__class__}"):
                with self.subTest(code=code, template=template):
                    module = load(key, template)
                    with self.assertLogs(flaskfarm_stub.LOGGER_NAME, "WARNING"):
                        module.process_discord_data(UPDATE, {"code": code, "title": "운동화"})
                    self.assertEqual(len(flaskfarm_stub.FakeToolNotify.sent), 1)
                    self.assertTrue(flaskfarm_stub.FakeToolNotify.sent[0].startswith(prefix))
                    self.assertIn("운동화", flaskfarm_stub.FakeToolNotify.sent[0])

    def test_given_renamed_title_then_message_uses_new_title(self):
        module = load("alarm_message_template", "{title}")
        module.process_discord_data(UPDATE, {"code": "update", "title": "새 이름"})
        self.assertEqual(flaskfarm_stub.FakeToolNotify.sent, ["새 이름"])

    def test_given_datetime_object_then_template_fills_time(self):
        # 실제 흐름에서는 model.update()가 datetime 문자열을 datetime 객체로 바꾼 뒤 알린다.
        data = dict(UPDATE, datetime=datetime(2026, 12, 20, 15, 30))
        for template, expected in (("{datetime}", "2026-12-20 15:30:00"),
                                   ("{datetime:%m/%d %H:%M}", "12/20 15:30")):
            with self.subTest(template=template):
                module = load("alarm_message_template", template)
                with self.assertNoLogs(flaskfarm_stub.LOGGER_NAME, "WARNING"):
                    module.process_discord_data(data, {"code": "update", "title": "운동화"})
                self.assertEqual(flaskfarm_stub.FakeToolNotify.sent, [expected])

    def test_given_skip_then_nothing_is_sent(self):
        module = load()
        module.process_discord_data(UPDATE, {"code": "skip"})
        self.assertEqual(flaskfarm_stub.FakeToolNotify.sent, [])


if __name__ == "__main__":
    unittest.main()
