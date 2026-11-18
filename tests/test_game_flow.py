import os
import random
import tempfile
import unittest
from pathlib import Path

os.environ.setdefault("SDL_VIDEODRIVER", "dummy")

import pygame  # noqa: E402

from post_stamp import theme  # noqa: E402
from post_stamp.effects import PRESS_SECONDS, WRONG_FLIGHT_SECONDS  # noqa: E402
from post_stamp.game import Game  # noqa: E402
from post_stamp.play_view import pad_rect, stamp_zone  # noqa: E402
from post_stamp.rules import MISS_PENALTY, ROUND_SECONDS, WRONG_PENALTY, Ink, cards_for_round, expected_ink  # noqa: E402

BACKGROUND = (400, 120)
OFF_STAMP_ON_CARD = (200, 500)
SETTLE = PRESS_SECONDS + WRONG_FLIGHT_SECONDS + 0.05


class GameFlowTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        pygame.init()
        cls.screen = pygame.display.set_mode(theme.WINDOW_SIZE)

    @classmethod
    def tearDownClass(cls):
        pygame.quit()

    def setUp(self):
        self.dir = tempfile.TemporaryDirectory()
        self.game = Game(rng=random.Random(3), best_path=Path(self.dir.name) / "best.json")

    def tearDown(self):
        self.dir.cleanup()

    def press(self, action: str) -> None:
        self.game.draw(self.screen)
        button = next(b for b in self.game.buttons if b.action == action)
        self.game.handle_click(button.rect.center)

    def stamp(self, ink: Ink) -> None:
        self.game.handle_click(pad_rect(ink).center)
        self.game.handle_click(stamp_zone(self.game.state.current_card).center)
        self.game.update(SETTLE)

    def stamp_correctly(self) -> None:
        self.stamp(expected_ink(self.game.state.current_card))

    def test_타이틀에서_시작하면_1라운드가_열린다(self):
        self.press("start")
        self.assertEqual((self.game.scene, self.game.state.round_no), ("playing", 1))

    def test_빈손으로_엽서를_찍으면_아무_일도_없다(self):
        self.press("start")
        self.game.handle_click(stamp_zone(self.game.state.current_card).center)
        self.assertEqual((self.game.state.index, self.game.state.score), (0, 0))
        self.assertIsNone(self.game.flight)

    def test_엽서_밖을_누르면_든_도장이_유지된다(self):
        self.press("start")
        self.game.handle_click(pad_rect(Ink.PINK).center)
        self.game.handle_click(BACKGROUND)
        self.assertIs(self.game.state.held, Ink.PINK)
        self.assertEqual(self.game.state.index, 0)

    def test_날아가는_동안_연타는_무시된다(self):
        self.press("start")
        self.game.handle_click(pad_rect(Ink.PURPLE).center)
        self.game.handle_click(stamp_zone(self.game.state.current_card).center)
        self.game.handle_click(pad_rect(Ink.PURPLE).center)
        self.game.handle_click(stamp_zone(self.game.state.current_card).center)
        self.assertEqual(self.game.state.index, 1)
        self.assertIsNone(self.game.state.held)

    def test_라운드를_다_찍으면_결과_화면과_시간_보너스(self):
        self.press("start")
        while self.game.scene == "playing":
            self.stamp_correctly()
        self.assertEqual(self.game.scene, "round_result")
        summary = self.game.round_summary
        self.assertEqual((summary.correct, summary.wrong), (cards_for_round(1), 0))
        self.assertGreater(summary.time_bonus, 0)
        self.press("next_round")
        self.assertEqual((self.game.scene, self.game.state.round_no, len(self.game.state.deck)), ("playing", 2, cards_for_round(2)))

    def test_틀리면_점수가_깎이고_다음_장으로_넘어간다(self):
        self.press("start")
        self.stamp_correctly()
        score = self.game.state.score
        right = expected_ink(self.game.state.current_card)
        self.stamp(next(i for i in Ink if i is not right))
        self.assertEqual(self.game.state.score, score - WRONG_PENALTY)
        self.assertEqual(self.game.state.index, 2)

    def test_시간이_다_되면_게임_오버이고_최고점이_저장된다(self):
        self.press("start")
        self.stamp_correctly()
        earned = self.game.state.score
        self.game.update(ROUND_SECONDS + 1)
        self.assertEqual(self.game.scene, "game_over")
        summary = self.game.game_over_summary
        self.assertEqual((summary.timed_out_round, summary.total_score, summary.new_record), (1, earned, True))
        self.assertEqual(Game(best_path=self.game.best_path).best, earned)

    def test_마이너스로_끝나면_최고점으로_남기지_않는다(self):
        self.press("start")
        right = expected_ink(self.game.state.current_card)
        self.stamp(next(i for i in Ink if i is not right))
        self.game.update(ROUND_SECONDS + 1)
        self.assertLess(self.game.game_over_summary.total_score, 0)
        self.assertFalse(self.game.game_over_summary.new_record)
        self.assertIsNone(Game(best_path=self.game.best_path).best)

    def test_우표_한가운데가_가장자리보다_점수가_높다(self):
        gains = []
        for offset in (0, 10, 30):
            self.setUp()
            self.press("start")
            ink = expected_ink(self.game.state.current_card)
            self.game.handle_click(pad_rect(ink).center)
            x, y = stamp_zone(self.game.state.current_card).center
            self.game.handle_click((x + offset, y))
            gains.append(self.game.state.score)
            self.tearDown()
        self.assertEqual(gains, sorted(gains, reverse=True))
        self.assertEqual(len(set(gains)), 3)

    def test_엽서에서_우표를_벗어나_찍으면_감점되고_엽서는_남는다(self):
        self.press("start")
        self.game.handle_click(pad_rect(Ink.BLUE).center)
        self.game.handle_click(OFF_STAMP_ON_CARD)
        self.assertEqual((self.game.state.score, self.game.state.index), (-MISS_PENALTY, 0))
        self.assertIsNone(self.game.state.held)
        self.assertIsNone(self.game.flight)

    def test_10라운드를_모두_끝내면_완료_화면(self):
        self.press("start")
        for _ in range(10):
            while self.game.scene == "playing":
                self.stamp_correctly()
            self.press("next_round")
        self.assertEqual(self.game.scene, "game_over")
        self.assertIsNone(self.game.game_over_summary.timed_out_round)
        self.assertEqual(self.game.game_over_summary.correct, sum(cards_for_round(r) for r in range(1, 11)))

    def test_모든_화면이_그려진다(self):
        out = Path(os.environ.get("POST_STAMP_SHOTS", self.dir.name))
        self.game.draw(self.screen)
        pygame.image.save(self.screen, str(out / "1_title.png"))
        self.press("start")
        self.stamp_correctly()
        self.game.handle_click(pad_rect(Ink.BLUE).center)
        self.game.mouse = (700, 400)
        self.game.draw(self.screen)
        pygame.image.save(self.screen, str(out / "2_play.png"))
        while self.game.scene == "playing":
            self.stamp_correctly()
        self.game.draw(self.screen)
        pygame.image.save(self.screen, str(out / "3_round.png"))
        self.game.update(0)
        self.press("next_round")
        self.game.update(ROUND_SECONDS + 1)
        self.game.draw(self.screen)
        pygame.image.save(self.screen, str(out / "4_over.png"))

    def test_우표_바로_바깥은_빗나감이다(self):
        self.press("start")
        zone = stamp_zone(self.game.state.current_card)
        self.game.handle_click(pad_rect(expected_ink(self.game.state.current_card)).center)
        self.game.handle_click((zone.left - 2, zone.centery))
        self.assertEqual((self.game.state.score, self.game.state.index), (-MISS_PENALTY, 0))

    def test_엽서를_넘길_때마다_우표_자리가_바뀐다(self):
        self.press("start")
        zones = set()
        for _ in range(5):
            zones.add(tuple(stamp_zone(self.game.state.current_card)))
            self.stamp_correctly()
        self.assertGreater(len(zones), 1)

    def test_틀림은_다른_색을_고른_것만_센다(self):
        self.press("start")
        self.game.handle_click(pad_rect(Ink.BLUE).center)
        self.game.handle_click(OFF_STAMP_ON_CARD)
        right = expected_ink(self.game.state.current_card)
        self.stamp(next(i for i in Ink if i is not right))
        while self.game.scene == "playing":
            self.stamp_correctly()
        summary = self.game.round_summary
        self.assertEqual((summary.correct, summary.wrong), (cards_for_round(1) - 1, 1))


if __name__ == "__main__":
    unittest.main()
