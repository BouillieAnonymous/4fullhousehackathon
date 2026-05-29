"""MyBot 4.0 framework: structured, submission-safe decision architecture.

This is a runnable architecture baseline, not a tuned tournament candidate.
It keeps all executable code in one file for Fullhouse submission rules while
separating the policy into configuration, context parsing, ranges, memory,
equity, base policy, risk policy, and legal action construction.
"""

import math
import random
import zlib
from collections import defaultdict
from dataclasses import dataclass
from typing import Dict, List, Optional, Tuple

import eval7


BOT_NAME = "MYBOT_4_0_FRAMEWORK"
BOT_AVATAR = "robot_1"

BIG_BLIND = 100
STARTING_STACK = 10000
RANKS = "23456789TJQKA"
RANK_INDEX = {rank: index for index, rank in enumerate(RANKS)}
SUITS = "shdc"
HAND_VALUE = {
    "High Card": 0,
    "Pair": 1,
    "Two Pair": 2,
    "Trips": 3,
    "Straight": 4,
    "Flush": 5,
    "Full House": 6,
    "Quads": 7,
    "Straight Flush": 8,
}


# ---------------------------------------------------------------------------
# 1. Configuration
# ---------------------------------------------------------------------------

@dataclass(frozen=True)
class Config:
    # Preflop frequency and size controls.
    open_frequency: float = 0.93
    threebet_frequency: float = 0.82
    fourbet_frequency: float = 0.90
    short_stack_frequency: float = 0.78
    field_widen_per_missing_player: float = 0.055
    small_open_threshold_bb: float = 2.35
    small_open_defend_boost: float = 1.30
    open_size_bb: float = 2.25
    threebet_size_ip: float = 3.35
    threebet_size_oop: float = 3.80
    fourbet_size: float = 2.30
    preflop_call_stack_cap: float = 0.19
    jam_stack_threshold_bb: float = 32.0

    # Postflop estimates and decisions.
    sims_flop: int = 100
    sims_turn: int = 130
    sims_river: int = 160
    value_bet_equity: float = 0.64
    thin_value_equity: float = 0.55
    raise_equity: float = 0.80
    call_buffer: float = 0.045
    multiway_call_tax: float = 0.025
    wet_board_call_tax: float = 0.018
    risk_tax: float = 0.12
    value_size: float = 0.68
    thin_value_size: float = 0.38
    cbet_size: float = 0.42
    cbet_frequency: float = 0.54
    bluff_frequency_ip: float = 0.05
    bluff_frequency_oop: float = 0.02

    # Risk policy. This is a policy modifier, not a replacement strategy.
    turn_raise_guard_risk: float = 0.30
    river_raise_guard_risk: float = 0.48
    guarded_turn_min_equity: float = 0.72
    guarded_river_min_equity: float = 0.78

    # Opponent model thresholds based on completed match_action_log hands.
    style_min_hands: int = 6
    aggressive_pfr_threshold: float = 0.42
    station_vpip_threshold: float = 0.48
    station_pfr_threshold: float = 0.20


CONFIG = Config()


# ---------------------------------------------------------------------------
# 2. Context parsing: the only layer that interprets engine state.
# ---------------------------------------------------------------------------

