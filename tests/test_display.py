"""화면·표시 인수 테스트 (BDD: Given 응답·화면 / When 조회하거나 화면을 열면 / Then 표시 값).

- HTML에서 뽑은 값의 태그를 지우고 엔티티를 글자로 바꾼다 (#24)
- 목록 화면은 설정 값(저장된 검색 조건)을 받는다 (#23)
- 설정 화면은 extends가 맨 앞이라 문서 선언 앞에 아무것도 출력하지 않는다 (#27)

실행: python -m unittest discover -s tests -v
"""
import json
import re
import shutil
import subprocess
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


RESTORE_HARNESS = r"""
const vm = require('vm');
const fs = require('fs');
const input = JSON.parse(fs.readFileSync(0, 'utf8'));
const out = {values: {}, searched: []};
const sandbox = {
  document: {},
  $: (target) => ({ready(fn) { fn(); }, val(v) { out.values[target] = v; }}),
  globalRequestSearch(page) { out.searched.push(page); },
};
vm.createContext(sandbox);
vm.runInContext(input.script, sandbox);
process.stdout.write(JSON.stringify(out));
"""


def restore_search(saved_option):
    """목록 템플릿의 스크립트를 실제 Jinja(자동 이스케이프)로 그린 뒤 node로 실행한다."""
    import jinja2
    text = (TEMPLATES / "delivery_tracking_basic_list.html").read_text(encoding="utf-8")
    script = re.search(r'<script type="text/javascript">(.*?)</script>', text, re.S).group(1)
    # 저장된 조건을 복원하는 부분만 실행한다(뒤쪽 make_list 등은 FlaskFarm 함수가 필요).
    script = script[:script.index("// 목록 값")]
    env = jinja2.Environment(autoescape=True)
    rendered = env.from_string(script).render(arg={"delivery_tracking_item_last_list_option": saved_option})
    result = subprocess.run(["node", "-e", RESTORE_HARNESS], input=json.dumps({"script": rendered}),
                            capture_output=True, text=True, check=True, timeout=30)
    return json.loads(result.stdout)


def has_jinja2():
    try:
        import jinja2  # noqa: F401
    except ImportError:
        return False
    return True


@unittest.skipUnless(shutil.which("node") and has_jinja2(), "node 또는 jinja2가 없어 건너뜁니다")
class SavedSearchRestoreTest(unittest.TestCase):
    def test_given_saved_keyword_with_special_chars_then_restored_as_typed(self):
        keyword = 'A&B "x" <y> \'z\''
        out = restore_search(f"desc|3|{keyword}|대한통운|all")
        self.assertEqual(out["values"]["#keyword"], keyword)
        self.assertEqual(out["values"]["#option1"], "대한통운")
        self.assertEqual(out["searched"], ["3"])

    def test_given_no_saved_option_then_first_page_searched(self):
        for saved in ("", None):
            with self.subTest(saved=saved):
                out = restore_search(saved)
                self.assertEqual(out["values"], {})
                self.assertEqual(out["searched"], ["1"])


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
