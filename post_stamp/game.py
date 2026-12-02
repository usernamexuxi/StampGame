"""장면 전환과 입력 처리. 규칙 판단은 rules 에, 그리기는 *_view 에 맡긴다."""

import math
import random
from pathlib import Path
from typing import Literal

import pygame

from post_stamp import best_score, card_art, theme
from post_stamp.effects import CardFlight, FloatText
from post_stamp.menu_view import (
    Button,
    GameOverSummary,
    RoundSummary,
    draw_game_over,
    draw_round_result,
    draw_title,
)
from post_stamp.play_view import (
    CardImageCache,
    PlayFrame,
    draw_play,
    front_card_pos,
    front_card_rect,
    ink_at,
    stamp_zone,
)
from post_stamp.rules import (
    ROUND_COUNT,
    Card,
    RoundState,
    accuracy_for_distance,
    make_deck,
    miss_card,
    pick_ink,
    stamp_card,
    tick,
    time_bonus,
)

Scene = Literal["title", "playing", "round_result", "game_over"]


def _on_card(card: Card, pos: tuple[int, int]) -> tuple[int, int]:
    x, y = front_card_pos(card)
    return (pos[0] - x, pos[1] - y)


class Game:
    def __init__(self, rng: random.Random | None = None, best_path: Path = best_score.DEFAULT_PATH) -> None:
        self.rng = rng or random.Random()
        self.best_path = best_path
        self.best = best_score.load_best(best_path)
        self.scene: Scene = "title"
        self.buttons: list[Button] = []
        self.cards = CardImageCache()
        self.mouse = (0, 0)
        self._reset_run()

    def _reset_run(self) -> None:
        self.total_score = 0
        self.total_correct = 0
        self.total_wrong = 0
        self.state: RoundState | None = None
        self.flight: CardFlight | None = None
        self.floats: list[FloatText] = []
        self.round_summary: RoundSummary | None = None
        self.game_over_summary: GameOverSummary | None = None

    @property
    def busy(self) -> bool:
        return self.flight is not None

    def start_round(self, round_no: int) -> None:
        self.cards.reset()
        self.state = RoundState(round_no=round_no, deck=make_deck(round_no, self.rng))
        self.flight = None
        self.floats = []
        self.scene = "playing"

    def handle_click(self, pos: tuple[int, int]) -> None:
        if self.scene == "playing":
            self._click_play(pos)
            return
        for button in self.buttons:
            if button.rect.collidepoint(pos):
                self._run_action(button.action)
                return

    def _run_action(self, action: str) -> None:
        if action in ("start", "restart"):
            self._reset_run()
            self.start_round(1)
        elif action == "next_round":
            if self.round_summary.round_no >= ROUND_COUNT:
                self._finish(timed_out_round=None)
            else:
                self.start_round(self.round_summary.round_no + 1)
        elif action == "title":
            self._reset_run()
            self.scene = "title"

    def _click_play(self, pos: tuple[int, int]) -> None:
        if self.busy:
            return
        ink = ink_at(pos)
        if ink is not None:
            pick_ink(self.state, ink)
            return
        card = self.state.current_card
        if card is None:
            return
        if stamp_zone(card).collidepoint(pos):
            self._stamp_on_target(pos)
        elif front_card_rect(card).collidepoint(pos):
            self._stamp_off_target(pos)

    def _stamp_on_target(self, pos: tuple[int, int]) -> None:
        card = self.state.current_card
        held = self.state.held
        score_before = self.state.score
        accuracy = accuracy_for_distance(math.dist(pos, stamp_zone(card).center))
        result = stamp_card(self.state, accuracy)
        if result == "ignored":
            return
        image = self.cards.get(card).copy()
        card_art.draw_postmark(image, _on_card(card, pos), held)
        self.flight = CardFlight(image=image, origin=front_card_pos(card), result=result, ink=held)
        self._float_score(self.state.score - score_before, pos)

    def _stamp_off_target(self, pos: tuple[int, int]) -> None:
        card = self.state.current_card
        held = self.state.held
        score_before = self.state.score
        if miss_card(self.state) == "ignored":
            return
        # 빗나간 자국은 엽서에 남겨 둔다 — 다시 찍을 때 어디가 틀렸는지 보인다.
        card_art.draw_postmark(self.cards.get(card), _on_card(card, pos), held)
        self._float_score(self.state.score - score_before, pos)

    def _float_score(self, gained: int, pos: tuple[int, int]) -> None:
        color = theme.GOOD if gained > 0 else theme.BAD
        self.floats.append(FloatText(f"{gained:+d}", color, pos))

    @property
    def hides_cursor(self) -> bool:
        return self.scene == "playing"

    def update(self, dt: float) -> None:
        if self.scene != "playing":
            return
        for floating in self.floats:
            floating.update(dt)
        self.floats = [f for f in self.floats if not f.done]
        if self.flight is not None:
            self.flight.update(dt)
            if self.flight.done:
                self.flight = None
        tick(self.state, dt)
        if self.busy:
            # 날아가는 동안은 클릭이 막혀 있으니, 다음 엽서의 빠르기는 찍을 수 있게 된 뒤부터 잰다.
            self.state.card_seconds = 0.0
            return
        if self.state.status == "cleared":
            self._end_round()
        elif self.state.status == "timeout":
            self._absorb_round(bonus=0)
            self._finish(timed_out_round=self.state.round_no)

    def _absorb_round(self, bonus: int) -> None:
        self.total_score += self.state.score + bonus
        self.total_correct += self.state.correct
        self.total_wrong += self.state.wrong

    def _end_round(self) -> None:
        bonus = time_bonus(self.state)
        self._absorb_round(bonus)
        self.round_summary = RoundSummary(
            round_no=self.state.round_no,
            score=self.state.score,
            time_bonus=bonus,
            correct=self.state.correct,
            wrong=self.state.wrong,
            total_score=self.total_score,
        )
        self.scene = "round_result"

    def _finish(self, timed_out_round: int | None) -> None:
        # 점수가 마이너스일 수 있어, 0 이하로 끝난 판은 처음이어도 기록으로 치지 않는다.
        new_record = self.total_score > 0 and (self.best is None or self.total_score > self.best)
        if new_record:
            self.best = self.total_score
            best_score.save_best(self.total_score, self.best_path)
        self.game_over_summary = GameOverSummary(
            total_score=self.total_score,
            correct=self.total_correct,
            wrong=self.total_wrong,
            best=self.best,
            new_record=new_record,
            timed_out_round=timed_out_round,
        )
        self.scene = "game_over"

    def draw(self, surf: pygame.Surface) -> None:
        if self.scene == "title":
            self.buttons = draw_title(surf, self.best)
        elif self.scene == "round_result":
            self.buttons = draw_round_result(surf, self.round_summary)
        elif self.scene == "game_over":
            self.buttons = draw_game_over(surf, self.game_over_summary)
        else:
            self.buttons = []
            frame = PlayFrame(self.state, self.total_score, self.flight, self.floats, self.mouse)
            draw_play(surf, frame, self.cards)
