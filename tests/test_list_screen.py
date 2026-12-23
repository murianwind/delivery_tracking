"""목록 화면 인수 테스트 (BDD: Given 택배 항목 / When 목록을 그리면 / Then 화면 출력).

templates/delivery_tracking_basic_list.html 의 make_list()를 node로 실행한다.
FlaskFarm의 j_col·j_button 등은 받은 값을 그대로 HTML에 넣는 대역으로 바꾼다
(같은 템플릿이 j_col 로 버튼 HTML을 넣으므로 실제 j_col 도 이스케이프하지 않는다).
node 가 없으면 건너뛴다. 실행: python -m unittest discover -s tests -v
"""
import json
import re
import shutil
import subprocess
import unittest
from pathlib import Path

TEMPLATE = Path(__file__).resolve().parents[1] / "templates" / "delivery_tracking_basic_list.html"

HARNESS = r"""
const vm = require('vm');
const fs = require('fs');
const input = JSON.parse(fs.readFileSync(0, 'utf8'));
const out = {html: '', prompts: [], commands: [], reloads: [], notifies: []};
let responded = false;
const handlers = {};
const element = {ready() {}, html(s) { out.html = s; }, val() {},
                 on(event, selector, fn) { handlers[selector] = fn; }};
const sandbox = {
  console: {log() {}},
  document: {},
  location: {reload() { out.reloads.push(responded ? 'after_response' : 'before_response'); }},
  $: (target) => (target && target.fakeData) ? {data: (k) => target.fakeData[k]} : element,
  prompt: (message, value) => { out.prompts.push(value); return input.prompt_answer; },
  confirm: () => true,
  globalRequestSearch() {},
  j_row_start: () => '<div class="row">',
  j_row_end: () => '</div>',
  j_hr: () => '<hr>',
  j_col: (w, h) => '<div class="col">' + h + '</div>',
  j_button: (id, label, data) => '<button id="' + id + '"'
      + Object.entries(data).map(([k, v]) => ' data-' + k + '="' + v + '"').join('')
      + '>' + label + '</button>',
  j_button_group: (h) => h,
};
// FlaskFarm 버전별 globalSendCommand 형태. jQuery는 요청 데이터의 함수 값을 직렬화하면서 바로
// 호출하므로, 대역도 데이터 인자에 온 함수는 즉시 호출해 그 반환값을 보낸 값으로 기록한다.
// 완료 콜백은 실제처럼 호출이 끝난 뒤(응답이 온 뒤) 부른다.
const pending = [];
function record(command, data, callback) {
  const sent = data.map((value) => (typeof value === 'function') ? value() : value);
  out.commands.push([command, ...sent]);
  pending.push(() => {
    responded = true;
    if (typeof callback === 'function') callback(input.command_response);
  });
}
if (input.signature === 'callback_fourth') {
  sandbox.globalSendCommand = function(command, arg1, arg2, callback) {
    record(command, [arg1, arg2], callback);
  };
} else {
  sandbox.globalSendCommand = function(command, arg1, arg2, arg3, modal_title, callback) {
    record(command, [arg1, arg2, arg3], callback);
  };
}
sandbox.window = sandbox;
// FlaskFarm 기본 알림(스킨을 따르는 알림 상자)
sandbox.$.notify = (message, options) => { out.notifies.push([message, options && options.type]); };
vm.createContext(sandbox);
vm.runInContext(input.script, sandbox);
vm.runInContext('make_list(' + JSON.stringify(input.items) + ')', sandbox);
if (input.click) {
  handlers[input.click.selector].call({fakeData: {id: input.click.id}});
  pending.forEach((fn) => fn());
}
process.stdout.write(JSON.stringify(out));
"""


def run(items, click=None, prompt_answer=None, command_response=None, signature="callback_sixth"):
    text = TEMPLATE.read_text(encoding="utf-8")
    script = re.search(r'<script type="text/javascript">(.*?)</script>', text, re.S).group(1)
    # 템플릿 값 자리({{ ...|tojson }})는 빈 문자열 JSON으로 채운다.
    script = re.sub(r"\{\{.*?\}\}", '""', script)
    payload = json.dumps({"script": script, "items": items, "click": click,
                          "prompt_answer": prompt_answer, "command_response": command_response,
                          "signature": signature})
    result = subprocess.run(["node", "-e", HARNESS], input=payload, capture_output=True,
                            text=True, check=True, timeout=30)
    return json.loads(result.stdout)


def render(items):
    return run(items)["html"]


def item(**overrides):
    base = {"id": 1, "title": "운동화", "site_name": "대한통운",
            "datetime": "2026-12-20 10:00", "status": "배송중"}
    base.update(overrides)
    return base