@dataclass
class DecisionContext:
    state: dict
    street: str
    hero_seat: int
    hero_id: str
    cards: List[str]
    board: List[str]
    pot: int
    current_bet: int
    min_raise_to: int
    owed: int
    can_check: bool
    stack: int
    bet_this_street: int
    players: List[dict]
    action_log: List[dict]
    preflop_log: List[dict]
    match_action_log: List[dict]
    active_opponents: int
    position: str
    in_position: bool
    hand_key: str
    scenario: str
    last_aggressor_seat: Optional[int]
    last_aggressor_id: Optional[str]

    @classmethod
    def from_state(cls, state: dict) -> "DecisionContext":
        players = list(state.get("players", []))
        hero_seat = int(state.get("seat_to_act", 0) or 0)
        hero_id = next(
            (p.get("bot_id", BOT_NAME) for p in players if int(p.get("seat", -1)) == hero_seat),
            BOT_NAME,
        )
        cards = list(state.get("your_cards", []))
        board = list(state.get("community_cards", []))
        action_log = list(state.get("action_log", []))
        preflop_log = extract_preflop_log(players, action_log, str(state.get("street", "preflop")))
        active_opponents = sum(
            1 for p in players
            if int(p.get("seat", -1)) != hero_seat and not p.get("is_folded", False)
        )
        position = position_label(players, action_log, hero_seat)
        scenario, aggressor_seat = preflop_scenario(preflop_log, hero_seat)
        aggressor_id = next(
            (p.get("bot_id") for p in players if int(p.get("seat", -1)) == aggressor_seat),
            None,
        )
        return cls(
            state=state,
            street=str(state.get("street", "preflop")),
            hero_seat=hero_seat,
            hero_id=hero_id,
            cards=cards,
            board=board,
            pot=max(1, int(state.get("pot", 1) or 1)),
            current_bet=int(state.get("current_bet", 0) or 0),
            min_raise_to=int(state.get("min_raise_to", 0) or 0),
            owed=int(state.get("amount_owed", 0) or 0),
            can_check=bool(state.get("can_check", False)),
            stack=int(state.get("your_stack", 0) or 0),
            bet_this_street=int(state.get("your_bet_this_street", 0) or 0),
            players=players,
            action_log=action_log,
            preflop_log=preflop_log,
            match_action_log=list(state.get("match_action_log", [])),
            active_opponents=max(1, active_opponents),
            position=position,
            in_position=position in ("CO", "BTN"),
            hand_key=hand_key(cards),
            scenario=scenario,
            last_aggressor_seat=aggressor_seat,
            last_aggressor_id=aggressor_id,
        )

    @property
    def stack_bb(self) -> float:
        return self.stack / float(BIG_BLIND)

    @property
    def effective_owed(self) -> int:
        return min(self.owed, self.stack)

    @property
    def pot_odds(self) -> float:
        if self.effective_owed <= 0:
            return 0.0
        callable_pot = self.pot - max(0, self.owed - self.effective_owed)
        return self.effective_owed / float(max(1, callable_pot + self.effective_owed))

    def action_risk_fraction(self, action: dict) -> float:
        if action.get("action") == "all_in":
            additional = self.stack
        elif action.get("action") == "raise":
            additional = max(0, int(action.get("amount", 0) or 0) - self.bet_this_street)
            additional = min(additional, self.stack)
        elif action.get("action") == "call":
            additional = self.effective_owed
        else:
            return 0.0
        effective_stack = max(1, self.stack + self.bet_this_street)
        return additional / float(effective_stack)


def hand_key(cards: List[str]) -> str:
    if len(cards) != 2:
        return ""
    r1, s1 = cards[0][0], cards[0][1]
    r2, s2 = cards[1][0], cards[1][1]
    if r1 == r2:
        return r1 + r2
    if RANK_INDEX.get(r1, -1) < RANK_INDEX.get(r2, -1):
        r1, r2, s1, s2 = r2, r1, s2, s1
    return r1 + r2 + ("s" if s1 == s2 else "o")


def _blind_seats(action_log: List[dict]) -> Tuple[Optional[int], Optional[int]]:
    small_blind = None
    big_blind = None
    for entry in action_log:
        action = entry.get("action")
        if action == "small_blind":
            small_blind = int(entry.get("seat", 0))
        elif action == "big_blind":
            big_blind = int(entry.get("seat", 0))
        if small_blind is not None and big_blind is not None:
            break
    return small_blind, big_blind


def position_label(players: List[dict], action_log: List[dict], seat: int) -> str:
    n_players = max(2, len(players))
    small_blind, big_blind = _blind_seats(action_log)
    if big_blind is None:
        return "BTN" if seat == n_players - 1 else "LJ"
    if n_players == 2:
        return "BTN" if seat == small_blind else "BB"
    button = (big_blind - 2) % n_players
    offset = (seat - button) % n_players
    labels = {
        6: {0: "BTN", 1: "SB", 2: "BB", 3: "LJ", 4: "HJ", 5: "CO"},
        5: {0: "BTN", 1: "SB", 2: "BB", 3: "HJ", 4: "CO"},
        4: {0: "BTN", 1: "SB", 2: "BB", 3: "CO"},
        3: {0: "BTN", 1: "SB", 2: "BB"},
    }
    return labels.get(min(n_players, 6), {}).get(offset, "LJ")


