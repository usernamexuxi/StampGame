import random
import unittest

from post_stamp.rules import (
    Accuracy,
    Card,
    ROUND_COUNT,
    ROUND_SECONDS,
    Ink,
    RoundState,
    GOOD_RADIUS,
    QUICK_BONUS,
    QUICK_SECONDS,
    NEAR_RADIUS,
    WRONG_PENALTY,
    max_shift,
    PERFECT_RADIUS,
    accuracy_for_distance,
    cards_for_round,
    expected_ink,
    make_deck,
    miss_card,
    pick_ink,
    stamp_card,
    tick,
    time_bonus,
)


def state_with(cards: list[Card]) -> RoundState:
    return RoundState(round_no=1, deck=cards)


def slow_pick(s: RoundState, ink: Ink) -> None:
    """빠르기 보너스가 끼지 않도록 시간을 흘린 뒤 인주를 든다."""
    tick(s, QUICK_SECONDS + 0.1)
    pick_ink(s, ink)


def card(stamp: Ink | None) -> Card:
    return Card(id=0, stamp=stamp, tone=0, pattern=0)


class CardsForRoundTest(unittest.TestCase):
    def test_라운드가_오를수록_엽서가_늘어난다(self):
        counts = [cards_for_round(r) for r in range(1, ROUND_COUNT + 1)]
        self.assertTrue(all(a < b for a, b in zip(counts, counts[1:])))

    def test_마지막_라운드도_한_장에_1초_이상은_준다(self):
        self.assertGreaterEqual(ROUND_SECONDS / cards_for_round(ROUND_COUNT), 1.0)


class MakeDeckTest(unittest.TestCase):
    def test_같은_시드면_같은_덱(self):
        a = make_deck(3, random.Random(7))
        b = make_deck(3, random.Random(7))
        self.assertEqual(a, b)
        self.assertEqual(len(a), cards_for_round(3))

    def test_초반_라운드에는_색_변형이_없다(self):
        deck = make_deck(1, random.Random(1))
        self.assertTrue(all(c.tone == 0 for c in deck))

    def test_후반_라운드는_반송이_더_많다(self):
        early = sum(c.stamp is None for r in range(50) for c in make_deck(1, random.Random(r)))
        late = sum(c.stamp is None for r in range(50) for c in make_deck(10, random.Random(r)))
        self.assertGreater(late / (50 * cards_for_round(10)), early / (50 * cards_for_round(1)))

    def test_엽서_위치가_엽서마다_달라지고_한도_안에_있다(self):
        for round_no in (1, ROUND_COUNT):
            deck = make_deck(round_no, random.Random(3))
            limit_x, limit_y = max_shift(round_no)
            self.assertGreater(len({c.shift for c in deck}), 1)
            self.assertTrue(all(abs(c.shift[0]) <= limit_x and abs(c.shift[1]) <= limit_y for c in deck))

    def test_뒤_라운드일수록_위치가_더_크게_어긋난다(self):
        self.assertLess(max_shift(1), max_shift(ROUND_COUNT))


class StampTest(unittest.TestCase):
    def test_도장을_안_든_채_찍으면_무시된다(self):
        s = state_with([card(Ink.BLUE)])
        self.assertEqual(stamp_card(s, Accuracy.GOOD), "ignored")
        self.assertEqual((s.score, s.index), (0, 0))

    def test_정답이면_점수가_오르고_손이_빈다(self):
        s = state_with([card(Ink.BLUE), card(Ink.PINK)])
        slow_pick(s, Ink.BLUE)
        self.assertEqual(stamp_card(s, Accuracy.GOOD), "correct")
        self.assertEqual((s.score, s.combo, s.held, s.index), (110, 1, None, 1))

    def test_콤보_보너스는_200에서_멈춘다(self):
        s = state_with([card(Ink.PINK) for _ in range(25)])
        for _ in range(24):
            slow_pick(s, Ink.PINK)
            stamp_card(s, Accuracy.GOOD)
        before = s.score
        slow_pick(s, Ink.PINK)
        stamp_card(s, Accuracy.GOOD)
        self.assertEqual(s.score - before, 300)

    def test_오답이면_콤보가_끊기고_점수가_마이너스로_내려간다(self):
        s = state_with([card(Ink.BLUE), card(Ink.BLUE)])
        slow_pick(s, Ink.PURPLE)
        self.assertEqual(stamp_card(s, Accuracy.GOOD), "wrong")
        self.assertEqual((s.score, s.combo, s.wrong), (-WRONG_PENALTY, 0, 1))

    def test_가운데에_가까울수록_점수가_높다(self):
        gains = []
        for accuracy in (Accuracy.PERFECT, Accuracy.GOOD, Accuracy.NEAR, Accuracy.FAR):
            s = state_with([card(Ink.PINK)])
            slow_pick(s, Ink.PINK)
            stamp_card(s, accuracy)
            gains.append(s.score)
        self.assertEqual(gains, sorted(gains, reverse=True))
        self.assertEqual(len(set(gains)), 4)
        self.assertGreater(gains[3], 0)

    def test_우표_위라도_많이_빗겨나면_작은_점수만_주고_콤보가_끊긴다(self):
        s = state_with([card(Ink.PINK), card(Ink.PINK)])
        slow_pick(s, Ink.PINK)
        stamp_card(s, Accuracy.GOOD)
        slow_pick(s, Ink.PINK)
        self.assertEqual(stamp_card(s, Accuracy.FAR), "correct")
        self.assertEqual((s.score, s.combo, s.correct, s.index), (110 + 10, 0, 2, 2))

    def test_좀_빗겨나면_작은_점수만_주고_콤보는_그대로다(self):
        s = state_with([card(Ink.PINK), card(Ink.PINK)])
        slow_pick(s, Ink.PINK)
        stamp_card(s, Accuracy.GOOD)
        slow_pick(s, Ink.PINK)
        stamp_card(s, Accuracy.NEAR)
        self.assertEqual((s.score, s.combo, s.correct), (110 + 30, 1, 2))

    def test_거리로_판정한다(self):
        self.assertIs(accuracy_for_distance(0), Accuracy.PERFECT)
        self.assertIs(accuracy_for_distance(PERFECT_RADIUS), Accuracy.PERFECT)
        self.assertIs(accuracy_for_distance(PERFECT_RADIUS + 0.1), Accuracy.GOOD)
        self.assertIs(accuracy_for_distance(GOOD_RADIUS), Accuracy.GOOD)
        self.assertIs(accuracy_for_distance(GOOD_RADIUS + 0.1), Accuracy.NEAR)
        self.assertIs(accuracy_for_distance(NEAR_RADIUS), Accuracy.NEAR)
        self.assertIs(accuracy_for_distance(NEAR_RADIUS + 0.1), Accuracy.FAR)


