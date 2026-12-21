"""이름 변경 인수 테스트 (BDD: Given 목록 항목 / When 이름을 바꾸면 / Then 결과).

실행: python -m unittest discover -s tests -v
"""
import sys
import types
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

import flaskfarm_stub  # noqa: E402


def load_with_items(items):
    model = flaskfarm_stub.load("model")
    model.ModelItem.get_by_id = classmethod(lambda cls, id: [i for i in items if i.id == id])
    return model


def stored_item(id=1, title="운동화"):
    return types.SimpleNamespace(id=id, title=title, save=lambda: None)


class RenameTest(unittest.TestCase):
    def test_given_existing_item_then_title_changes(self):
        item = stored_item()
        model = load_with_items([item])
        result = model.ModelItem.update({"id": 1, "title": "새 이름"})
        self.assertEqual(result["code"], "rename")
        self.assertEqual(item.title, "새 이름")

    def test_given_missing_item_then_error_without_exception(self):
        model = load_with_items([])
        result = model.ModelItem.update({"id": 99, "title": "새 이름"})
        self.assertEqual(result["code"], "error")

    def test_given_lookup_failure_then_error_without_exception(self):
        model = flaskfarm_stub.load("model")
        model.ModelItem.get_by_id = classmethod(lambda cls, id: None)
        self.assertEqual(model.ModelItem.update({"id": 1, "title": "새 이름"})["code"], "error")

    def test_given_missing_item_when_rename_command_then_error_response(self):
        mod_basic = flaskfarm_stub.load("mod_basic")
        mod_basic.ModelItem.get_by_id = classmethod(lambda cls, id: [])
        module = mod_basic.ModuleBasic(mod_basic.P)
        ret = module.process_command("rename", "99", "새 이름", None, None)
        self.assertEqual(ret["ret"], "error")
        self.assertTrue(ret.get("msg"))

    def test_given_existing_item_when_rename_command_then_success(self):
        mod_basic = flaskfarm_stub.load("mod_basic")
        item = stored_item(id="1")
        mod_basic.ModelItem.get_by_id = classmethod(lambda cls, id: [item])
        module = mod_basic.ModuleBasic(mod_basic.P)
        ret = module.process_command("rename", "1", "새 이름", None, None)
        self.assertEqual(ret["ret"], "success")
        self.assertEqual(item.title, "새 이름")


if __name__ == "__main__":
    unittest.main()
