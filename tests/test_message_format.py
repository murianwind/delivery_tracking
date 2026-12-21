"""알림 문구 템플릿 치환 인수 테스트 (BDD: Given 사용자 템플릿 / When 값을 채우면 / Then 문구 또는 실패).

실행: python -m unittest discover -s tests -v
"""
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from text_utils import format_message  # noqa: E402

DATA = {"title": "운동화", "track_no": "1234", "status": "배송중",
        "datetime": "2026-12-20 10:00", "tracking_location": "서울", "site_name": "대한통운"}


class FormatMessageTest(unittest.TestCase):
    def test_given_known_keys_then_filled(self):
        self.assertEqual(format_message("{title} - {status}", DATA), "운동화 - 배송중")

    def test_given_text_without_fields_then_unchanged(self):
        self.assertEqual(format_message("배송 알림", DATA), "배송 알림")

    def test_given_doubled_braces_then_literal_braces(self):
        self.assertEqual(format_message("{{{title}}}", DATA), "{운동화}")

    def test_given_format_spec_then_applied(self):
        self.assertEqual(format_message("[{title:>4}]", DATA), "[ 운동화]")

    def test_given_invalid_templates_then_none(self):
        cases = {
            "알 수 없는 키": "{price}",
            "닫히지 않은 중괄호": "{title",
            "짝 없는 닫는 중괄호": "title}",
            "속성 접근": "{title.__class__}",
            "인덱스 접근": "{title[0]}",
            "위치 인자": "{}",
            "번호 인자": "{0}",
            "중첩 치환": "{title:{status}}",
            "맞지 않는 형식": "{title:d}",
        }
        for name, template in cases.items():
            with self.subTest(name):
                self.assertIsNone(format_message(template, DATA))


if __name__ == "__main__":
    unittest.main()
