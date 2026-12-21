"""택배 조회 결과 문자열을 다루는 순수 함수 모음 (FlaskFarm에 의존하지 않는다)."""
import html
import string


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
