# 직인 찍기 우체국

우표 색을 보고 같은 색 인주로 직인을 찍는 마우스 게임입니다. Python과 pygame으로 만들었습니다.

![플레이 화면](docs/images/play.png)

## 다운로드

**[StampGame.exe 내려받기](https://github.com/usernamexuxi/StampGame/releases/latest/download/StampGame.exe)** (Windows, 설치 없이 바로 실행)

처음 실행할 때 Windows가 「PC 보호」 창을 띄우면 **추가 정보 → 실행**을 누르세요. 지난 버전은 [Releases](https://github.com/usernamexuxi/StampGame/releases)에 있습니다.

## 실행 (소스로)

Python 3.10 이상이 필요합니다.

```bash
pip install -r requirements.txt
python main.py
```

창을 닫거나 `ESC`를 누르면 끝납니다.

### 실행 파일(exe) 만들기

Python이 없는 Windows PC에서도 돌아가는 `StampGame.exe` 하나를 만듭니다.

```bat
py -3.13 -m venv .venv
.venv\Scripts\python.exe -m pip install -r requirements-dev.txt
build_release.bat
```

`build_release.bat`은 테스트를 먼저 돌리고, 통과하면 `dist\StampGame.exe`를 만듭니다. 이 파일 하나만 넘기면 됩니다. 개발 중에는 `run.bat`으로 바로 실행해 볼 수 있습니다.

## 하는 법

1. 오른쪽 인주(보라 · 핑크 · 파랑 · 반송) 중 하나를 클릭해 도장에 묻힙니다.
2. 맨 앞 엽서의 우표 위를 클릭해 직인을 찍습니다.

- 우표와 **같은 색** 인주로 찍습니다.
- 우표가 **없는** 엽서는 **반송** 인주로 우표 자리(점선 동그라미)에 찍습니다.
- 인주 한 번에 한 장만 찍힙니다. 찍고 나면 다시 인주를 눌러야 합니다.
- 엽서는 장마다 위치가 조금씩 어긋나 있습니다. 매번 우표를 다시 노려야 합니다.

## 점수

| 찍은 자리 | 점수 | 연속 보너스 |
|---|---|---|
| 우표 가운데에서 5px 이내 | +150 | 받음 · 이어감 |
| 20px 이내 | +100 | 받음 · 이어감 |
| 35px 이내 (좀 빗겨남) | +30 | 없음 · 그대로 |
| 그보다 멀지만 우표 위 (많이 빗겨남) | +10 | 끊김 |
| 엽서 위지만 우표 밖 (너무 빗나감) | 0, 엽서가 남아 다시 찍어야 함 | 끊김 |
| 다른 색 (틀림) — 어디에 찍든 | −100 | 끊김 |

- 연속 보너스는 연속 장수 × 10점이며 최대 200점입니다.
- 엽서가 나오고 1초 안에 맞는 색으로 우표 위(많이 빗겨남 제외)에 찍으면 빠르기 보너스 +50점.
- 라운드를 시간 안에 끝내면 남은 초 × 10점을 더 받습니다.
- 점수는 마이너스까지 내려갈 수 있습니다. 0점 이하로 끝난 판은 최고 점수로 남지 않습니다.
- 결과 화면의 「틀림」에는 다른 색을 고른 경우만 셉니다.

## 라운드

라운드는 10개이고, 라운드마다 1분이 주어집니다. 시간 안에 엽서를 다 처리하지 못하면 게임이 끝납니다.

| 라운드 | 1 | 4 | 7 | 10 |
|---|---|---|---|---|
| 엽서 | 12장 | 24장 | 36장 | 48장 |
| 한 장당 시간 | 5초 | 2.5초 | 1.7초 | 1.25초 |

뒤 라운드로 갈수록 이렇게 어려워집니다.

- 반송 엽서가 늘어납니다(10% → 35%).
- 3라운드부터 비슷한 색의 우표가 섞이고, 6라운드부터는 더 비슷해집니다.
- 엽서 위치가 더 크게 어긋납니다(±10px → ±40px).

## 숫자 바꾸기

시간, 장수, 점수, 판정 거리는 모두 [`post_stamp/rules.py`](post_stamp/rules.py) 맨 위의 상수에 모여 있습니다.

| 상수 | 뜻 |
|---|---|
| `ROUND_SECONDS` | 라운드 시간(초) |
| `FIRST_ROUND_CARDS`, `CARDS_ADDED_PER_ROUND` | 첫 라운드 장수, 라운드마다 늘어나는 장수 |
| `PERFECT_RADIUS`, `GOOD_RADIUS`, `NEAR_RADIUS` | 판정 거리(px) |
| `ACCURACY_POINTS`, `WRONG_PENALTY` | 점수와 감점 |
| `QUICK_SECONDS`, `QUICK_BONUS` | 빠르기 보너스 시간(초)과 점수 |

## 테스트

```bash
python -m unittest discover -s tests -t .
```

화면 없이도 돌아갑니다. 게임 흐름 시험은 SDL의 dummy 드라이버를 씁니다.

## 폴더 구성

```
main.py                 창을 띄우고 이벤트를 넘긴다
post_stamp/
  rules.py              점수 · 라운드 · 엽서 만들기 (pygame 을 모르는 순수 로직)
  game.py               장면 전환과 클릭 처리
  play_view.py          플레이 화면 배치와 그리기, 클릭 판정 영역
  menu_view.py          타이틀 · 라운드 결과 · 게임 오버 화면
  card_art.py           엽서 · 우표 · 직인 그림
  stamp_tool.py         마우스 커서로 쓰는 도장 그림
  background.py         우체국 사무실 배경
  effects.py            엽서 날아가기, 점수 글자
  best_score.py         최고 점수 저장 (~/.post_stamp_best.json)
  theme.py              색 · 글꼴
tests/                  규칙 · 최고 점수 · 게임 흐름 시험
docs/design/            설계 문서
```

## 참고

- 그림은 외부 이미지 없이 모두 pygame 도형으로 그렸습니다.
- 한글 글꼴은 Windows에 들어 있는 한산뜻돋움을 쓰고, 없으면 굴림·맑은 고딕 굵게로 대신합니다. 그마저 없으면(Windows가 아닌 경우 등) 한글이 깨져 보일 수 있습니다.