class MissTest(unittest.TestCase):
    def test_맞는_색으로_우표를_벗어나면_0점이고_엽서는_남는다(self):
        s = state_with([card(Ink.BLUE), card(Ink.BLUE)])
        slow_pick(s, Ink.BLUE)
        stamp_card(s, Accuracy.GOOD)
        slow_pick(s, Ink.BLUE)
        self.assertEqual(miss_card(s), "missed")
        self.assertEqual((s.score, s.combo, s.index, s.missed, s.held), (110, 0, 1, 1, None))

    def test_틀린_색으로_우표를_벗어나면_감점되고_엽서는_남는다(self):
        s = state_with([card(Ink.BLUE)])
        slow_pick(s, Ink.PINK)
        self.assertEqual(miss_card(s), "missed")
        self.assertEqual((s.score, s.index, s.wrong), (-WRONG_PENALTY, 0, 1))

    def test_도장_없이_빗나가면_무시된다(self):
        s = state_with([card(Ink.BLUE)])
        self.assertEqual(miss_card(s), "ignored")
        self.assertEqual(s.score, 0)

    def test_우표_없는_엽서는_반송이_정답(self):
        s = state_with([card(None)])
        self.assertEqual(expected_ink(s.deck[0]), Ink.RETURN)
        slow_pick(s, Ink.RETURN)
        self.assertEqual(stamp_card(s, Accuracy.GOOD), "correct")

    def test_마지막_장을_찍으면_클리어이고_이후_입력은_무효(self):
        s = state_with([card(Ink.BLUE)])
        slow_pick(s, Ink.BLUE)
        stamp_card(s, Accuracy.GOOD)
        self.assertEqual(s.status, "cleared")
        tick(s, 999)
        self.assertEqual(s.status, "cleared")
        slow_pick(s, Ink.BLUE)
        self.assertEqual(stamp_card(s, Accuracy.GOOD), "ignored")
        self.assertIsNone(s.current_card)


class QuickBonusTest(unittest.TestCase):
    def test_엽서가_나오자마자_맞게_찍으면_빠르기_보너스(self):
        s = state_with([card(Ink.BLUE), card(Ink.BLUE)])
        tick(s, QUICK_SECONDS)
        pick_ink(s, Ink.BLUE)
        stamp_card(s, Accuracy.GOOD)
        self.assertEqual(s.score, 110 + QUICK_BONUS)

    def test_빠르기는_엽서마다_새로_잰다(self):
        s = state_with([card(Ink.BLUE), card(Ink.BLUE)])
        tick(s, QUICK_SECONDS + 5)
        pick_ink(s, Ink.BLUE)
        stamp_card(s, Accuracy.GOOD)
        self.assertEqual(s.score, 110)
        pick_ink(s, Ink.BLUE)
        stamp_card(s, Accuracy.GOOD)
        self.assertEqual(s.score - 110, 120 + QUICK_BONUS)

    def test_틀리거나_많이_빗겨나면_빠르기_보너스가_없다(self):
        s = state_with([card(Ink.BLUE), card(Ink.BLUE)])
        pick_ink(s, Ink.PINK)
        stamp_card(s, Accuracy.GOOD)
        self.assertEqual(s.score, -WRONG_PENALTY)
        pick_ink(s, Ink.BLUE)
        stamp_card(s, Accuracy.FAR)
        self.assertEqual(s.score, -WRONG_PENALTY + 10)


class TimeTest(unittest.TestCase):
    def test_시간이_다_되면_타임아웃이고_찍을_수_없다(self):
        s = state_with([card(Ink.BLUE)])
        tick(s, ROUND_SECONDS)
        self.assertEqual(s.status, "timeout")
        pick_ink(s, Ink.BLUE)
        self.assertEqual(stamp_card(s, Accuracy.GOOD), "ignored")

    def test_남은_시간_보너스는_클리어일_때만(self):
        s = state_with([card(Ink.BLUE)])
        tick(s, ROUND_SECONDS - 42)
        self.assertEqual(time_bonus(s), 0)
        pick_ink(s, Ink.BLUE)
        stamp_card(s, Accuracy.GOOD)
        self.assertEqual(time_bonus(s), 420)


if __name__ == "__main__":
    unittest.main()