def extract_preflop_log(players: List[dict], action_log: List[dict], street: str) -> List[dict]:
    """Return the first betting round from a flat engine action log.

    The official schema exposes no street marker in action_log, so the round
    is reconstructed by tracking who must still respond after each raise.
    """
    if street == "preflop":
        return action_log
    participating = {int(player.get("seat", -1)) for player in players}
    folded = set()
    all_in = set()
    pending = set(participating)
    result: List[dict] = []
    for entry in action_log:
        result.append(entry)
        action = entry.get("action")
        seat = int(entry.get("seat", -1))
        if action in ("small_blind", "big_blind"):
            continue
        if action == "fold":
            folded.add(seat)
            pending.discard(seat)
        elif action in ("check", "call"):
            pending.discard(seat)
        elif action == "all_in":
            all_in.add(seat)
            pending = participating - folded - all_in
        elif action == "raise":
            pending = participating - folded - all_in - {seat}
        if not pending:
            break
    return result


def preflop_scenario(preflop_log: List[dict], hero_seat: int) -> Tuple[str, Optional[int]]:
    raises = [
        entry for entry in preflop_log
        if entry.get("action") in ("raise", "all_in")
    ]
    hero_raises = sum(1 for entry in raises if int(entry.get("seat", -1)) == hero_seat)
    opponent_raises = [entry for entry in raises if int(entry.get("seat", -1)) != hero_seat]
    last_seat = int(opponent_raises[-1]["seat"]) if opponent_raises else None
    if not opponent_raises:
        return "open", None
    if len(opponent_raises) == 1 and hero_raises == 0:
        return "face_open", last_seat
    if len(opponent_raises) >= 2 and hero_raises == 0:
        return "face_cold_3bet", last_seat
    if len(opponent_raises) == 1 and hero_raises >= 1:
        return "face_3bet", last_seat
    return "face_4bet_plus", last_seat


def rng_for_state(state: dict) -> random.Random:
    text = str(state.get("hand_id", "")) + ":" + str(state.get("seat_to_act", 0))
    return random.Random(zlib.crc32(text.encode("utf-8")))


# ---------------------------------------------------------------------------
# 3. Preflop range library.
# ---------------------------------------------------------------------------

def expand_range(text: str) -> Dict[str, float]:
    result: Dict[str, float] = {}
    for token in text.split(","):
        part = token.strip()
        if not part:
            continue
        if len(part) >= 2 and part[0] == part[1]:
            if part.endswith("+"):
                first = RANK_INDEX[part[0]]
                for index in range(first, len(RANKS)):
                    result[RANKS[index] * 2] = 1.0
            elif "-" in part:
                ends = part.split("-")
                first, last = RANK_INDEX[ends[0][0]], RANK_INDEX[ends[1][0]]
                for index in range(min(first, last), max(first, last) + 1):
                    result[RANKS[index] * 2] = 1.0
            else:
                result[part[:2]] = 1.0
            continue
        if len(part) < 3 or part[2] not in ("s", "o"):
            continue
        first_rank, second_rank, suitedness = part[0], part[1], part[2]
        if part.endswith("+"):
            low = RANK_INDEX[second_rank]
            high = RANK_INDEX[first_rank]
            for index in range(low, high):
                result[first_rank + RANKS[index] + suitedness] = 1.0
        elif "-" in part:
            ends = part.split("-")
            first, last = RANK_INDEX[ends[0][1]], RANK_INDEX[ends[1][1]]
            for index in range(min(first, last), max(first, last) + 1):
                result[first_rank + RANKS[index] + suitedness] = 1.0
        else:
            result[part[:3]] = 1.0
    return result


