"""택배 조회 결과 문자열을 다루는 순수 함수 모음 (FlaskFarm에 의존하지 않는다)."""
import html
import re
import string
from datetime import datetime

# 상태 문구를 얻지 못한 항목에 표시하는 값
STATUS_UNKNOWN = "상태정보없음"


def first_nonblank(*values, default=None):
    """후보 값들 중 내용이 있는 첫 문자열을 원본 그대로 돌려준다. 없으면 default.

    사이트가 상태 칸을 비워 두면 None 이 아니라 ' ' 나 '&nbsp;' 같은 값이 들어올 수 있다.
    이런 값은 'or' 체인에서 값이 있는 것으로 취급되어 기본값('상태정보없음')으로 대체되지
    않고 빈 줄로 표시되므로, 비어 있는 값은 건너뛰고 다음 후보를 쓴다.
    값이 있을 때는 DB에 저장된 값과의 비교가 달라지지 않도록 가공하지 않고 돌려준다.
    """
    for value in values:
        if isinstance(value, str) and html.unescape(value).strip():
            return value
    return default


def parse_datetime(text, formats):
    """text 를 formats 중 처음 맞는 형식으로 읽어 datetime 으로 돌려준다. 맞는 형식이 없으면 None."""
    for time_format in formats:
        try:
            return datetime.strptime(text, time_format)
        except (TypeError, ValueError):
            continue
    return None


def split_track_nos(raw):
    """설정의 송장번호 문자열('1234, 5678')을 공백 없는 번호 목록으로 나눈다."""
    if not raw:
        return []
    return [t for t in raw.replace(" ", "").split(",") if t]


# 배송이 끝났다는 뜻의 문구(공백·태그를 지운 뒤 비교). '집화완료', '상차완료', '접수완료' 처럼
# 중간 단계에도 '완료'가 들어가므로 '완료' 한 단어만으로는 판정하지 않는다.
DELIVERED_PHRASES = ("배송완료", "배달완료", "배송이완료", "배달이완료", "고객님께물품을전달")


def is_delivered(status):
    """택배사 상태 문구가 배송 완료를 뜻하면 True."""
    if not isinstance(status, str):
        return False
    compact = re.sub(r"\s+", "", re.sub(r"<[^>]*>", "", html.unescape(status)))
    return any(phrase in compact for phrase in DELIVERED_PHRASES)


def has_content(result):
    """조회 결과(dict)에 실제 값이 하나라도 있으면 True. 빈 문자열·공백·None 만 있으면 False."""
    if not isinstance(result, dict):
        return False
    for value in result.values():
        if isinstance(value, str):
            if first_nonblank(value) is not None:
                return True
        elif value is not None:
            return True
    return False


def format_message(template, data):
    """사용자 알림 템플릿의 {키}를 data 값으로 채운다. 쓸 수 없는 템플릿이면 None.

    {title} 처럼 data 에 있는 이름만 허용한다. 알 수 없는 키, 중괄호 오류, 속성·인덱스 접근
    ({title.__class__}, {title[0]}), 위치 인자({}, {0}), 중첩 치환은 모두 None 으로 돌려주어
    호출하는 쪽이 기본 문구로 대신 보낼 수 있게 한다.
    """
    try:
        for _, field, spec, _ in string.Formatter().parse(template):
            if field is None:
                continue
            if field not in data or not field.isidentifier() or "{" in (spec or ""):
                return None
        return template.format_map(data)
    except (ValueError, KeyError, IndexError, AttributeError, TypeError):
        return None
