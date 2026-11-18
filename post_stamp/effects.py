"""찍은 엽서가 날아가는 연출과 떠오르는 점수 글자. 연출이 도는 동안은 입력을 막는다."""

import math
from dataclasses import dataclass

import pygame

from post_stamp import theme
from post_stamp.rules import Ink, StampResult

CORRECT_FLIGHT_SECONDS = 0.25
WRONG_FLIGHT_SECONDS = 0.55
WRONG_SHAKE_SECONDS = 0.25
FLOAT_TEXT_SECONDS = 0.8
PRESS_SECONDS = 0.12
# 클릭 지점 위는 직인 자국과 도장 커서가 차지하므로 도장 오른쪽 옆에서 띄운다.
FLOAT_TEXT_SIDE = 130
FLOAT_TEXT_LIFT = 60


@dataclass
class CardFlight:
    image: pygame.Surface
    origin: tuple[int, int]
    result: StampResult
    ink: Ink
    elapsed: float = 0.0

    @property
    def pressing(self) -> bool:
        return self.elapsed < PRESS_SECONDS

    @property
    def motion_seconds(self) -> float:
        return CORRECT_FLIGHT_SECONDS if self.result == "correct" else WRONG_FLIGHT_SECONDS

    @property
    def done(self) -> bool:
        return self.elapsed >= PRESS_SECONDS + self.motion_seconds

    def update(self, dt: float) -> None:
        self.elapsed += dt

    def draw(self, surf: pygame.Surface) -> None:
        x, y = self.origin
        moving = self.elapsed - PRESS_SECONDS
        if moving < 0:
            img = self.image
        elif self.result == "correct":
            p = min(1.0, moving / self.motion_seconds)
            x += int(p * p * 700)
            y -= int(p * 260)
            img = pygame.transform.rotate(self.image, -p * 25)
        elif moving < WRONG_SHAKE_SECONDS:
            x += int(math.sin(moving * 60) * 12)
            img = self.image
        else:
            p = (moving - WRONG_SHAKE_SECONDS) / (self.motion_seconds - WRONG_SHAKE_SECONDS)
            y += int(p * p * 520)
            img = pygame.transform.rotate(self.image, p * 20)
        rect = img.get_rect(center=(x + self.image.get_width() // 2, y + self.image.get_height() // 2))
        surf.blit(img, rect)


@dataclass
class FloatText:
    message: str
    color: tuple[int, int, int]
    pos: tuple[int, int]
    elapsed: float = 0.0

    @property
    def done(self) -> bool:
        return self.elapsed >= FLOAT_TEXT_SECONDS

    def update(self, dt: float) -> None:
        self.elapsed += dt

    def draw(self, surf: pygame.Surface) -> None:
        rise = int(self.elapsed / FLOAT_TEXT_SECONDS * 50)
        center = (self.pos[0] + FLOAT_TEXT_SIDE, self.pos[1] - FLOAT_TEXT_LIFT - rise)
        theme.text(surf, self.message, 30, theme.WHITE, (center[0] + 2, center[1] + 2), bold=True)
        theme.text(surf, self.message, 30, self.color, center, bold=True)