class PreflopRanges:
    OPEN = {
        "LJ": expand_range("66+,ATs+,KJs+,QJs,AQo+,KQo"),
        "HJ": expand_range("55+,A8s+,KTs+,QTs+,JTs,ATo+,KQo"),
        "CO": expand_range("44+,A5s+,K9s+,Q9s+,J9s+,T9s,98s,A9o+,KJo+,QJo"),
        "BTN": expand_range("22+,A2s+,K5s+,Q8s+,J8s+,T8s+,97s+,87s,76s,A7o+,KTo+,QTo+,JTo"),
        "SB": expand_range("22+,A2s+,K7s+,Q8s+,J8s+,T8s+,98s,A8o+,KTo+,QTo+"),
        "BB": {},
    }
    THREEBET = {
        ("BTN", "CO"): expand_range("TT+,AQs+,A5s,A4s,AKo"),
        ("SB", "BTN"): expand_range("99+,AJs+,A5s,KQs,AQo+"),
        ("BB", "BTN"): expand_range("99+,ATs+,A5s,KQs,AQo+"),
        ("CO", "HJ"): expand_range("JJ+,AQs+,AKo"),
        ("HJ", "LJ"): expand_range("QQ+,AKs,AKo"),
    }
    CALL = {
        ("BTN", "CO"): expand_range("22-99,AJs-ATs,KQs-KJs,QJs,JTs,T9s,98s,AQo"),
        ("BB", "BTN"): expand_range("22-88,A2s-A9s,K8s-KQs,Q9s+,J9s+,T9s,98s,87s,A8o+,KTo+,QTo+,JTo"),
        ("BB", "CO"): expand_range("22-99,A2s-ATs,K9s+,QTs+,JTs,T9s,98s,A9o+,KJo+,QJo"),
        ("SB", "BTN"): expand_range("22-88,A9s+,KTs+,QTs+,JTs,AJo+,KQo"),
    }
    FOURBET = expand_range("QQ+,AKs,AKo")
    JAM = expand_range("KK+,AKs")

    @classmethod
    def open_frequency(cls, position: str, hand: str) -> float:
        return cls.OPEN.get(position, {}).get(hand, 0.0)

    @classmethod
    def threebet_frequency(cls, hero_pos: str, villain_pos: str, hand: str) -> float:
        return cls.THREEBET.get((hero_pos, villain_pos), {}).get(hand, 0.0)

    @classmethod
    def call_frequency(cls, hero_pos: str, villain_pos: str, hand: str) -> float:
        return cls.CALL.get((hero_pos, villain_pos), {}).get(hand, 0.0)


# ---------------------------------------------------------------------------
# 4. Opponent model fed by official match_action_log.
# ---------------------------------------------------------------------------

@dataclass
class OpponentProfile:
    hands: int = 0
    vpip: int = 0
    pfr: int = 0
    faced_raise: int = 0
    reraised: int = 0
    raises: int = 0
    calls: int = 0

    @property
    def vpip_rate(self) -> float:
        return (self.vpip + 3.0) / (self.hands + 10.0)

    @property
    def pfr_rate(self) -> float:
        return (self.pfr + 2.0) / (self.hands + 10.0)

    @property
    def threebet_rate(self) -> float:
        return (self.reraised + 1.0) / (self.faced_raise + 10.0)

    def style(self, cfg: Config) -> str:
        if self.hands < cfg.style_min_hands:
            return "unknown"
        if self.pfr_rate >= cfg.aggressive_pfr_threshold:
            return "aggressive"
        if self.vpip_rate >= cfg.station_vpip_threshold and self.pfr_rate <= cfg.station_pfr_threshold:
            return "station"
        return "regular"


class OpponentModel:
    def __init__(self):
        self.profiles: Dict[str, OpponentProfile] = defaultdict(OpponentProfile)
        self.processed_hands = set()

    def refresh(self, ctx: DecisionContext) -> None:
        current_hand = parse_hand_number(ctx.state.get("hand_id", ""))
        if current_hand is None:
            return
        grouped: Dict[int, List[dict]] = defaultdict(list)
        for entry in ctx.match_action_log:
            hand_num = entry.get("hand_num")
            if isinstance(hand_num, int) and hand_num < current_hand:
                grouped[hand_num].append(entry)
        for hand_num, entries in grouped.items():
            if hand_num in self.processed_hands:
                continue
            self._consume_completed_hand(entries, ctx.hero_id)
            self.processed_hands.add(hand_num)

    def _consume_completed_hand(self, entries: List[dict], hero_id: str) -> None:
        first_action: Dict[str, dict] = {}
        raise_count = 0
        faced_raise: Dict[str, bool] = {}
        for entry in entries:
            bot_id = entry.get("bot_id")
            action = entry.get("action")
            if not bot_id or bot_id == hero_id:
                if action in ("raise", "all_in"):
                    raise_count += 1
                continue
            if bot_id not in first_action:
                first_action[bot_id] = entry
                faced_raise[bot_id] = raise_count > 0
            profile = self.profiles[bot_id]
            if action in ("raise", "all_in"):
                profile.raises += 1
                raise_count += 1
            elif action == "call":
                profile.calls += 1
        for bot_id, entry in first_action.items():
            profile = self.profiles[bot_id]
            action = entry.get("action")
            profile.hands += 1
            if action in ("call", "raise", "all_in"):
                profile.vpip += 1
            if action in ("raise", "all_in"):
                profile.pfr += 1
            if faced_raise.get(bot_id, False):
                profile.faced_raise += 1
                if action in ("raise", "all_in"):
                    profile.reraised += 1

    def profile(self, bot_id: Optional[str]) -> Optional[OpponentProfile]:
        return self.profiles.get(bot_id) if bot_id else None


