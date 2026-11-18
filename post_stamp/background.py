"""우체국 사무실 배경(벽 · 분류함 · 시계 · 책상 · 소포). 바뀌지 않으므로 한 번만 그려 둔다."""

import math
import random
from functools import lru_cache

import pygame

from post_stamp import theme

DESK_TOP = 300

WALL = (250, 236, 205)
WALL_STRIPE = (243, 226, 192)
WAINSCOT = (196, 136, 82)
WAINSCOT_LINE = (170, 112, 62)
DESK = (178, 112, 60)
DESK_PLANK_LINE = (150, 90, 46)
DESK_GRAIN = (192, 126, 72)
DESK_EDGE = (122, 70, 34)
PLANK_HEIGHT = 64
GRAIN_LINES_PER_PLANK = 4
DESK_MAT = (58, 104, 82)
DESK_MAT_EDGE = (38, 72, 56)
DESK_MAT_STITCH = (130, 170, 145)
DESK_MAT_RECT = pygame.Rect(36, 330, 548, 272)
CABINET = (140, 86, 46)
CABINET_HOLE = (92, 56, 30)
KRAFT = (206, 160, 104)
KRAFT_DARK = (170, 125, 75)
TWINE = (245, 236, 215)
LETTER_COLORS = ((255, 252, 240), (255, 228, 236), (226, 240, 255), (240, 232, 255))

# 배경 무늬가 실행할 때마다 달라지지 않게 고정 시드를 쓴다.
SCENERY_SEED = 11


def _draw_wall(surf: pygame.Surface) -> None:
    surf.fill(WALL, (0, 0, surf.get_width(), DESK_TOP))
    for x in range(0, surf.get_width(), 40):
        surf.fill(WALL_STRIPE, (x, 0, 18, DESK_TOP))
    wainscot = pygame.Rect(0, DESK_TOP - 70, surf.get_width(), 70)
    surf.fill(WAINSCOT, wainscot)
    for x in range(0, surf.get_width(), 50):
        pygame.draw.line(surf, WAINSCOT_LINE, (x, wainscot.top), (x, wainscot.bottom), 2)
    pygame.draw.line(surf, DESK_EDGE, wainscot.topleft, wainscot.topright, 4)


def _draw_cabinet(surf: pygame.Surface, rng: random.Random) -> None:
    frame = pygame.Rect(590, 80, 400, DESK_TOP - 80)
    pygame.draw.rect(surf, CABINET, frame, border_radius=6)
    plate = pygame.Rect(0, 0, 150, 24)
    plate.midtop = (frame.centerx, frame.top + 6)
    pygame.draw.rect(surf, (215, 175, 90), plate, border_radius=4)
    theme.text(surf, "우편 분류함", 15, (90, 55, 20), plate.center, bold=True)
    cols, rows = 7, 3
    cell_w = (frame.width - 20) // cols
    cell_h = (frame.height - 44) // rows
    for row in range(rows):
        for col in range(cols):
            cell = pygame.Rect(frame.left + 10 + col * cell_w + 3, frame.top + 38 + row * cell_h + 3, cell_w - 6, cell_h - 6)
            pygame.draw.rect(surf, CABINET_HOLE, cell, border_radius=3)
            _fill_cell_with_letters(surf, cell, rng)


def _fill_cell_with_letters(surf: pygame.Surface, cell: pygame.Rect, rng: random.Random) -> None:
    for i in range(rng.randint(0, 3)):
        letter = pygame.Rect(0, 0, cell.width - 12, 16)
        letter.midbottom = (cell.centerx + rng.randint(-3, 3), cell.bottom - 4 - i * 6)
        pygame.draw.rect(surf, rng.choice(LETTER_COLORS), letter, border_radius=2)
        pygame.draw.rect(surf, (200, 185, 160), letter, width=1, border_radius=2)


def _draw_clock(surf: pygame.Surface) -> None:
    center, radius = (40, 160), 30
    pygame.draw.circle(surf, DESK_EDGE, center, radius + 4)
    pygame.draw.circle(surf, theme.WHITE, center, radius)
    for hour in range(12):
        angle = math.radians(hour * 30)
        outer = (center[0] + math.sin(angle) * (radius - 4), center[1] - math.cos(angle) * (radius - 4))
        inner = (center[0] + math.sin(angle) * (radius - 9), center[1] - math.cos(angle) * (radius - 9))
        pygame.draw.line(surf, theme.TEXT, inner, outer, 2)
    pygame.draw.line(surf, theme.TEXT, center, (center[0] + 12, center[1] - 8), 3)
    pygame.draw.line(surf, theme.TEXT, center, (center[0] - 4, center[1] - 22), 2)
    pygame.draw.circle(surf, theme.BAD, center, 3)


def _draw_desk(surf: pygame.Surface, rng: random.Random) -> None:
    desk = pygame.Rect(0, DESK_TOP, surf.get_width(), surf.get_height() - DESK_TOP)
    for top in range(desk.top, desk.bottom, PLANK_HEIGHT):
        plank = pygame.Rect(0, top, desk.right, PLANK_HEIGHT)
        _draw_plank(surf, plank, rng)
    pygame.draw.rect(surf, DESK_EDGE, (0, DESK_TOP - 4, desk.right, 10))
    shadow = pygame.Surface((desk.right, 14), pygame.SRCALPHA)
    for i in range(14):
        pygame.draw.line(shadow, (0, 0, 0, 60 - i * 4), (0, i), (desk.right, i))
    surf.blit(shadow, (0, DESK_TOP + 6))


