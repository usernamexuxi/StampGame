"""타이틀 · 라운드 결과 · 게임 오버 화면. 그린 단추 목록을 돌려주어 클릭 판정에 그대로 쓴다."""

from dataclasses import dataclass
from typing import Literal

import pygame

from post_stamp import theme
from post_stamp.play_view import draw_background
from post_stamp.rules import ROUND_COUNT, ROUND_SECONDS

Action = Literal["start", "next_round", "restart", "title"]


@dataclass(frozen=True)
class Button:
    rect: pygame.Rect
    label: str
    action: Action


@dataclass(frozen=True)
class RoundSummary:
    round_no: int
    score: int
    time_bonus: int
    correct: int
    wrong: int
    total_score: int


@dataclass(frozen=True)
class GameOverSummary:
    total_score: int
    correct: int
    wrong: int
    best: int | None
    new_record: bool
    timed_out_round: int | None


def duration_text(seconds: int) -> str:
    minutes, rest = divmod(seconds, 60)
    if rest == 0:
        return f"{minutes}분"
    if minutes == 0:
        return f"{rest}초"
    return f"{minutes}분 {rest}초"


def accuracy_text(correct: int, wrong: int) -> str:
    stamped = correct + wrong
    if stamped == 0:
        return "-"
    return f"{correct * 100 // stamped}%"


def _panel(surf: pygame.Surface, height: int) -> pygame.Rect:
    panel = pygame.Rect(0, 0, 720, height)
    panel.center = (500, 340)
    pygame.draw.rect(surf, theme.PANEL, panel, border_radius=24)
    pygame.draw.rect(surf, theme.PANEL_EDGE, panel, width=4, border_radius=24)
    return panel


def _buttons(surf: pygame.Surface, specs: list[tuple[str, Action]], y: int) -> list[Button]:
    buttons = []
    width, gap = 220, 30
    start_x = 500 - (len(specs) * width + (len(specs) - 1) * gap) // 2
    for i, (label, action) in enumerate(specs):
        rect = pygame.Rect(start_x + i * (width + gap), y, width, 60)
        pygame.draw.rect(surf, (40, 110, 210), rect, border_radius=30)
        pygame.draw.rect(surf, theme.WHITE, rect, width=3, border_radius=30)
        theme.text(surf, label, 26, theme.WHITE, rect.center, bold=True)
        buttons.append(Button(rect, label, action))
    return buttons


def _lines(surf: pygame.Surface, lines: list[str], top: int, size: int = 24) -> None:
    for i, line in enumerate(lines):
        theme.text(surf, line, size, theme.TEXT, (500, top + i * (size + 14)))


def draw_title(surf: pygame.Surface, best: int | None) -> list[Button]:
    draw_background(surf)
    panel = _panel(surf, 520)
    theme.text(surf, theme.TITLE, 54, (200, 70, 40), (500, panel.top + 70), bold=True)
    _lines(surf, [
        "우표와 같은 색 인주를 누르고, 엽서의 우표 위를 클릭해 직인을 찍으세요.",
        "우표가 없는 엽서는 「반송」 인주로 우표 자리에 찍습니다.",
        "인주 한 번에 한 장만 찍힙니다.",
        "우표 한가운데에 가까울수록 점수가 높고, 많이 빗겨나거나 색이 틀리면 감점입니다.",
        f"라운드 {ROUND_COUNT}개 · 라운드마다 {duration_text(ROUND_SECONDS)} · 뒤로 갈수록 엽서가 늘어납니다.",
    ], panel.top + 150, size=19)
    theme.text(surf, f"최고 점수  {best:,}" if best is not None else "최고 점수  -", 26, theme.TEXT_SOFT, (500, panel.top + 340), bold=True)
    return _buttons(surf, [("게임 시작", "start")], panel.top + 400)


def draw_round_result(surf: pygame.Surface, summary: RoundSummary) -> list[Button]:
    draw_background(surf)
    panel = _panel(surf, 460)
    theme.text(surf, f"라운드 {summary.round_no} 완료!", 44, theme.GOOD, (500, panel.top + 65), bold=True)
    _lines(surf, [
        f"이번 라운드 점수  {summary.score:,}",
        f"남은 시간 보너스  +{summary.time_bonus:,}",
        f"정확도  {accuracy_text(summary.correct, summary.wrong)}  (맞음 {summary.correct} · 틀림 {summary.wrong})",
        f"누적 점수  {summary.total_score:,}",
    ], panel.top + 140)
    is_last = summary.round_no >= ROUND_COUNT
    label = "최종 결과 보기" if is_last else "다음 라운드"
    return _buttons(surf, [(label, "next_round")], panel.top + 360)


def draw_game_over(surf: pygame.Surface, summary: GameOverSummary) -> list[Button]:
    draw_background(surf)
    panel = _panel(surf, 480)
    if summary.timed_out_round is None:
        headline, color = "모든 라운드 완료!", theme.GOOD
    else:
        headline, color = f"라운드 {summary.timed_out_round}에서 시간 초과", theme.BAD
    theme.text(surf, headline, 42, color, (500, panel.top + 65), bold=True)
    best_line = f"최고 점수  {summary.best:,}" if summary.best is not None else "최고 점수  -"
    _lines(surf, [
        f"최종 점수  {summary.total_score:,}",
        f"정확도  {accuracy_text(summary.correct, summary.wrong)}  (맞음 {summary.correct} · 틀림 {summary.wrong})",
        best_line + ("   ★ 신기록!" if summary.new_record else ""),
    ], panel.top + 150, size=26)
    return _buttons(surf, [("다시 하기", "restart"), ("처음으로", "title")], panel.top + 380)