def parse_hand_number(hand_id: str) -> Optional[int]:
    marker = hand_id.rsplit("_h", 1)
    if len(marker) != 2:
        return None
    try:
        return int(marker[1])
    except ValueError:
        return None


OPPONENT_MODEL = OpponentModel()


# ---------------------------------------------------------------------------
# 5. Equity and board features.
# ---------------------------------------------------------------------------

def board_wetness(board: List[str]) -> int:
    if len(board) < 3:
        return 0
    suit_counts: Dict[str, int] = defaultdict(int)
    ranks = set()
    for card in board:
        suit_counts[card[1]] += 1
        ranks.add(RANK_INDEX[card[0]])
    wetness = 0
    if max(suit_counts.values()) >= 3:
        wetness += 2
    elif max(suit_counts.values()) == 2:
        wetness += 1
    ordered = sorted(ranks)
    if ordered and max(ordered) - min(ordered) <= 5:
        wetness += 1
    return min(3, wetness)


def made_rank(cards: List[str], board: List[str]) -> int:
    try:
        result = eval7.handtype(eval7.evaluate([eval7.Card(card) for card in cards + board]))
        return HAND_VALUE.get(str(result), 0)
    except Exception:
        return 0


def combinations_for_class(hand: str, unavailable: set) -> List[Tuple[str, str]]:
    combinations: List[Tuple[str, str]] = []
    if len(hand) == 2:
        for first in range(4):
            for second in range(first + 1, 4):
                c1, c2 = hand[0] + SUITS[first], hand[0] + SUITS[second]
                if c1 not in unavailable and c2 not in unavailable:
                    combinations.append((c1, c2))
    elif len(hand) == 3:
        if hand[2] == "s":
            for suit in SUITS:
                c1, c2 = hand[0] + suit, hand[1] + suit
                if c1 not in unavailable and c2 not in unavailable:
                    combinations.append((c1, c2))
        else:
            for first in SUITS:
                for second in SUITS:
                    if first == second:
                        continue
                    c1, c2 = hand[0] + first, hand[1] + second
                    if c1 not in unavailable and c2 not in unavailable:
                        combinations.append((c1, c2))
    return combinations