@unittest.skipUnless(shutil.which("node"), "node 가 없어 목록 화면 테스트를 건너뜁니다")
class ListScreenEscapeTest(unittest.TestCase):
    def test_given_plain_values_then_shown_as_is(self):
        html = render([item()])
        for text in ("운동화", "대한통운", "2026-12-20 10:00", "배송중"):
            self.assertIn(text, html)

    def test_given_markup_in_each_field_then_shown_as_text(self):
        for field in ("title", "site_name", "datetime", "status"):
            with self.subTest(field=field):
                html = render([item(**{field: "<img src=x onerror=alert(1)>"})])
                self.assertNotIn("<img", html)
                self.assertIn("&lt;img src=x onerror=alert(1)&gt;", html)

    def test_given_quotes_and_ampersand_in_title_then_escaped(self):
        html = render([item(title='A&B "따옴표" \'홑\'')])
        self.assertIn("A&amp;B &quot;따옴표&quot; &#39;홑&#39;", html)

    def test_given_quote_in_title_then_no_attribute_is_injected(self):
        html = render([item(title='x" onmouseover="alert(1)')])
        self.assertNotIn('" onmouseover="', html)

    def test_given_two_items_then_both_rows_are_drawn(self):
        html = render([item(id=1, title="첫째"), item(id=2, title="둘째")])
        self.assertIn("첫째", html)
        self.assertIn("둘째", html)


@unittest.skipUnless(shutil.which("node"), "node 가 없어 목록 화면 테스트를 건너뜁니다")
class ListScreenCommandTest(unittest.TestCase):
    def test_given_title_with_markup_when_rename_clicked_then_prompt_shows_original_title(self):
        title = 'A&B "따옴표" <b>'
        out = run([item(id=7, title=title)], click={"selector": "#nameChangeBtn", "id": 7})
        self.assertEqual(out["prompts"], [title])
        self.assertEqual(out["commands"], [])

    def test_given_new_name_when_rename_succeeds_then_reloads_once_after_response(self):
        expected_sent = {"callback_sixth": ["rename", 7, "새 이름", ""],
                         "callback_fourth": ["rename", 7, "새 이름"]}
        for signature, sent in expected_sent.items():
            with self.subTest(signature=signature):
                out = run([item(id=7)], click={"selector": "#nameChangeBtn", "id": 7},
                          prompt_answer="새 이름", command_response={"ret": "success"}, signature=signature)
                self.assertEqual(out["commands"], [sent])
                self.assertEqual(out["reloads"], ["after_response"])
                self.assertEqual(out["notifies"], [])

    def test_given_missing_item_when_rename_fails_then_message_shown_without_reload(self):
        for signature in ("callback_sixth", "callback_fourth"):
            with self.subTest(signature=signature):
                out = run([item(id=7)], click={"selector": "#nameChangeBtn", "id": 7}, prompt_answer="새 이름",
                          command_response={"ret": "error", "msg": "대상을 찾을 수 없습니다."},
                          signature=signature)
                self.assertEqual(out["notifies"], [["<strong>대상을 찾을 수 없습니다.</strong>", "warning"]])
                self.assertEqual(out["reloads"], [])

    def test_given_error_message_with_markup_then_notified_as_text(self):
        out = run([item(id=7)], click={"selector": "#completeBtn", "id": 7},
                  command_response={"ret": "error", "msg": "<b>실패</b>"})
        self.assertEqual(out["notifies"], [["<strong>&lt;b&gt;실패&lt;/b&gt;</strong>", "warning"]])

    def test_given_error_without_message_then_default_warning(self):
        out = run([item(id=7)], click={"selector": "#completeBtn", "id": 7}, command_response={"ret": "error"})
        self.assertEqual(out["notifies"], [["<strong>처리에 실패했습니다.</strong>", "warning"]])

    def test_given_complete_fails_then_message_shown_without_reload(self):
        for signature in ("callback_sixth", "callback_fourth"):
            with self.subTest(signature=signature):
                out = run([item(id=7)], click={"selector": "#completeBtn", "id": 7},
                          command_response={"ret": "error", "msg": "실패"}, signature=signature)
                self.assertEqual(out["notifies"], [["<strong>실패</strong>", "warning"]])
                self.assertEqual(out["reloads"], [])

    def test_given_callback_without_response_then_reloads_as_before(self):
        out = run([item(id=7)], click={"selector": "#completeBtn", "id": 7}, command_response=None,
                  signature="callback_fourth")
        self.assertEqual(out["reloads"], ["after_response"])

if __name__ == "__main__":
    unittest.main()
