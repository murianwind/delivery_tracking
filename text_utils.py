"""택배 조회 결과 문자열을 다루는 순수 함수 모음 (FlaskFarm에 의존하지 않는다)."""
import html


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
