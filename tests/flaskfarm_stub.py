"""FlaskFarm 없이 플러그인 모듈(carriers, model, mod_basic)을 불러오는 테스트용 스텁.

플러그인 모듈은 `from .setup import *`로 FlaskFarm 객체(P, F, db, ModelBase 등)를 가져온다.
테스트에서는 저장소 루트를 가짜 패키지로 등록하고, setup·sqlalchemy·tool·cloudscraper를
가벼운 가짜 모듈로 바꿔 끼운 뒤 실제 플러그인 코드를 불러온다.
"""
import contextlib
import importlib
import logging
import sys
import traceback
import types
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
PACKAGE = "delivery_tracking_under_test"
LOGGER_NAME = "delivery_tracking_test"


class FakeModelSetting:
    """P.ModelSetting 대역: 키가 있는 설정만 읽고 쓴다(없는 키에 쓰면 실제처럼 실패)."""

    def __init__(self, values=None):
        self.values = dict(values or {})

    def get(self, key):
        return self.values.get(key)

    def set(self, key, value):
        if key not in self.values:
            raise AttributeError(f"setting {key} 없음")
        self.values[key] = value

    def get_bool(self, key):
        return str(self.values.get(key)) == "True"

    def to_dict(self):
        return dict(self.values)


class FakeModelBase:
    """ModelBase 대역: save()가 호출된 객체를 기록한다."""

    saved = []

    def save(self):
        FakeModelBase.saved.append(self)


class FakePluginModuleBase:
    def __init__(self, P, name=None, first_menu=None, scheduler_desc=None):
        self.P = P
        self.name = name


class FakeToolNotify:
    sent = []

    @classmethod
    def send_message(cls, msg, message_id=None):
        cls.sent.append(msg)


def _fake_setup(settings):
    setup = types.ModuleType(f"{PACKAGE}.setup")
    db = types.SimpleNamespace(
        Column=lambda *a, **k: None,
        Integer=None, DateTime=None, String=None, Boolean=None,
    )
    P = types.SimpleNamespace(
        logger=logging.getLogger(LOGGER_NAME),
        ModelSetting=FakeModelSetting(settings),
        package_name="delivery_tracking",
    )
    F = types.SimpleNamespace(
        app=types.SimpleNamespace(app_context=contextlib.nullcontext),
        scheduler=None,
        db=None,
    )
    setup.__dict__.update(
        P=P, F=F, db=db, ModelBase=FakeModelBase, PluginModuleBase=FakePluginModuleBase,
        traceback=traceback,
        render_template=lambda name, **kwargs: (name, kwargs),
        jsonify=lambda data: data,
    )
    return setup


def _fake_sqlalchemy():
    module = types.ModuleType("sqlalchemy")
    for name in ("and_", "desc", "func", "not_", "or_"):
        setattr(module, name, lambda *a, **k: None)
    return module


def load(module_name, settings=None):
    """가짜 FlaskFarm 환경에서 플러그인 모듈을 새로 불러와 돌려준다."""
    for key in [k for k in sys.modules if k == PACKAGE or k.startswith(PACKAGE + ".")]:
        del sys.modules[key]
    package = types.ModuleType(PACKAGE)
    package.__path__ = [str(ROOT)]
    sys.modules[PACKAGE] = package
    sys.modules[f"{PACKAGE}.setup"] = _fake_setup(settings)
    sys.modules["sqlalchemy"] = _fake_sqlalchemy()
    sys.modules["tool"] = types.SimpleNamespace(ToolNotify=FakeToolNotify)
    sys.modules["cloudscraper"] = types.SimpleNamespace(create_scraper=lambda: None)
    FakeModelBase.saved = []
    FakeToolNotify.sent = []
    return importlib.import_module(f"{PACKAGE}.{module_name}")
