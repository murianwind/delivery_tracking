# delivery_tracking  
## 택배 추적 알리미

이 프로젝트는 다양한 택배 서비스의 배송 상태를 추적하고 알림을 제공하는 애플리케이션입니다.

## 기능

- 여러 택배 회사의 배송 상태 자동 추적
- 배송 상태 변경 시 알림 제공
- 택배 정보 목록 관리
- 주기적인 배송 상태 업데이트

## 지원 택배사

- 대한통운
- 경동택배
- 한진택배
- 우체국택배
- 롯데택배
- 로젠택배

## 설치 방법

1. 리포지토리 클론
```bash
git clone https://github.com/murianwind/delivery_tracking.git
```

2. 필요한 패키지 설치
```bash
pip install -r requirements.txt
```

## 사용 방법

1. 설정 메뉴에서 사용할 택배사를 선택
2. 추적할 택배 번호 입력
3. 스케줄러 설정 (기본값: 1시간 간격)
4. 알림 설정 구성

배송이 끝난(자동 감지 또는 목록의 '배송완료' 버튼) 송장번호가 설정에 다시 들어오면 알림 없이 설정에서 빠집니다. 같은 번호를 새 택배로 다시 추적하려면 목록에서 이전 항목을 삭제한 뒤 번호를 넣어 주세요.

## 개발

- 개발과 PR은 `dev` 브랜치에서 합니다. PR을 만들 때 대상(base) 브랜치를 `dev`로 골라 주세요.
- `dev`에 머지되면 GitHub Actions가 검사를 통과한 내용을 `main`에 새 커밋으로 반영합니다. 이때 `.github`(Dependabot 설정 `.github/dependabot.yml`만 남김)와 `tests`는 빠집니다.
- Dependabot 갱신 PR은 `dev`로 올라옵니다. 보안 갱신 PR이 `main`으로 오면 머지하지 말고 닫은 뒤, 같은 변경을 `dev`에 반영해 주세요.
- `main`은 FlaskFarm이 설치·업데이트하는 배포본이므로 직접 커밋하지 않습니다. `main`에 배포 커밋이 아닌 커밋이 있으면 반영이 멈춥니다. 그때는 그 변경을 `dev`로 옮긴 뒤 아래를 실행하고, 최신 `dev`의 publish-main 실행을 다시 돌려 주세요.

```bash
git switch main && git pull --ff-only
git rm -rq --ignore-unmatch .github tests
git commit --allow-empty -m "publish: 직접 변경을 dev로 옮김"
git push origin main
```

## 개발자

- Murian

원작: [dbswnschl](https://github.com/dbswnschl/delivery_tracking) 님의 delivery_tracking 프로젝트를 기반으로 개선·유지보수하고 있습니다.

## 라이센스

이 프로젝트는 Apache License 2.0으로 배포됩니다. 자세한 내용은 [LICENSE](LICENSE)를 참고하세요.

## 프로젝트 구조

- `__init__.py`: 플러그인 로드 시 `cloudscraper` 설치 여부 확인
- `setup.py`: 플러그인 설정(메뉴, DB 사용 등)
- `mod_basic.py`: 메인 모듈(설정, 목록, 스케줄러, 알림 전송)
- `carriers.py`: 택배사별 조회 로직(요약·상세 조회, 정규식 파싱)
- `text_utils.py`: 조회 결과 문자열 처리(FlaskFarm 비의존 순수 함수)
- `model.py`: 데이터베이스 모델
- `templates/`: 웹 인터페이스 템플릿
- `static/`: 정적 파일(`manifest.json`, 아이콘)
- `requirements.txt`: 필요한 패키지 목록
- `tests/`: 단위 테스트 (`python -m unittest discover -s tests`)

## 버전

현재 버전: 0.0.0.3