class EquityModel:
    def __init__(self, cfg: Config):
        self.cfg = cfg
        self.cache: Dict[tuple, float] = {}

    def estimate(self, ctx: DecisionContext, villain_range: Optional[Dict[str, float]] = None) -> float:
        simulations = {
            "flop": self.cfg.sims_flop,
            "turn": self.cfg.sims_turn,
            "river": self.cfg.sims_river,
        }.get(ctx.street, self.cfg.sims_flop)
        if villain_range and ctx.active_opponents == 1:
            return self._vs_range(ctx, villain_range, simulations)
        return self._vs_random(ctx, simulations)

    def _vs_random(self, ctx: DecisionContext, simulations: int) -> float:
        opponents = min(ctx.active_opponents, 5)
        key = (tuple(ctx.cards), tuple(ctx.board), opponents, "random")
        if key in self.cache:
            return self.cache[key]
        known = set(ctx.cards + ctx.board)
        deck = [eval7.Card(rank + suit) for rank in RANKS for suit in SUITS if rank + suit not in known]
        hero = [eval7.Card(card) for card in ctx.cards]
        board = [eval7.Card(card) for card in ctx.board]
        missing = 5 - len(board)
        rng = rng_for_state(ctx.state)
        wins = 0.0
        for _ in range(simulations):
            sample = rng.sample(deck, opponents * 2 + missing)
            full_board = board + sample[opponents * 2:]
            hero_score = eval7.evaluate(hero + full_board)
            villain_scores = [
                eval7.evaluate(sample[index:index + 2] + full_board)
                for index in range(0, opponents * 2, 2)
            ]
            best = max(villain_scores)
            if hero_score > best:
                wins += 1.0
            elif hero_score == best:
                wins += 0.5
        result = wins / float(simulations)
        self.cache[key] = result
        return result

    def _vs_range(self, ctx: DecisionContext, villain_range: Dict[str, float], simulations: int) -> float:
        known = set(ctx.cards + ctx.board)
        weighted: List[Tuple[Tuple[str, str], float]] = []
        for hand, frequency in villain_range.items():
            for combo in combinations_for_class(hand, known):
                weighted.append((combo, frequency))
        if not weighted:
            return self._vs_random(ctx, simulations)
        rng = rng_for_state(ctx.state)
        hero = [eval7.Card(card) for card in ctx.cards]
        board = [eval7.Card(card) for card in ctx.board]
        full_deck = [rank + suit for rank in RANKS for suit in SUITS if rank + suit not in known]
        weights = [entry[1] for entry in weighted]
        missing = 5 - len(board)
        wins = 0.0
        for _ in range(simulations):
            villain, _ = rng.choices(weighted, weights=weights, k=1)[0]
            remaining = [card for card in full_deck if card not in villain]
            runout = rng.sample(remaining, missing)
            full_board = board + [eval7.Card(card) for card in runout]
            hero_score = eval7.evaluate(hero + full_board)
            villain_score = eval7.evaluate([eval7.Card(card) for card in villain] + full_board)
            if hero_score > villain_score:
                wins += 1.0
            elif hero_score == villain_score:
                wins += 0.5
        return wins / float(simulations)


# ---------------------------------------------------------------------------
# 6. Legal action builder.
# ---------------------------------------------------------------------------

class Actions:
    @staticmethod
    def passive(ctx: DecisionContext) -> dict:
        return {"action": "check"} if ctx.can_check else {"action": "fold"}

    @staticmethod
    def call_or_passive(ctx: DecisionContext) -> dict:
        return {"action": "call"} if ctx.owed > 0 else Actions.passive(ctx)

    @staticmethod
    def raise_to(ctx: DecisionContext, target: int) -> dict:
        maximum = ctx.stack + ctx.bet_this_street
        if maximum <= ctx.current_bet:
            return Actions.call_or_passive(ctx)
        if maximum <= ctx.min_raise_to or target >= maximum:
            return {"action": "all_in"}
        legal_target = min(max(int(target), ctx.min_raise_to), maximum)
        if legal_target >= maximum:
            return {"action": "all_in"}
        return {"action": "raise", "amount": legal_target}

    @staticmethod
    def pot_bet(ctx: DecisionContext, fraction: float) -> dict:
        return Actions.raise_to(ctx, ctx.current_bet + int(ctx.pot * fraction))


@dataclass
class Proposal:
    action: dict
    equity: float = 0.0
    reason: str = ""


# ---------------------------------------------------------------------------
# 7. Base strategy.
# ---------------------------------------------------------------------------

