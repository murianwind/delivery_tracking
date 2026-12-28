"""설정 화면 인수 테스트 (BDD: Given 알림 설정 화면 / When 그리면 / Then 템플릿에 쓸 수 있는 키워드 안내).

templates/delivery_tracking_basic_setting.html 을 실제 Jinja로 그리고, base.html과 FlaskFarm의
macros 는 대역으로 바꿔 알림 입력칸에 넘어온 안내(desc)를 모은다.
jinja2 가 없으면 건너뛴다. 실행: python -m unittest discover -s tests -v
"""
import unittest
from collections import defaultdict
from pathlib import Path

try:
    import jinja2
except ImportError:  # pragma: no cover - CI는 jinja2를 설치한다
    jinja2 = None

TEMPLATE_DIR = Path(__file__).resolve().parents[1] / "templates"
TEMPLATE_NAME = "delivery_tracking_basic_setting.html"
ALARM_TEMPLATE_IDS = ("alarm_message_template_start", "alarm_message_template",
                      "alarm_message_template_end")
# mod_basic.scrap_items 가 알림 템플릿에 채워 넣는 값
MESSAGE_KEYS = ("site_name", "title", "track_no", "status", "datetime", "tracking_location")


class FakeMacros:
    def __init__(self):
        self.textarea_desc = {}

    def setting_input_textarea(self, setting_id, *args, **kwargs):
        self.textarea_desc[setting_id] = kwargs.get("desc")
        return ""

    def __getattr__(self, name):
        return lambda *args, **kwargs: ""


def render_alarm_descriptions():
    source = (TEMPLATE_DIR / TEMPLATE_NAME).read_text(encoding="utf-8")
    env = jinja2.Environment(autoescape=True, loader=jinja2.DictLoader({
        "base.html": "{% block content %}{% endblock %}",
        TEMPLATE_NAME: source,
    }))
    macros = FakeMacros()
    env.get_template(TEMPLATE_NAME).render(
        macros=macros, arg=defaultdict(str), site_map=["대한통운"],
        url_for=lambda *args, **kwargs: "")
    return macros.textarea_desc


@unittest.skipIf(jinja2 is None, "jinja2 가 없어 설정 화면 테스트를 건너뜁니다")
class AlarmKeywordGuideTest(unittest.TestCase):
    def test_given_setting_screen_then_each_message_box_lists_every_keyword(self):
        descriptions = render_alarm_descriptions()
        for setting_id in ALARM_TEMPLATE_IDS:
            for key in MESSAGE_KEYS:
                with self.subTest(setting_id=setting_id, key=key):
                    self.assertTrue(
                        any(line.startswith("{%s} : " % key) for line in descriptions[setting_id]),
                        f"{setting_id} 안내에 {{{key}}} 가 없습니다")

    def test_given_setting_screen_then_title_guide_mentions_renamed_name(self):
        descriptions = render_alarm_descriptions()
        for setting_id in ALARM_TEMPLATE_IDS:
            with self.subTest(setting_id=setting_id):
                self.assertIn("{title} : 품목명(목록에서 바꾼 이름)", descriptions[setting_id])


if __name__ == "__main__":
    unittest.main()
