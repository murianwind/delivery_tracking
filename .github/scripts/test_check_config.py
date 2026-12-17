"""check_config.py 인수 테스트 (BDD: Given 저장소 설정 / When 점검 / Then 오류 목록).

실행: python -m unittest discover -s .github/scripts -p "test_*.py" -v
"""
import json
import shutil
import tempfile
import unittest
from pathlib import Path

import check_config

VALID_INFO = (
    'title: "t"\nversion: "1"\npackage_name: "pkg"\ndeveloper: "d"\n'
    'description: "x"\nhome: "h"\nmore: "m"\n'
)
VALID_MANIFEST = {
    "start_url": "/pkg/",
    "icons": [{"src": "/pkg/static/icon_256.png", "sizes": "256x256"}],
}


class CheckConfigTest(unittest.TestCase):
    def make_repo(self, info=VALID_INFO, manifest=VALID_MANIFEST, files=("static/icon_256.png",)):
        outer = Path(tempfile.mkdtemp())  # root 의 바깥(형제) 파일을 만들 수 있도록 한 단계 더 감싼다
        self.addCleanup(shutil.rmtree, outer, ignore_errors=True)
        root = outer / "repo"
        (root / "static").mkdir(parents=True)
        if info is not None:
            (root / "info.yaml").write_text(info, encoding="utf-8")
        if manifest is not None:
            text = manifest if isinstance(manifest, str) else json.dumps(manifest)
            (root / "static" / "manifest.json").write_text(text, encoding="utf-8")
        for f in files:
            (root / f).write_bytes(b"png")
        return root

    def errors(self, **kw):
        return check_config.check(self.make_repo(**kw))

    def assertOneError(self, errs, fragment):
        self.assertEqual(len(errs), 1, errs)
        self.assertIn(fragment, errs[0])

    # --- 정상 ---
    def test_given_valid_repo_then_no_errors(self):
        self.assertEqual(self.errors(), [])

    # --- info.yaml ---
    def test_given_missing_info_key_then_error_names_the_key(self):
        self.assertOneError(self.errors(info=VALID_INFO.replace('developer: "d"\n', "")), "developer")

    def test_given_broken_info_yaml_then_syntax_error(self):
        self.assertTrue(any("문법" in e for e in self.errors(info="title: [\n")))

    def test_given_missing_info_file_then_error(self):
        self.assertTrue(any("info.yaml" in e for e in self.errors(info=None)))

    # --- manifest.json 파싱 ---
    def test_given_invalid_manifest_json_then_json_error(self):
        self.assertTrue(any("JSON" in e for e in self.errors(manifest="{")))

    def test_given_manifest_top_level_list_then_error_without_crash(self):
        self.assertTrue(any("객체" in e for e in self.errors(manifest=[1])))

    # --- icons 필수 (정책: 이 저장소의 manifest 는 아이콘을 쓴다) ---
    def test_given_manifest_without_icons_key_then_error(self):
        self.assertOneError(self.errors(manifest={"start_url": "/pkg/"}), "icons")

    def test_given_empty_manifest_object_then_icons_error(self):
        self.assertOneError(self.errors(manifest={}), "icons")

    def test_given_empty_icons_list_then_error(self):
        self.assertOneError(self.errors(manifest={"icons": []}), "icons")

    # --- 구조가 예상과 다를 때: 트레이스백 대신 오류 메시지 ---
    def test_given_icons_is_string_then_error_without_crash(self):
        self.assertOneError(self.errors(manifest={"icons": "icon.png"}), "icons")

    def test_given_icon_entry_is_not_object_then_error_without_crash(self):
        self.assertOneError(self.errors(manifest={"icons": ["icon.png"]}), "icons[0]")

    def test_given_icon_src_is_number_then_error_without_crash(self):
        self.assertOneError(self.errors(manifest={"icons": [{"src": 123}]}), "icons[0]")

    def test_given_icon_without_src_then_error_without_crash(self):
        self.assertOneError(self.errors(manifest={"icons": [{"sizes": "1x1"}]}), "icons[0]")

    # --- 아이콘 경로 / 실존 ---
    def test_given_icon_file_missing_then_error_names_file(self):
        self.assertOneError(self.errors(files=()), "static/icon_256.png")

    def test_given_icon_path_without_package_prefix_then_error(self):
        m = {"icons": [{"src": "/static/icon_256.png"}]}
        self.assertOneError(self.errors(manifest=m), "/pkg/")

    def test_given_icon_path_escapes_repo_then_error_even_if_target_exists(self):
        root = self.make_repo(manifest={"icons": [{"src": "/pkg/../outside.png"}]})
        (root.parent / "outside.png").write_bytes(b"png")
        errs = check_config.check(root)
        self.assertOneError(errs, "저장소 밖")

    def test_given_icon_path_with_dotdot_staying_inside_repo_then_ok(self):
        m = {"icons": [{"src": "/pkg/static/../static/icon_256.png"}]}
        self.assertEqual(self.errors(manifest=m), [])

    def test_given_two_icons_one_missing_then_only_missing_one_reported(self):
        m = {"icons": [{"src": "/pkg/static/icon_256.png"}, {"src": "/pkg/static/icon_512.png"}]}
        self.assertOneError(self.errors(manifest=m), "icon_512.png")


if __name__ == "__main__":
    unittest.main()
