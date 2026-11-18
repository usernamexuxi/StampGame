"""엽서·우표·직인 그림. 도형만으로 그린다(외부 그림 파일 없음)."""

from functools import lru_cache

import pygame

from post_stamp import theme
from post_stamp.rules import Card, Ink

CARD_SIZE = (500, 320)
STAMP_RECT = pygame.Rect(380, 28, 92, 112)
POSTMARK_RADIUS = 44
PERFORATION_GAP = 12


CARD_SHADOW_OFFSET = (6, 9)
CARD_SHADOW_SPREAD = 8


@lru_cache(maxsize=1)
def card_shadow() -> pygame.Surface:
    """엽서 크기의 흐린 그림자. 책상 위에 놓인 느낌을 준다."""
    w, h = CARD_SIZE
    spread = CARD_SHADOW_SPREAD
    surf = pygame.Surface((w + spread * 2, h + spread * 2), pygame.SRCALPHA)
    for i in range(spread):
        pygame.draw.rect(surf, (0, 0, 0, 12), surf.get_rect().inflate(-i * 2, -i * 2), border_radius=14)
    return surf


def card_surface(card: Card) -> pygame.Surface:
    surf = pygame.Surface(CARD_SIZE, pygame.SRCALPHA)
    body = surf.get_rect()
    pygame.draw.rect(surf, theme.CARD_PAPER, body, border_radius=10)
    pygame.draw.rect(surf, theme.CARD_EDGE, body, width=2, border_radius=10)
    theme.text(surf, "우  편  엽  서", 26, theme.CARD_RED, (body.centerx - 40, 52), bold=True)
    _draw_address(surf, "보내는 사람", (34, 110))
    _draw_address(surf, "받는 사람", (230, 205))
    if card.stamp is None:
        _draw_empty_stamp_spot(surf)
    else:
        _draw_stamp(surf, card)
    return surf


def _draw_address(surf: pygame.Surface, label: str, origin: tuple[int, int]) -> None:
    x, y = origin
    label_img = theme.font(15).render(label, True, theme.TEXT_SOFT)
    surf.blit(label_img, (x, y))
    pygame.draw.line(surf, theme.CARD_LINE, (x, y + 30), (x + 200, y + 30), 2)
    pygame.draw.line(surf, theme.CARD_LINE, (x, y + 52), (x + 200, y + 52), 2)
    for i in range(6):
        box_x = x + i * 26 + (14 if i >= 3 else 0)
        pygame.draw.rect(surf, theme.CARD_RED, (box_x, y + 64, 22, 26), width=2)


def _draw_empty_stamp_spot(surf: pygame.Surface) -> None:
    center = STAMP_RECT.center
    for angle in range(0, 360, 20):
        arc_rect = pygame.Rect(0, 0, 84, 84)
        arc_rect.center = center
        start = angle * 3.14159 / 180
        pygame.draw.arc(surf, theme.CARD_RED, arc_rect, start, start + 0.18, 2)
    theme.text(surf, "우표", 18, theme.CARD_RED, center)


def _draw_stamp(surf: pygame.Surface, card: Card) -> None:
    color = theme.STAMP_TONES[card.stamp][card.tone]
    pygame.draw.rect(surf, theme.WHITE, STAMP_RECT)
    inner = STAMP_RECT.inflate(-14, -14)
    pygame.draw.rect(surf, color, inner)
    _draw_perforation(surf)
    _PATTERNS[card.pattern % len(_PATTERNS)](surf, inner)
    theme.text(surf, "380", 13, theme.WHITE, (inner.right - 16, inner.bottom - 10), bold=True)


def _draw_perforation(surf: pygame.Surface) -> None:
    r = STAMP_RECT
    for x in range(r.left, r.right + 1, PERFORATION_GAP):
        pygame.draw.circle(surf, theme.CARD_PAPER, (x, r.top), 3)
        pygame.draw.circle(surf, theme.CARD_PAPER, (x, r.bottom), 3)
    for y in range(r.top, r.bottom + 1, PERFORATION_GAP):
        pygame.draw.circle(surf, theme.CARD_PAPER, (r.left, y), 3)
        pygame.draw.circle(surf, theme.CARD_PAPER, (r.right, y), 3)


def _pattern_house(surf: pygame.Surface, area: pygame.Rect) -> None:
    cx, cy = area.center
    pygame.draw.polygon(surf, theme.WHITE, [(cx - 24, cy), (cx, cy - 24), (cx + 24, cy)])
    pygame.draw.rect(surf, theme.WHITE, (cx - 18, cy, 36, 26))


def _pattern_flower(surf: pygame.Surface, area: pygame.Rect) -> None:
    cx, cy = area.center
    for dx, dy in ((0, -14), (14, 0), (0, 14), (-14, 0)):
        pygame.draw.circle(surf, theme.WHITE, (cx + dx, cy + dy - 6), 10)
    pygame.draw.circle(surf, (255, 220, 90), (cx, cy - 6), 8)


def _pattern_mountain(surf: pygame.Surface, area: pygame.Rect) -> None:
    cx, cy = area.center
    pygame.draw.circle(surf, (255, 225, 110), (cx + 16, cy - 20), 10)
    pygame.draw.polygon(surf, theme.WHITE, [(cx - 32, cy + 22), (cx - 6, cy - 12), (cx + 20, cy + 22)])
    pygame.draw.polygon(surf, theme.WHITE, [(cx - 4, cy + 22), (cx + 16, cy - 2), (cx + 34, cy + 22)])


def _pattern_envelope(surf: pygame.Surface, area: pygame.Rect) -> None:
    env = pygame.Rect(0, 0, 54, 36)
    env.center = (area.centerx, area.centery - 4)
    pygame.draw.rect(surf, theme.WHITE, env, width=3)
    pygame.draw.lines(surf, theme.WHITE, False, [env.topleft, env.center, env.topright], 3)


_PATTERNS = (_pattern_house, _pattern_flower, _pattern_mountain, _pattern_envelope)


def draw_postmark(surf: pygame.Surface, center: tuple[int, int], ink: Ink) -> None:
    color = theme.INK_COLORS[ink]
    mark = pygame.Surface((POSTMARK_RADIUS * 4, POSTMARK_RADIUS * 2 + 4), pygame.SRCALPHA)
    c = (POSTMARK_RADIUS + 2, POSTMARK_RADIUS + 2)
    # 아래 우표 그림과 글자가 겹쳐 직인 글자를 못 읽게 되므로 고리 안을 종이색으로 덮는다.
    pygame.draw.circle(mark, (*theme.CARD_PAPER, 200), c, POSTMARK_RADIUS - 9)
    pygame.draw.circle(mark, color, c, POSTMARK_RADIUS, 4)
    pygame.draw.circle(mark, color, c, POSTMARK_RADIUS - 9, 2)
    theme.text(mark, "반송" if ink is Ink.RETURN else "우체국", 17, color, c, bold=True)
    for i in range(3):
        y = c[1] - 14 + i * 14
        pygame.draw.line(mark, color, (c[0] + POSTMARK_RADIUS + 6, y), (mark.get_width() - 4, y), 3)
    mark.set_alpha(225)
    surf.blit(mark, (center[0] - c[0], center[1] - c[1]))
