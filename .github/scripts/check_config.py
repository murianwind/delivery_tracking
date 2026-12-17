"""설정 파일 점검: info.yaml, static/manifest.json, 매니페스트가 가리키는 아이콘(필수).

저장소 루트에서 실행한다: python .github/scripts/check_config.py [루트 경로]
문제가 있으면 한 줄씩 출력하고 종료 코드 1로 끝난다.
"""
import json
import sys
from pathlib import Path

import yaml

REQUIRED_INFO_KEYS = ("title", "version", "package_name", "developer", "description", "home", "more")


def load_info(root):
    """info.yaml 을 읽어 (딕셔너리, 오류 목록)을 돌려준다."""
    try:
        data = yaml.safe_load((root / "info.yaml").read_text(encoding="utf-8"))
    except FileNotFoundError:
        return {}, ["info.yaml 이 없습니다"]
    except yaml.YAMLError as e:
        return {}, [f"info.yaml 문법 오류: {e}"]
    if not isinstance(data, dict):
        return {}, ["info.yaml 최상위가 매핑이 아닙니다"]
    errors = [f"info.yaml 에 '{k}' 가 없거나 비어 있습니다" for k in REQUIRED_INFO_KEYS if not data.get(k)]
    return data, errors


def load_manifest(root):
    """static/manifest.json 을 읽어 (딕셔너리, 오류 목록)을 돌려준다."""
    try:
        data = json.loads((root / "static" / "manifest.json").read_text(encoding="utf-8"))
    except FileNotFoundError:
        return {}, ["static/manifest.json 이 없습니다"]
    except json.JSONDecodeError as e:
        return {}, [f"static/manifest.json JSON 오류: {e}"]
    if not isinstance(data, dict):
        return {}, ["static/manifest.json 최상위가 객체가 아닙니다"]
    return data, []


def check_icons(root, manifest, package_name):
    """manifest 의 icons 가 비어 있지 않은 리스트이고, 가리키는 파일이 실제로 있는지 확인한다."""
    icons = manifest.get("icons")
    if not isinstance(icons, list) or not icons:
        return ["static/manifest.json 의 'icons' 가 없거나 비어 있습니다 (1개 이상의 리스트가 필요합니다)"]
    errors = []
    prefix = f"/{package_name}/"
    for i, icon in enumerate(icons):
        src = icon.get("src") if isinstance(icon, dict) else None
        if not isinstance(src, str):
            errors.append(f"icons[{i}] 가 문자열 'src' 를 가진 객체가 아닙니다")
        elif not src.startswith(prefix):
            errors.append(f"아이콘 경로가 '{prefix}' 로 시작하지 않습니다: {src!r}")
        else:
            rel = src[len(prefix):]
            target = (root / rel).resolve()
            if not target.is_relative_to(root.resolve()):
                errors.append(f"아이콘 경로가 저장소 밖을 가리킵니다: {src!r}")
            elif not target.is_file():
                errors.append(f"아이콘 파일이 없습니다: {rel}")
    return errors


def check(root):
    info, errors = load_info(root)
    manifest, manifest_errors = load_manifest(root)
    errors += manifest_errors
    if not manifest_errors and info.get("package_name"):
        errors += check_icons(root, manifest, info["package_name"])
    return errors


if __name__ == "__main__":
    problems = check(Path(sys.argv[1] if len(sys.argv) > 1 else ".").resolve())
    for p in problems:
        print(f"::error::{p}")
    sys.exit(1 if problems else 0)
