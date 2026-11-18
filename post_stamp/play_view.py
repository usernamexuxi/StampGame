"""플레이 화면 배치와 그리기. 클릭 판정에 쓰는 영역도 여기서 정해 그림과 판정이 어긋나지 않게 한다."""

from dataclasses import dataclass

import pygame

from post_stamp import card_art, stamp_tool, theme
from post_stamp.background import office_background
from post_stamp.effects import CardFlight, FloatText
from post_stamp.rules import ROUND_COUNT, ROUND_SECONDS, Card, Ink, RoundState

FRONT_CARD_POS = (70, 255)
BACK_CARD_LIMIT = 6
BACK_CARD_STEP = (16, -26)
BACK_CARD_TILT = 2.5

PAD_ORDER = (Ink.PURPLE, Ink.PINK, Ink.BLUE, Ink.RETURN)
PAD_SIZE = (140, 92)
PAD_LEFT = 820
PAD_TOP = 130
PAD_GAP = 112

TIME_BAR = pygame.Rect(70, 615, 640, 26)


def pad_rect(ink: Ink) -> pygame.Rect:
    return pygame.Rect(PAD_LEFT, PAD_TOP + PAD_ORDER.index(ink) * PAD_GAP, *PAD_SIZE)


def ink_at(pos: tuple[int, int]) -> Ink | None:
    for ink in PAD_ORDER:
        if pad_rect(ink).collidepoint(pos):
            return ink
    return None


def front_card_pos(card: Card) -> tuple[int, int]:
    return (FRONT_CARD_POS[0] + card.shift[0], FRONT_CARD_POS[1] + card.shift[1])


def front_card_rect(card: Card) -> pygame.Rect:
    return pygame.Rect(front_card_pos(card), card_art.CARD_SIZE)


def stamp_zone(card: Card) -> pygame.Rect:
    """직인이 「우표 위」로 인정되는 영역. 우표(또는 빈 우표 자리) 사각형 그대로다."""
    return card_art.STAMP_RECT.move(front_card_pos(card))


@dataclass
class PlayFrame:
    state: RoundState
    total_score: int
    flight: CardFlight | None
    floats: list[FloatText]
    mouse: tuple[int, int]


class CardImageCache:
    """같은 엽서를 매 프레임 다시 그리지 않도록 라운드 동안 그림을 들고 있는다."""

    def __init__(self) -> None:
        self._images: dict[int, pygame.Surface] = {}

    def reset(self) -> None:
        self._images.clear()

    def get(self, card) -> pygame.Surface:
        if card.id not in self._images:
            self._images[card.id] = card_art.card_surface(card)
        return self._images[card.id]


def draw_background(surf: pygame.Surface) -> None:
    surf.blit(office_background(), (0, 0))


def draw_play(surf: pygame.Surface, frame: PlayFrame, cards: CardImageCache) -> None:
    draw_background(surf)
    _draw_deck(surf, frame.state, cards)
    if frame.flight is not None:
        frame.flight.draw(surf)
    _draw_pads(surf, frame.state.held)
    _draw_hud(surf, frame)
    _draw_time_bar(surf, frame.state.seconds_left)
    flight = frame.flight
    if flight is not None and flight.pressing:
        stamp_tool.draw_stamp_tool(surf, frame.mouse, flight.ink, pressing=True)
    else:
        stamp_tool.draw_stamp_tool(surf, frame.mouse, frame.state.held, pressing=False)
    # 도장 커서가 클릭 지점 위를 덮으므로 점수 글자는 도장보다 나중에 그려 가려지지 않게 한다.
    for floating in frame.floats:
        floating.draw(surf)