class BasePolicy:
    def __init__(self, cfg: Config, memory: OpponentModel):
        self.cfg = cfg
        self.memory = memory

    def decide(self, ctx: DecisionContext) -> Proposal:
        if ctx.street == "preflop":
            return self._preflop(ctx)
        return self._postflop(ctx)

    def _frequency_modifier(self, ctx: DecisionContext) -> float:
        result = 1.0
        if ctx.stack_bb < self.cfg.jam_stack_threshold_bb:
            result *= self.cfg.short_stack_frequency
        missing_players = max(0, 5 - ctx.active_opponents)
        result *= 1.0 + missing_players * self.cfg.field_widen_per_missing_player
        return result

    def _preflop(self, ctx: DecisionContext) -> Proposal:
        rng = rng_for_state(ctx.state)
        modifier = self._frequency_modifier(ctx)
        profile = self.memory.profile(ctx.last_aggressor_id)
        villain_pos = (
            position_label(ctx.players, ctx.action_log, ctx.last_aggressor_seat)
            if ctx.last_aggressor_seat is not None else "LJ"
        )
        if ctx.scenario == "open":
            frequency = PreflopRanges.open_frequency(ctx.position, ctx.hand_key)
            frequency *= self.cfg.open_frequency * modifier
            if frequency > 0 and rng.random() <= min(1.0, frequency):
                limpers = sum(1 for action in ctx.preflop_log if action.get("action") == "call")
                target = int(BIG_BLIND * (self.cfg.open_size_bb + limpers))
                return Proposal(Actions.raise_to(ctx, target), reason="open_range")
            return Proposal(Actions.passive(ctx), reason="outside_open_range")

        if ctx.scenario == "face_open":
            boost = (
                self.cfg.small_open_defend_boost
                if ctx.current_bet / float(BIG_BLIND) < self.cfg.small_open_threshold_bb else 1.0
            )
            threebet = PreflopRanges.threebet_frequency(ctx.position, villain_pos, ctx.hand_key)
            threebet *= self.cfg.threebet_frequency * modifier * boost
            if profile and profile.style(self.cfg) == "aggressive":
                threebet *= 0.85
            if threebet > 0 and rng.random() <= min(1.0, threebet):
                multiplier = self.cfg.threebet_size_ip if ctx.in_position else self.cfg.threebet_size_oop
                return Proposal(Actions.raise_to(ctx, int(ctx.current_bet * multiplier)), reason="threebet_range")
            call = PreflopRanges.call_frequency(ctx.position, villain_pos, ctx.hand_key) * boost
            if call > 0 and ctx.effective_owed <= ctx.stack * self.cfg.preflop_call_stack_cap:
                return Proposal({"action": "call"}, reason="defend_range")
            return Proposal(Actions.passive(ctx), reason="fold_to_open")

        if ctx.scenario == "face_3bet":
            if ctx.hand_key in PreflopRanges.JAM and (
                ctx.stack_bb <= self.cfg.jam_stack_threshold_bb or ctx.owed >= ctx.stack * 0.22
            ):
                return Proposal({"action": "all_in"}, reason="premium_jam")
            if ctx.hand_key in PreflopRanges.FOURBET:
                return Proposal(
                    Actions.raise_to(ctx, int(ctx.current_bet * self.cfg.fourbet_size)),
                    reason="fourbet_value",
                )
            if ctx.hand_key in ("JJ", "TT", "AQs") and ctx.owed <= ctx.stack * 0.13:
                return Proposal({"action": "call"}, reason="controlled_threebet_call")
            return Proposal(Actions.passive(ctx), reason="fold_to_threebet")

        if ctx.scenario in ("face_cold_3bet", "face_4bet_plus"):
            if ctx.hand_key in PreflopRanges.JAM:
                return Proposal({"action": "all_in"}, reason="top_range_jam")
            return Proposal(Actions.passive(ctx), reason="high_pressure_fold")

        return Proposal(Actions.passive(ctx), reason="preflop_fallback")

    def _villain_range(self, ctx: DecisionContext) -> Optional[Dict[str, float]]:
        if ctx.active_opponents != 1 or ctx.last_aggressor_seat is None:
            return None
        villain_pos = position_label(ctx.players, ctx.action_log, ctx.last_aggressor_seat)
        if ctx.scenario in ("face_3bet", "face_cold_3bet", "face_4bet_plus"):
            return expand_range("QQ+,AKs,AKo,A5s")
        return PreflopRanges.OPEN.get(villain_pos)

    def _postflop(self, ctx: DecisionContext) -> Proposal:
        equity_model = EquityModel(self.cfg)
        equity = equity_model.estimate(ctx, self._villain_range(ctx))
        wetness = board_wetness(ctx.board)
        rank = made_rank(ctx.cards, ctx.board)
        profile = self.memory.profile(ctx.last_aggressor_id)
        style = profile.style(self.cfg) if profile else "unknown"
        if ctx.owed > 0:
            risk = ctx.action_risk_fraction({"action": "call"})
            required = ctx.pot_odds + self.cfg.call_buffer + self.cfg.risk_tax * risk * risk
            required += self.cfg.multiway_call_tax * max(0, ctx.active_opponents - 1)
            required += self.cfg.wet_board_call_tax * wetness
            if style == "aggressive":
                required -= 0.025
            elif style == "station":
                required += 0.020
            if equity >= self.cfg.raise_equity and rank >= 2:
                return Proposal(Actions.pot_bet(ctx, self.cfg.value_size), equity, "value_raise")
            if equity >= required:
                return Proposal({"action": "call"}, equity, "equity_call")
            return Proposal({"action": "fold"}, equity, "equity_fold")

        if equity >= self.cfg.value_bet_equity or rank >= 3:
            return Proposal(Actions.pot_bet(ctx, self.cfg.value_size), equity, "value_bet")
        was_aggressor = any(
            int(action.get("seat", -1)) == ctx.hero_seat and action.get("action") in ("raise", "all_in")
            for action in ctx.preflop_log
        )
        if ctx.street == "flop" and was_aggressor:
            cbet = self.cfg.cbet_frequency - 0.10 * wetness
            cbet *= 0.62 ** max(0, ctx.active_opponents - 1)
            if style == "station":
                cbet *= 0.55
            if rng_for_state(ctx.state).random() < max(0.0, cbet):
                return Proposal(Actions.pot_bet(ctx, self.cfg.cbet_size), equity, "cbet")
        if equity >= self.cfg.thin_value_equity and ctx.in_position and ctx.active_opponents == 1:
            return Proposal(Actions.pot_bet(ctx, self.cfg.thin_value_size), equity, "thin_value")
        bluff_frequency = self.cfg.bluff_frequency_ip if ctx.in_position else self.cfg.bluff_frequency_oop
        if style != "station" and equity < 0.28 and rng_for_state(ctx.state).random() < bluff_frequency:
            return Proposal(Actions.pot_bet(ctx, self.cfg.thin_value_size), equity, "controlled_bluff")
        return Proposal({"action": "check"}, equity, "check")


