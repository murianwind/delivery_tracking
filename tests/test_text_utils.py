"""text_utils.first_nonblank 인수 테스트 (BDD: Given 후보 값들 / When 첫 유효 문자열을 고르면 / Then 결과).

실행: python -m unittest discover -s tests -v
"""
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from text_utils import first_nonblank  # noqa: E402

DEFAULT = "상태정보없음"


class FirstNonblankTest(unittest.TestCase):
    # --- 값이 있는 경우: 원본을 그대로 돌려준다(저장된 값과의 비교가 달라지지 않도록) ---
    def test_given_single_text_then_returns_it(self):
        self.assertEqual(first_nonblank("배송중"), "배송중")

    def test_given_text_with_surrounding_whitespace_then_returns_it_unchanged(self):
        self.assertEqual(first_nonblank("배송중 \n"), "배송중 \n")

    def test_given_two_texts_then_returns_the_first(self):
        self.assertEqual(first_nonblank("배송출발", "배송중"), "배송출발")

    def test_given_text_containing_entity_among_words_then_unchanged(self):
        self.assertEqual(first_nonblank("A&amp;B 이동중"), "A&amp;B 이동중")

    def test_given_markup_text_then_unchanged(self):
        self.assertEqual(first_nonblank("<strong>배송완료</strong>"), "<strong>배송완료</strong>")

    # --- 값이 없는 경우: 기본값(없으면 None) ---
    def test_given_no_arguments_then_none(self):
        self.assertIsNone(first_nonblank())

    def test_given_none_then_none(self):
        self.assertIsNone(first_nonblank(None))

    def test_given_empty_string_then_none(self):
        self.assertIsNone(first_nonblank(""))

    def test_given_space_only_then_none(self):
        self.assertIsNone(first_nonblank(" "))

    def test_given_newline_and_tab_only_then_none(self):
        self.assertIsNone(first_nonblank("\n\t "))

    def test_given_nbsp_entity_only_then_none(self):
        self.assertIsNone(first_nonblank("&nbsp;"))

    def test_given_nbsp_character_only_then_none(self):
        self.assertIsNone(first_nonblank("\u00a0"))

    def test_given_numeric_entity_spaces_only_then_none(self):
        for blank in ("&#32;", "&#x20;", "&#160;", "&#xA0;", "&#32;&#160;", "&nbsp;&nbsp;"):
            with self.subTest(blank=blank):
                self.assertIsNone(first_nonblank(blank))

    def test_given_numeric_entity_space_before_words_then_unchanged(self):
        self.assertEqual(first_nonblank("&#32;배송중"), "&#32;배송중")

    def test_given_all_blank_then_none(self):
        self.assertIsNone(first_nonblank(None, "", " ", "&nbsp;"))

    # --- 빈 값은 건너뛰고 다음 후보를 쓴다 ---
    def test_given_blank_then_text_then_returns_the_text(self):
        self.assertEqual(first_nonblank(" ", "배송중"), "배송중")

    def test_given_none_then_blank_then_text_then_returns_the_text(self):
        self.assertEqual(first_nonblank(None, "&nbsp;", "배송중"), "배송중")

    def test_given_non_string_then_skipped(self):
        self.assertEqual(first_nonblank(123, "배송중"), "배송중")

    # --- 상태 표시 시나리오: 기본값 '상태정보없음' ---
    def test_given_tracking_nbsp_and_summary_text_then_summary_text(self):
        self.assertEqual(first_nonblank("&nbsp;", "배송중", default=DEFAULT), "배송중")

    def test_given_both_status_blank_then_default(self):
        self.assertEqual(first_nonblank(" ", "\n\t", default=DEFAULT), DEFAULT)

    def test_given_both_status_none_then_default(self):
        self.assertEqual(first_nonblank(None, None, default=DEFAULT), DEFAULT)

    def test_given_status_text_then_default_is_ignored(self):
        self.assertEqual(first_nonblank("배달완료", default=DEFAULT), "배달완료")


if __name__ == "__main__":
    unittest.main()