def _draw_plank(surf: pygame.Surface, plank: pygame.Rect, rng: random.Random) -> None:
    """판자 한 장. 판자마다 색을 조금씩 달리하고, 결은 판자 길이를 따라 길게 흐르게 그린다."""
    shade = rng.uniform(-0.06, 0.06)
    base = tuple(max(0, min(255, int(c * (1 + shade)))) for c in DESK)
    surf.fill(base, plank)
    for _ in range(GRAIN_LINES_PER_PLANK):
        y0 = rng.uniform(plank.top + 6, plank.bottom - 6)
        phase = rng.uniform(0, math.tau)
        wave = rng.uniform(1.5, 3.5)
        color = DESK_GRAIN if rng.random() < 0.6 else DESK_PLANK_LINE
        points = [(x, y0 + math.sin(x / 90 + phase) * wave) for x in range(0, plank.right + 20, 20)]
        pygame.draw.aalines(surf, color, False, points)
    joint_x = rng.randint(120, plank.right - 120)
    pygame.draw.line(surf, DESK_PLANK_LINE, (joint_x, plank.top), (joint_x, plank.bottom), 2)
    pygame.draw.line(surf, DESK_PLANK_LINE, plank.bottomleft, plank.bottomright, 2)


def _drop_shadow(surf: pygame.Surface, rect: pygame.Rect, offset: tuple[int, int] = (8, 8)) -> None:
    shadow = pygame.Surface(rect.inflate(16, 16).size, pygame.SRCALPHA)
    for i in range(8):
        pygame.draw.rect(shadow, (0, 0, 0, 14), shadow.get_rect().inflate(-i * 2, -i * 2), border_radius=12)
    surf.blit(shadow, (rect.left - 8 + offset[0], rect.top - 8 + offset[1]))


def _draw_desk_mat(surf: pygame.Surface) -> None:
    mat = DESK_MAT_RECT
    _drop_shadow(surf, mat, (4, 5))
    pygame.draw.rect(surf, DESK_MAT, mat, border_radius=12)
    pygame.draw.rect(surf, DESK_MAT_EDGE, mat, width=4, border_radius=12)
    stitch = mat.inflate(-16, -16)
    for x in range(stitch.left + 6, stitch.right - 6, 14):
        pygame.draw.line(surf, DESK_MAT_STITCH, (x, stitch.top), (x + 7, stitch.top), 2)
        pygame.draw.line(surf, DESK_MAT_STITCH, (x, stitch.bottom), (x + 7, stitch.bottom), 2)
    for y in range(stitch.top + 6, stitch.bottom - 6, 14):
        pygame.draw.line(surf, DESK_MAT_STITCH, (stitch.left, y), (stitch.left, y + 7), 2)
        pygame.draw.line(surf, DESK_MAT_STITCH, (stitch.right, y), (stitch.right, y + 7), 2)


def _draw_parcel(surf: pygame.Surface) -> None:
    box = pygame.Rect(588, 470, 150, 100)
    _drop_shadow(surf, box.inflate(0, 22).move(0, -11))
    top = [(box.left, box.top), (box.right, box.top), (box.right - 18, box.top - 22), (box.left + 18, box.top - 22)]
    pygame.draw.polygon(surf, KRAFT, top)
    pygame.draw.polygon(surf, KRAFT_DARK, top, 2)
    pygame.draw.rect(surf, KRAFT_DARK, box)
    pygame.draw.rect(surf, DESK_EDGE, box, width=2)
    pygame.draw.line(surf, TWINE, (box.centerx, box.top - 22), (box.centerx, box.bottom), 4)
    pygame.draw.line(surf, TWINE, (box.left, box.centery), (box.right, box.centery), 4)
    label = pygame.Rect(box.left + 12, box.top + 12, 46, 30)
    pygame.draw.rect(surf, theme.WHITE, label)
    pygame.draw.line(surf, theme.CARD_LINE, (label.left + 5, label.top + 11), (label.right - 5, label.top + 11), 2)
    pygame.draw.line(surf, theme.CARD_LINE, (label.left + 5, label.top + 20), (label.right - 12, label.top + 20), 2)


def _draw_pencil_cup(surf: pygame.Surface) -> None:
    cup = pygame.Rect(752, 500, 44, 70)
    _drop_shadow(surf, cup, (6, 6))
    pencils = (((762, 452), (255, 200, 60)), ((775, 444), (90, 160, 230)), ((787, 458), theme.BAD))
    for tip, color in pencils:
        pygame.draw.line(surf, color, tip, (tip[0], cup.top + 10), 7)
        pygame.draw.line(surf, (60, 40, 30), (tip[0], tip[1] - 6), tip, 3)
    pygame.draw.rect(surf, (70, 110, 150), cup, border_radius=6)
    pygame.draw.rect(surf, (45, 75, 105), cup, width=2, border_radius=6)


@lru_cache(maxsize=1)
def office_background() -> pygame.Surface:
    surf = pygame.Surface(theme.WINDOW_SIZE)
    rng = random.Random(SCENERY_SEED)
    _draw_wall(surf)
    _draw_cabinet(surf, rng)
    _draw_clock(surf)
    _draw_desk(surf, rng)
    _draw_desk_mat(surf)
    _draw_parcel(surf)
    _draw_pencil_cup(surf)
    return surf
