"""게임 규칙. 화면(pygame)을 모르는 순수 로직이라 단독으로 시험한다."""

import random
from dataclasses import dataclass
from enum import Enum
from typing import Literal

ROUND_COUNT = 10
ROUND_SECONDS = 60

FIRST_ROUND_CARDS = 12
CARDS_ADDED_PER_ROUND = 4

PERFECT_RADIUS = 5
GOOD_RADIUS = 20
NEAR_RADIUS = 35
COMBO_STEP_POINTS = 10
COMBO_BONUS_CAP = 200
WRONG_PENALTY = 100
TIME_BONUS_PER_SECOND = 10
QUICK_SECONDS = 1.0
QUICK_BONUS = 50

FIRST_ROUND_RETURN_RATIO = 0.10
LAST_ROUND_RETURN_RATIO = 0.35
TONE_ONE_FROM_ROUND = 3
TONE_TWO_FROM_ROUND = 6
PATTERN_COUNT = 4
# 엽서가 늘 같은 자리면 마우스를 우표 위에 둔 채 인주만 오가면 되므로, 엽서마다 위치를 어긋나게 한다.
FIRST_ROUND_SHIFT = (10, 6)
LAST_ROUND_SHIFT = (40, 24)

Status = Literal["playing", "cleared", "timeout"]
StampResult = Literal["correct", "wrong", "missed", "ignored"]


class Ink(Enum):
    PURPLE = "purple"
    PINK = "pink"
    BLUE = "blue"
    RETURN = "return"


STAMP_COLORS = (Ink.PURPLE, Ink.PINK, Ink.BLUE)


class Accuracy(Enum):
    """우표 한가운데에서 얼마나 가깝게 찍었는가."""

    PERFECT = "perfect"
    GOOD = "good"
    NEAR = "near"
    FAR = "far"


ACCURACY_POINTS = {
    Accuracy.PERFECT: 150,
    Accuracy.GOOD: 100,
    Accuracy.NEAR: 30,
    Accuracy.FAR: 10,
}


def accuracy_for_distance(distance: float) -> Accuracy:
    """distance 는 찍은 자리와 우표(또는 빈 우표 자리) 중심 사이의 화면 픽셀 거리."""
    if distance <= PERFECT_RADIUS:
        return Accuracy.PERFECT
    if distance <= GOOD_RADIUS:
        return Accuracy.GOOD
    if distance <= NEAR_RADIUS:
        return Accuracy.NEAR
    return Accuracy.FAR


@dataclass(frozen=True)
class Card:
    id: int
    stamp: Ink | None
    tone: int
    pattern: int
    shift: tuple[int, int] = (0, 0)


@dataclass
class RoundState:
    round_no: int
    deck: list[Card]
    index: int = 0
    score: int = 0
    combo: int = 0
    correct: int = 0
    wrong: int = 0
    missed: int = 0
    held: Ink | None = None
    seconds_left: float = ROUND_SECONDS
    card_seconds: float = 0.0
    status: Status = "playing"

    @property
    def current_card(self) -> Card | None:
        if self.status != "playing" or self.index >= len(self.deck):
            return None
        return self.deck[self.index]


def cards_for_round(round_no: int) -> int:
    return FIRST_ROUND_CARDS + CARDS_ADDED_PER_ROUND * (round_no - 1)


def _progress(round_no: int) -> float:
    return (round_no - 1) / (ROUND_COUNT - 1)


def _return_ratio(round_no: int) -> float:
    return FIRST_ROUND_RETURN_RATIO + (LAST_ROUND_RETURN_RATIO - FIRST_ROUND_RETURN_RATIO) * _progress(round_no)


def max_shift(round_no: int) -> tuple[int, int]:
    p = _progress(round_no)
    return tuple(round(a + (b - a) * p) for a, b in zip(FIRST_ROUND_SHIFT, LAST_ROUND_SHIFT))


def _max_tone(round_no: int) -> int:
    if round_no >= TONE_TWO_FROM_ROUND:
        return 2
    if round_no >= TONE_ONE_FROM_ROUND:
        return 1
    return 0


def make_deck(round_no: int, rng: random.Random) -> list[Card]:
    return_ratio = _return_ratio(round_no)
    max_tone = _max_tone(round_no)
    shift_x, shift_y = max_shift(round_no)
    deck = []
    for card_id in range(cards_for_round(round_no)):
        stamp = None if rng.random() < return_ratio else rng.choice(STAMP_COLORS)
        deck.append(
            Card(
                id=card_id,
                stamp=stamp,
                tone=rng.randint(0, max_tone),
                pattern=rng.randrange(PATTERN_COUNT),
                shift=(rng.randint(-shift_x, shift_x), rng.randint(-shift_y, shift_y)),
            )
        )
    return deck


def expected_ink(card: Card) -> Ink:
    return card.stamp if card.stamp is not None else Ink.RETURN


def pick_ink(state: RoundState, ink: Ink) -> None:
    if state.status == "playing":
        state.held = ink


def stamp_card(state: RoundState, accuracy: Accuracy) -> StampResult:
    """우표(또는 빈 우표 자리) 위에 찍었을 때. 색이 틀리면 감점, 맞으면 accuracy 에 따라 점수를 준다.

    PERFECT·GOOD 만 콤보를 잇고 보너스를 받는다. NEAR 는 작은 점수만 주고 콤보는 그대로 둔다.
    FAR 도 작은 점수는 주지만 콤보를 끊는다. FAR 가 아니면 엽서가 나온 뒤 QUICK_SECONDS 안에 찍을 때 빠르기 보너스를 준다.
    """
    card = state.current_card
    if card is None or state.held is None:
        return "ignored"

    is_correct = state.held == expected_ink(card)
    is_quick = state.card_seconds <= QUICK_SECONDS
    state.held = None
    state.index += 1
    state.card_seconds = 0.0
    if not is_correct:
        state.combo = 0
        state.wrong += 1
        state.score -= WRONG_PENALTY
    else:
        state.correct += 1
        state.score += ACCURACY_POINTS[accuracy]
        if accuracy is Accuracy.FAR:
            state.combo = 0
        elif is_quick:
            state.score += QUICK_BONUS
        if accuracy in (Accuracy.PERFECT, Accuracy.GOOD):
            state.combo += 1
            state.score += min(state.combo * COMBO_STEP_POINTS, COMBO_BONUS_CAP)

    if state.index >= len(state.deck):
        state.status = "cleared"
    return "correct" if is_correct else "wrong"


def miss_card(state: RoundState) -> StampResult:
    """엽서 위지만 우표에서 벗어난 곳에 찍었을 때. 엽서는 그대로 남아 다시 찍어야 한다.

    색이 맞으면 0점, 틀리면 WRONG_PENALTY 만큼 감점한다. 어느 쪽이든 콤보는 끊긴다.
    """
    card = state.current_card
    if card is None or state.held is None:
        return "ignored"
    if state.held != expected_ink(card):
        state.wrong += 1
        state.score -= WRONG_PENALTY
    state.held = None
    state.combo = 0
    state.missed += 1
    return "missed"


def tick(state: RoundState, seconds: float) -> None:
    if state.status != "playing":
        return
    state.seconds_left = max(0.0, state.seconds_left - seconds)
    state.card_seconds += seconds
    if state.seconds_left == 0:
        state.status = "timeout"
        state.held = None


def time_bonus(state: RoundState) -> int:
    if state.status != "cleared":
        return 0
    return int(state.seconds_left) * TIME_BONUS_PER_SECOND
