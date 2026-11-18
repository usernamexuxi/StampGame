"""마우스 커서로 쓰는 도장 그림. 그라데이션이 많아 인주별로 한 번만 그려 두고 재사용한다."""

from functools import lru_cache

import pygame

from post_stamp import theme
from post_stamp.rules import Ink

TOOL_SIZE = (140, 190)
# 고무 바닥 중심. 커서 위치(찍히는 자리)가 여기에 오도록 그린다.
HOTSPOT = (70, 182)
PRESS_DEPTH = 10

RUBBER_DRY = (165, 160, 155)
WOOD_LIGHT = (222, 150, 80)
WOOD_MID = (186, 112, 52)
WOOD_DARK = (120, 66, 28)
GOLD = (255, 214, 120)
KNOB_DARK = (150, 10, 20)
KNOB_LIGHT = (255, 90, 90)
NECK_LIGHT = (245, 235, 220)
NECK_DARK = (170, 150, 130)


def _lerp(a: tuple[int, int, int], b: tuple[int, int, int], t: float) -> tuple[int, int, int]:
    return tuple(int(a[i] + (b[i] - a[i]) * t) for i in range(3))


def _vertical_gradient(surf: pygame.Surface, rect: pygame.Rect, top, bottom) -> None:
    for i in range(rect.height):
        color = _lerp(top, bottom, i / max(1, rect.height - 1))
        pygame.draw.line(surf, color, (rect.left, rect.top + i), (rect.right - 1, rect.top + i))


def _draw_rubber(surf: pygame.Surface, ink_color) -> None:
    rubber = pygame.Rect(0, 0, 100, 14)
    rubber.midbottom = HOTSPOT
    pygame.draw.rect(surf, ink_color, rubber, border_radius=4)
    pygame.draw.rect(surf, _lerp(ink_color, (0, 0, 0), 0.35), rubber, width=2, border_radius=4)


def _draw_block(surf: pygame.Surface, ink_color) -> None:
    front = pygame.Rect(0, 0, 116, 40)
    front.midbottom = (HOTSPOT[0], HOTSPOT[1] - 12)
    face = pygame.Surface(front.size, pygame.SRCALPHA)
    _vertical_gradient(face, face.get_rect(), WOOD_MID, WOOD_DARK)
    mask = pygame.Surface(front.size, pygame.SRCALPHA)
    pygame.draw.rect(mask, (255, 255, 255, 255), mask.get_rect(), border_radius=8)
    face.blit(mask, (0, 0), special_flags=pygame.BLEND_RGBA_MIN)
    surf.blit(face, front)
    pygame.draw.rect(surf, WOOD_DARK, front, width=2, border_radius=8)
    pygame.draw.rect(surf, GOLD, front.inflate(-14, -12), width=1, border_radius=5)
    theme.text(surf, "우 체 국", 15, GOLD, front.center, bold=True)

    top_y = front.top
    top_face = [(front.left + 2, top_y), (front.right - 2, top_y), (front.right - 16, top_y - 24), (front.left + 16, top_y - 24)]
    pygame.draw.polygon(surf, WOOD_LIGHT, top_face)
    pygame.draw.polygon(surf, WOOD_DARK, top_face, 2)
    window = pygame.Rect(0, 0, 60, 14)
    window.center = (HOTSPOT[0], top_y - 12)
    pygame.draw.ellipse(surf, _lerp(ink_color, (0, 0, 0), 0.25), window)
    pygame.draw.ellipse(surf, WOOD_DARK, window, 2)


def _draw_neck(surf: pygame.Surface) -> None:
    neck = pygame.Rect(0, 0, 22, 34)
    neck.midbottom = (HOTSPOT[0], HOTSPOT[1] - 74)
    for i in range(neck.width):
        t = abs(i - neck.width * 0.35) / neck.width
        pygame.draw.line(surf, _lerp(NECK_LIGHT, NECK_DARK, min(1.0, t * 1.6)), (neck.left + i, neck.top), (neck.left + i, neck.bottom))
    pygame.draw.ellipse(surf, NECK_DARK, (neck.left - 4, neck.bottom - 6, neck.width + 8, 10))


def _draw_knob(surf: pygame.Surface) -> None:
    center = (HOTSPOT[0], HOTSPOT[1] - 136)
    radius = 38
    highlight = (center[0] - 12, center[1] - 14)
    for r in range(radius, 0, -1):
        t = 1 - r / radius
        cx = int(center[0] + (highlight[0] - center[0]) * t)
        cy = int(center[1] + (highlight[1] - center[1]) * t)
        pygame.draw.circle(surf, _lerp(KNOB_DARK, KNOB_LIGHT, t ** 0.8), (cx, cy), r)
    shine = pygame.Surface((30, 18), pygame.SRCALPHA)
    pygame.draw.ellipse(shine, (255, 255, 255, 190), shine.get_rect())
    surf.blit(shine, (center[0] - 26, center[1] - 30))
    pygame.draw.circle(surf, (110, 0, 10), center, radius, 2)


@lru_cache(maxsize=None)
def tool_image(ink: Ink | None) -> pygame.Surface:
    surf = pygame.Surface(TOOL_SIZE, pygame.SRCALPHA)
    ink_color = RUBBER_DRY if ink is None else theme.INK_COLORS[ink]
    _draw_rubber(surf, ink_color)
    _draw_block(surf, ink_color)
    _draw_neck(surf)
    _draw_knob(surf)
    return surf


def draw_stamp_tool(surf: pygame.Surface, pos: tuple[int, int], ink: Ink | None, pressing: bool) -> None:
    """pos 는 찍히는 자리. pressing 이면 꾹 눌린 모양으로 낮고 넓게 그린다."""
    image = tool_image(ink)
    if not pressing:
        surf.blit(image, (pos[0] - HOTSPOT[0], pos[1] - HOTSPOT[1]))
        return
    w, h = image.get_size()
    squashed = pygame.transform.smoothscale(image, (int(w * 1.06), h - PRESS_DEPTH))
    surf.blit(squashed, (pos[0] - squashed.get_width() // 2, pos[1] - squashed.get_height() + (h - HOTSPOT[1])))
