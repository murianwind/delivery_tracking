"""택배 조회 결과 문자열을 다루는 순수 함수 모음 (FlaskFarm에 의존하지 않는다)."""
import html


def first_text(*values):
    """후보 값들 중 내용이 있는 첫 문자열을 앞뒤 공백을 뺀 채로 돌려준다. 없으면 None.

    사이트가 상태 칸을 비워 두면 None 이 아니라 ' ' 나 '&nbsp;' 같은 값이 들어올 수 있다.
    이런 값은 'or' 체인에서 값이 있는 것으로 취급되어 기본값('상태정보없음')으로 대체되지
    않고 빈 줄로 표시되므로, 비어 있는 값은 건너뛰고 다음 후보를 쓴다.
    """
    for value in values:
        if not isinstance(value, str):
            continue
        text = value.strip()
        if html.unescape(text).strip():
            return text
    return None
