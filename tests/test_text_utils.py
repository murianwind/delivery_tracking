"""text_utils.first_text 인수 테스트 (BDD: Given 후보 값들 / When 첫 유효 문자열을 고르면 / Then 결과).

실행: python -m unittest discover -s tests -v
"""
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from text_utils import first_text  # noqa: E402


class FirstTextTest(unittest.TestCase):
    # --- 값이 있는 경우 ---
    def test_given_single_text_then_returns_it(self):
        self.assertEqual(first_text("배송중"), "배송중")

    def test_given_text_with_surrounding_whitespace_then_returns_stripped(self):
        self.assertEqual(first_text("  배송중 \n"), "배송중")

    def test_given_two_texts_then_returns_the_first(self):
        self.assertEqual(first_text("배송출발", "배송중"), "배송출발")

    # --- 값이 없는 경우: 호출자가 기본값으로 대체할 수 있도록 None ---
    def test_given_no_arguments_then_none(self):
        self.assertIsNone(first_text())

    def test_given_none_then_none(self):
        self.assertIsNone(first_text(None))

    def test_given_empty_string_then_none(self):
        self.assertIsNone(first_text(""))

    def test_given_space_only_then_none(self):
        self.assertIsNone(first_text(" "))

    def test_given_newline_and_tab_only_then_none(self):
        self.assertIsNone(first_text("\n\t "))

    def test_given_nbsp_entity_only_then_none(self):
        self.assertIsNone(first_text("&nbsp;"))

    def test_given_nbsp_character_only_then_none(self):
        self.assertIsNone(first_text("\u00a0"))

    # --- 빈 값은 건너뛰고 다음 후보를 쓴다 ---
    def test_given_blank_then_text_then_returns_the_text(self):
        self.assertEqual(first_text(" ", "배송중"), "배송중")

    def test_given_none_then_blank_then_text_then_returns_the_text(self):
        self.assertEqual(first_text(None, "&nbsp;", "배송중"), "배송중")

    def test_given_all_blank_then_none(self):
        self.assertIsNone(first_text(None, "", " ", "&nbsp;"))

    # --- 문자열이 아닌 값은 후보가 아니다 ---
    def test_given_non_string_then_skipped(self):
        self.assertEqual(first_text(123, "배송중"), "배송중")

    # --- 의미 있는 값은 손대지 않는다 ---
    def test_given_text_containing_entity_among_words_then_unchanged(self):
        self.assertEqual(first_text("A&amp;B 이동중"), "A&amp;B 이동중")

    def test_given_markup_text_then_unchanged(self):
        self.assertEqual(first_text("<strong>배송완료</strong>"), "<strong>배송완료</strong>")


if __name__ == "__main__":
    unittest.main()
