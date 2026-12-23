"""화면·표시 인수 테스트 (BDD: Given 응답·화면 / When 조회하거나 화면을 열면 / Then 표시 값).

- HTML에서 뽑은 값의 태그를 지우고 엔티티를 글자로 바꾼다 (#24)
- 목록 화면은 설정 값(저장된 검색 조건)을 받는다 (#23)
- 설정 화면은 extends가 맨 앞이라 문서 선언 앞에 아무것도 출력하지 않는다 (#27)

실행: python -m unittest discover -s tests -v
"""
import re
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

import flaskfarm_stub  # noqa: E402
import samples  # noqa: E402
from test_carriers import FakeScraper  # noqa: E402

TEMPLATES = Path(__file__).resolve().parents[1] / "templates"

HANJIN_WITH_ENTITIES = samples.HANJIN_HTML.format(date="2026-12-20").replace(
    '<td data-label="상품명">운동화</td>', '<td data-label="상품명">운동화&amp;양말&nbsp;세트</td>'
).replace(
    '<td data-label="보내는 분">쇼핑몰</td>', '<td data-label="보내는 분"><b>A&amp;B</b> 쇼핑몰</td>'
).replace(
    '<span class="stateDesc">고객님께 물품을 <strong>전달</strong> 하였습니다.</span>',
    '<span class="stateDesc">고객님께 물품을 <strong>전달</strong>&nbsp;하였습니다. &lt;문앞&gt;</span>',
)


def track(name, responses):
    carriers = flaskfarm_stub.load("carriers")
    return carriers.CARRIERS[name]().track(FakeScraper(responses), "1234")


class HtmlEntityTest(unittest.TestCase):
    def test_given_entities_in_page_then_values_are_plain_text(self):
        info, tracking = track("한진택배", {"hanjin": HANJIN_WITH_ENTITIES})
        self.assertEqual(info["item_name"], "운동화&양말 세트")
        self.assertEqual(info["from"], "A&B 쇼핑몰")
        self.assertEqual(tracking["tracking_status"], "고객님께 물품을 전달 하였습니다. <문앞>")

    def test_given_summary_status_with_tag_and_entity_then_plain_text(self):
        page = samples.LOTTE_HTML.replace("<td>배달완료</td>", "<td><b>배달</b>&nbsp;완료 &amp; 서명</td>")
        info, _ = track("롯데택배", {"lotte": page})
        self.assertEqual(info["status"], "배달 완료 & 서명")

    def test_given_plain_page_then_values_unchanged(self):
        info, tracking = track("우체국택배", {"epost": samples.EPOST_HTML})
        self.assertEqual(info["item_name"], "소포")
        self.assertEqual(tracking["tracking_location"], "부산우체국")


class ListScreenArgTest(unittest.TestCase):
    def test_given_saved_search_option_then_list_screen_receives_it(self):
        settings = {"delivery_tracking_item_last_list_option": "desc|0|운동화|대한통운|all"}
        mod_basic = flaskfarm_stub.load("mod_basic", settings)
        name, kwargs = mod_basic.ModuleBasic(mod_basic.P).process_menu("list", None)
        self.assertEqual(name, "delivery_tracking_basic_list.html")
        self.assertEqual(kwargs["arg"]["delivery_tracking_item_last_list_option"], "desc|0|운동화|대한통운|all")

    def test_given_list_screen_then_items_are_not_loaded_on_open(self):
        mod_basic = flaskfarm_stub.load("mod_basic", {})
        self.assertNotIn("get_list", mod_basic.ModelItem.__dict__)


class SettingTemplateTest(unittest.TestCase):
    def test_given_setting_template_then_extends_is_first(self):
        text = (TEMPLATES / "delivery_tracking_basic_setting.html").read_text(encoding="utf-8")
        self.assertTrue(text.startswith('{% extends "base.html" %}'), text[:80])

    def test_given_templates_then_no_tag_outside_blocks(self):
        for path in TEMPLATES.glob("*.html"):
            with self.subTest(template=path.name):
                text = path.read_text(encoding="utf-8")
                outside = re.sub(r"{%\s*block\s+(\w+)\s*%}.*?{%\s*endblock\s*%}", "", text, flags=re.S)
                outside = re.sub(r"{%\s*extends[^%]*%}", "", outside)
                self.assertEqual(outside.strip(), "")

    def test_given_setting_template_then_manifest_and_theme_color_go_to_head(self):
        text = (TEMPLATES / "delivery_tracking_basic_setting.html").read_text(encoding="utf-8")
        self.assertIn("filename='manifest.json'", text)
        self.assertIn("document.head.appendChild", text)
        self.assertIn("theme-color", text)


if __name__ == "__main__":
    unittest.main()