# ---------------------------------------------------------------------------
# 8. Risk policy: small, explainable modifications to base actions.
# ---------------------------------------------------------------------------

class RiskPolicy:
    def __init__(self, cfg: Config):
        self.cfg = cfg

    def apply(self, ctx: DecisionContext, proposal: Proposal) -> Proposal:
        action = proposal.action.get("action")
        if action not in ("raise", "all_in") or ctx.street not in ("turn", "river"):
            return proposal
        risk = ctx.action_risk_fraction(proposal.action)
        rank = made_rank(ctx.cards, ctx.board)
        if (
            ctx.street == "turn"
            and ctx.active_opponents >= 2
            and risk >= self.cfg.turn_raise_guard_risk
            and rank < 3
            and proposal.equity < self.cfg.guarded_turn_min_equity
        ):
            return Proposal(Actions.call_or_passive(ctx), proposal.equity, "turn_risk_downgrade")
        if (
            ctx.street == "river"
            and risk >= self.cfg.river_raise_guard_risk
            and rank < 3
            and proposal.equity < self.cfg.guarded_river_min_equity
        ):
            return Proposal(Actions.call_or_passive(ctx), proposal.equity, "river_risk_downgrade")
        return proposal


BASE_POLICY = BasePolicy(CONFIG, OPPONENT_MODEL)
RISK_POLICY = RiskPolicy(CONFIG)


# ---------------------------------------------------------------------------
# 9. Engine entry point.
# ---------------------------------------------------------------------------

def decide(game_state: dict) -> dict:
    try:
        if game_state.get("type") == "warmup":
            return {"action": "check"}
        ctx = DecisionContext.from_state(game_state)
        OPPONENT_MODEL.refresh(ctx)
        proposal = BASE_POLICY.decide(ctx)
        proposal = RISK_POLICY.apply(ctx, proposal)
        return proposal.action
    except Exception:
        if game_state.get("can_check", False):
            return {"action": "check"}
        if int(game_state.get("amount_owed", 0) or 0) <= int(game_state.get("pot", 0) or 0) * 0.08:
            return {"action": "call"}
        return {"action": "fold"}