def _draw_deck(surf: pygame.Surface, state: RoundState, cards: CardImageCache) -> None:
    remaining = state.deck[state.index:]
    if not remaining:
        return
    front_center = pygame.Rect(FRONT_CARD_POS, card_art.CARD_SIZE).center
    behind = remaining[1:BACK_CARD_LIMIT + 1]
    for depth in range(len(behind), 0, -1):
        angle = -depth * BACK_CARD_TILT
        center = (front_center[0] + BACK_CARD_STEP[0] * depth, front_center[1] + BACK_CARD_STEP[1] * depth)
        _blit_card_shadow(surf, center, angle)
        img = pygame.transform.rotate(cards.get(behind[depth - 1]), angle)
        surf.blit(img, img.get_rect(center=center))
    front = front_card_rect(remaining[0])
    _blit_card_shadow(surf, front.center, 0)
    surf.blit(cards.get(remaining[0]), front)


def _blit_card_shadow(surf: pygame.Surface, card_center: tuple[int, int], angle: float) -> None:
    shadow = pygame.transform.rotate(card_art.card_shadow(), angle) if angle else card_art.card_shadow()
    dx, dy = card_art.CARD_SHADOW_OFFSET
    surf.blit(shadow, shadow.get_rect(center=(card_center[0] + dx, card_center[1] + dy)))


def _draw_pads(surf: pygame.Surface, held: Ink | None) -> None:
    for ink in PAD_ORDER:
        rect = pad_rect(ink)
        shadow = pygame.Surface(rect.inflate(10, 10).size, pygame.SRCALPHA)
        pygame.draw.rect(shadow, (0, 0, 0, 70), shadow.get_rect(), border_radius=14)
        surf.blit(shadow, rect.inflate(10, 10).move(5, 7))
        pygame.draw.rect(surf, (45, 40, 40), rect.inflate(10, 10), border_radius=14)
        pygame.draw.rect(surf, theme.INK_COLORS[ink], rect, border_radius=10)
        pygame.draw.circle(surf, theme.WHITE, (rect.left + 14, rect.top + 14), 5)
        if ink is Ink.RETURN:
            theme.text(surf, theme.INK_LABELS[ink], 24, theme.WHITE, rect.center, bold=True)
        if ink is held:
            pygame.draw.rect(surf, theme.WHITE, rect.inflate(18, 18), width=4, border_radius=16)


def _draw_hud(surf: pygame.Surface, frame: PlayFrame) -> None:
    state = frame.state
    panel = pygame.Rect(20, 14, 960, 56)
    pygame.draw.rect(surf, theme.PANEL, panel, border_radius=14)
    pygame.draw.rect(surf, theme.PANEL_EDGE, panel, width=3, border_radius=14)
    left = len(state.deck) - state.index
    items = (
        f"라운드 {state.round_no}/{ROUND_COUNT}",
        f"남은 엽서 {left}/{len(state.deck)}",
        f"점수 {frame.total_score + state.score:,}",
        f"콤보 x{state.combo}" if state.combo >= 2 else "",
    )
    for i, item in enumerate(items):
        theme.text(surf, item, 24, theme.TEXT, (140 + i * 240, panel.centery), bold=True)


def _draw_time_bar(surf: pygame.Surface, seconds_left: float) -> None:
    ratio = seconds_left / ROUND_SECONDS
    pygame.draw.rect(surf, theme.PANEL, TIME_BAR.inflate(8, 8), border_radius=16)
    fill = TIME_BAR.copy()
    fill.width = int(TIME_BAR.width * ratio)
    color = theme.GOOD if ratio > 0.3 else theme.BAD
    if fill.width > 0:
        pygame.draw.rect(surf, color, fill, border_radius=12)
    pygame.draw.rect(surf, theme.PANEL_EDGE, TIME_BAR.inflate(8, 8), width=3, border_radius=16)
    whole = int(seconds_left + 0.999)
    label = pygame.Rect(0, 0, 76, 38)
    label.center = (TIME_BAR.right + 52, TIME_BAR.centery)
    pygame.draw.rect(surf, theme.PANEL, label, border_radius=12)
    pygame.draw.rect(surf, theme.PANEL_EDGE, label, width=3, border_radius=12)
    theme.text(surf, f"{whole // 60}:{whole % 60:02d}", 26, theme.TEXT, label.center, bold=True)
