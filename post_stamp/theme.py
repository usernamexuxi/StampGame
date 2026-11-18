"""색·크기·글꼴. 그리기 모듈이 같은 값을 쓰도록 한 곳에 모은다."""

import logging
from functools import lru_cache
from pathlib import Path

import pygame

from post_stamp.rules import Ink

WINDOW_SIZE = (1000, 680)
FPS = 60
TITLE = "직인 찍기 우체국"

PANEL = (255, 248, 230)
PANEL_EDGE = (205, 140, 70)
TEXT = (70, 45, 25)
TEXT_SOFT = (130, 95, 60)
WHITE = (255, 255, 255)
GOOD = (40, 160, 90)
BAD = (215, 60, 50)

CARD_PAPER = (255, 250, 232)
CARD_EDGE = (215, 190, 150)
CARD_RED = (220, 90, 90)
CARD_LINE = (175, 165, 150)

INK_COLORS = {
    Ink.PURPLE: (150, 100, 220),
    Ink.PINK: (240, 110, 180),
    Ink.BLUE: (70, 170, 240),
    Ink.RETURN: (210, 50, 45),
}
INK_LABELS = {
    Ink.PURPLE: "보라",
    Ink.PINK: "핑크",
    Ink.BLUE: "파랑",
    Ink.RETURN: "반송",
}
# 후반 라운드의 헷갈리는 색 변형. 보라↔파랑, 핑크↔보라 쪽으로 기울이되 서로 겹치지는 않게 잡았다.
STAMP_TONES = {
    Ink.PURPLE: [(150, 100, 220), (138, 98, 222), (130, 95, 215)],
    Ink.PINK: [(240, 110, 180), (232, 112, 192), (222, 112, 202)],
    Ink.BLUE: [(70, 170, 240), (80, 155, 238), (90, 140, 235)],
}

FONT_DIR = Path("C:/Windows/Fonts")
# 맑은 고딕 보통(malgun.ttf)은 pygame 에서 ㅌ 받침(같·밭·끝)이 깨져 그려져 쓰지 않는다(2026-11-18 실측).
# 굵은 맑은 고딕과 굴림은 정상이라 대체 후보로 둔다.
FONT_CANDIDATES = ("HanSantteutDotum-Regular.ttf", "gulim.ttc")
FONT_BOLD_CANDIDATES = ("HanSantteutDotum-Bold.ttf", "malgunbd.ttf")

log = logging.getLogger(__name__)


@lru_cache(maxsize=None)
def font(size: int, bold: bool = False) -> pygame.font.Font:
    candidates = FONT_BOLD_CANDIDATES if bold else FONT_CANDIDATES
    for name in candidates:
        path = FONT_DIR / name
        if path.exists():
            return pygame.font.Font(str(path), size)
    log.warning("한글 글꼴(%s)이 없어 기본 글꼴로 대체 — 한글이 깨질 수 있음", ", ".join(candidates))
    return pygame.font.Font(None, size)


def text(surface: pygame.Surface, msg: str, size: int, color, center, bold: bool = False) -> pygame.Rect:
    rendered = font(size, bold).render(msg, True, color)
    rect = rendered.get_rect(center=center)
    surface.blit(rendered, rect)
    return rect
