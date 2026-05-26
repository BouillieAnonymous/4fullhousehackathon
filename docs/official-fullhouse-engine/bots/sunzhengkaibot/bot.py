import random
import time

try:
    import eval7
    HAS_EVAL7 = True
except Exception:
    eval7 = None
    HAS_EVAL7 = False


# ---------------------------------------------------------------------------
# Constants
# ---------------------------------------------------------------------------

BIG_BLIND = 100
SMALL_BLIND = 50
DECISION_BUDGET = 1.55

RANKS = "23456789TJQKA"
SUITS = "shdc"
RANK_VALUE = {r: i + 2 for i, r in enumerate(RANKS)}
FULL_DECK = [r + s for r in RANKS for s in SUITS]

SIMS_BY_STREET = {
    "flop": 300,
    "turn": 380,
    "river": 500,
}

EQUITY_CACHE = {}


def _range_items(text):
    result = set()
    for raw in text.replace(" ", "").split(","):
        if raw:
            result.add(raw)
    return result


def _pairs_from(rank):
    return {r + r for r in RANKS[RANKS.index(rank):]}


def _suited_from(high, low):
    hi = RANKS.index(high)
    lo = RANKS.index(low)
    return {high + RANKS[i] + "s" for i in range(lo, hi)}


def _offsuit_from(high, low):
    hi = RANKS.index(high)
    lo = RANKS.index(low)
    return {high + RANKS[i] + "o" for i in range(lo, hi)}


EARLY_OPEN = (
    _pairs_from("8")
    | _suited_from("A", "T")
    | _suited_from("K", "Q")
    | _range_items("AQo,AKo,KQo,QJs,JTs,T9s")
)

MIDDLE_OPEN = (
    _pairs_from("6")
    | _suited_from("A", "8")
    | _suited_from("K", "T")
    | _suited_from("Q", "T")
    | _range_items("AJo,AQo,AKo,KQo,KJo,QJo,JTs,T9s,98s,87s")
)

LATE_OPEN = (
    _pairs_from("3")
    | _suited_from("A", "4")
    | _suited_from("K", "8")
    | _suited_from("Q", "9")
    | _suited_from("J", "9")
    | _suited_from("T", "8")
    | _range_items("A9o,ATo,AJo,AQo,AKo,KTo,KJo,KQo,QTo,QJo,JTo,T9o,98s,87s,76s,65s")
)

SMALL_BLIND_OPEN = (
    _pairs_from("4")
    | _suited_from("A", "5")
    | _suited_from("K", "8")
    | _suited_from("Q", "9")
    | _suited_from("J", "9")
    | _range_items("A8o,A9o,ATo,AJo,AQo,AKo,KTo,KJo,KQo,QTo,QJo,JTo,T9s,98s,87s,76s")
)

HEADS_UP_BUTTON_OPEN = (
    _pairs_from("2")
    | _suited_from("A", "2")
    | _suited_from("K", "6")
    | _suited_from("Q", "8")
    | _suited_from("J", "8")
    | _suited_from("T", "8")
    | _range_items("A6o,A7o,A8o,A9o,ATo,AJo,AQo,AKo,K8o,K9o,KTo,KJo,KQo,Q9o,QTo,QJo,J9o,JTo,T9o,98o,98s,87s,76s")
)

BIG_BLIND_DEFEND = (
    _pairs_from("4")
    | _suited_from("A", "5")
    | _suited_from("K", "9")
    | _suited_from("Q", "T")
    | _range_items("A9o,ATo,AJo,AQo,AKo,KTo,KJo,KQo,QJo,JTo,JTs,T9s,98s")
)

THREE_BET_VALUE = _range_items("AA,KK,QQ,JJ,TT,AKs,AKo,AQs,AQo")
THREE_BET_BLUFF = _range_items("A5s,A4s,KQs")
CALL_VS_RAISE = (
    _range_items("QQ,JJ,TT,99,88,77,AKs,AKo,AQs,AQo,AJs,ATs,KQs,KJs,QJs,JTs,T9s,98s")
    | _pairs_from("5")
)
HEADS_UP_BB_3BET = (
    THREE_BET_VALUE
    | _range_items("99,88,77,AJs,ATs,A5s,A4s,KQs,KQo,KJs,QJs,JTs")
)
HU_BB_3BET_VALUE = (
    _pairs_from("T")
    | _suited_from("A", "J")
    | _offsuit_from("A", "Q")
    | _range_items("KQs")
)
HU_BB_3BET_MIXED = _range_items("99,88,77,ATs,A5s,A4s,KQo,KJs,QJs,JTs")
HEADS_UP_BB_CALL = (
    _pairs_from("2")
    | _suited_from("A", "2")
    | _suited_from("K", "5")
    | _suited_from("Q", "8")
    | _suited_from("J", "8")
    | _suited_from("T", "8")
    | _range_items("A7o,A8o,A9o,ATo,AJo,AQo,AKo,K9o,KTo,KJo,KQo,QTo,QJo,JTo,T9o,98o,98s,87s,76s,65s")
)
CONTINUE_VS_BIG_ACTION = _range_items("AA,KK,QQ,AKs,AKo")
PREFLOP_ALLIN_CORE = _range_items("AA,KK")
SHORT_BTN_SHOVE_12BB = (
    _pairs_from("2")
    | _suited_from("A", "2")
    | _offsuit_from("A", "8")
    | _suited_from("K", "9")
    | _offsuit_from("K", "T")
    | _suited_from("Q", "T")
    | _range_items("QJo,JTs")
)
SHORT_BTN_SHOVE_18BB = (
    _pairs_from("4")
    | _suited_from("A", "8")
    | _offsuit_from("A", "T")
    | _suited_from("K", "T")
    | _range_items("KQo,QJs,JTs")
)
SHORT_BTN_SHOVE_20BB = (
    _pairs_from("5")
    | _suited_from("A", "5")
    | _offsuit_from("A", "T")
    | _suited_from("K", "T")
    | _range_items("KQo,QJs,JTs")
)
CRITICAL_BB_REJAM_12BB_VS_OPEN = (
    _pairs_from("2")
    | _suited_from("A", "5")
    | _offsuit_from("A", "9")
    | _suited_from("K", "T")
    | _range_items("KQo,QJs,JTs")
)
SHORT_BB_REJAM_20BB_VS_OPEN = (
    _pairs_from("5")
    | _suited_from("A", "9")
    | _offsuit_from("A", "T")
    | _suited_from("K", "T")
    | _range_items("KQo,QJs")
)
BTN_SHOVE_12_15 = (
    _pairs_from("5")
    | _suited_from("A", "T")
    | _offsuit_from("A", "J")
    | _range_items("KQs")
)
BTN_SHOVE_15_18 = (
    _pairs_from("7")
    | _suited_from("A", "J")
    | _offsuit_from("A", "Q")
    | _range_items("KQs")
)
BB_REJAM_12_18 = (
    _pairs_from("6")
    | _suited_from("A", "T")
    | _offsuit_from("A", "J")
    | _range_items("KQs")
)
MEDIUM_REJAM_25BB = (
    _pairs_from("7")
    | _suited_from("A", "J")
    | _offsuit_from("A", "Q")
    | _range_items("KQs")
)
HU_BTN_STEAL_18_35 = (
    _pairs_from("2")
    | _suited_from("A", "2")
    | _offsuit_from("A", "7")
    | _suited_from("K", "7")
    | _offsuit_from("K", "T")
    | _suited_from("Q", "9")
    | _suited_from("J", "9")
    | _range_items("QJo,T9s,98s")
)

# ---------------------------------------------------------------------------
# Basic helpers
# ---------------------------------------------------------------------------

def _safe_int(value, default=0):
    try:
        return int(value)
    except Exception:
        return default


def _safe_bool(value, default=False):
    if isinstance(value, bool):
        return value
    return default


def _safe_list(value):
    if isinstance(value, list):
        return list(value)
    return []


def _safe_dict(value):
    if isinstance(value, dict):
        return dict(value)
    return {}


def _clamp(value, low, high):
    if high < low:
        return low
    return max(low, min(high, value))


def _rank(card):
    if isinstance(card, str) and len(card) >= 2:
        return card[0]
    return ""


def _suit(card):
    if isinstance(card, str) and len(card) >= 2:
        return card[1]
    return ""


def _clean_cards(cards, limit):
    result = []
    seen = set()
    for card in _safe_list(cards):
        if not isinstance(card, str) or len(card) < 2:
            continue
        rank = card[0]
        suit = card[1]
        if rank not in RANK_VALUE or suit not in SUITS:
            continue
        code = rank + suit
        if code in seen:
            continue
        seen.add(code)
        result.append(code)
        if len(result) >= limit:
            break
    return result


def _stable_seed(ctx):
    pieces = [
        "".join(ctx["your_cards"]),
        "".join(ctx["community_cards"]),
        ctx["street"],
        str(ctx["pot"]),
        str(ctx["current_bet"]),
        str(ctx["amount_owed"]),
        str(len(ctx["action_log"])),
    ]
    text = "|".join(pieces)
    value = 2166136261
    for ch in text:
        value ^= ord(ch)
        value = (value * 16777619) & 0xFFFFFFFF
    return value


def mix(ctx, salt, freq):
    if freq <= 0:
        return False
    if freq >= 1:
        return True
    pieces = [
        "".join(ctx["your_cards"]),
        "".join(ctx["community_cards"]),
        ctx["street"],
        str(ctx["pot"]),
        str(ctx["current_bet"]),
        str(ctx["amount_owed"]),
        str(len(ctx["action_log"])),
        str(salt),
    ]
    text = "|".join(pieces)
    value = 2166136261
    for ch in text:
        value ^= ord(ch)
        value = (value * 16777619) & 0xFFFFFFFF
    return (value % 10000) < int(freq * 10000)


def _action_name(item):
    return str(_safe_dict(item).get("action", "")).lower()


def _action_amount(item):
    return max(0, _safe_int(_safe_dict(item).get("amount", 0), 0))


def _action_seat(item):
    seat = _safe_dict(item).get("seat", None)
    if isinstance(seat, int):
        return seat
    try:
        return int(seat)
    except Exception:
        return None


# ---------------------------------------------------------------------------
# Input safety layer
# ---------------------------------------------------------------------------

def _blind_seats(action_log):
    small = None
    big = None
    for item in action_log:
        name = _action_name(item)
        if name == "small_blind":
            small = _action_seat(item)
        elif name == "big_blind":
            big = _action_seat(item)
    return small, big


def _player_is_live(player):
    player = _safe_dict(player)
    if player.get("is_folded") is True:
        return False
    if str(player.get("state", "")).lower() in ("folded", "busted"):
        return False
    return True


def _player_is_available(player):
    player = _safe_dict(player)
    if not _player_is_live(player):
        return False
    if player.get("is_all_in") is True:
        return False
    return True


def _infer_hero_seat(players, stack, bet_this_street):
    exact = []
    stack_only = []
    bet_only = []
    for player in players:
        player = _safe_dict(player)
        seat = player.get("seat", None)
        if not isinstance(seat, int):
            try:
                seat = int(seat)
            except Exception:
                continue
        p_stack = _safe_int(player.get("stack", -1), -1)
        p_bet = _safe_int(player.get("bet_this_street", -1), -1)
        live = _player_is_live(player)
        if live and p_stack == stack:
            stack_only.append(seat)
            if p_bet == bet_this_street:
                exact.append(seat)
        if live and p_bet == bet_this_street:
            bet_only.append(seat)

    if len(exact) == 1:
        return exact[0]
    if len(stack_only) == 1:
        return stack_only[0]
    if len(bet_only) == 1:
        return bet_only[0]
    return None


def _derive_position(table_size, hero_seat, action_log, can_check, amount_owed, current_bet, street):
    small, big = _blind_seats(action_log)
    if hero_seat is None:
        if table_size == 2:
            if can_check or amount_owed <= 0:
                return "BB"
            if street == "preflop":
                return "BB" if current_bet > BIG_BLIND else "BTN"
            return "BB"
        return "MP"

    if table_size == 2:
        if small is not None and hero_seat == small:
            return "BTN"
        if big is not None and hero_seat == big:
            return "BB"
        if street == "preflop" and amount_owed > 0:
            return "BB" if current_bet > BIG_BLIND else "BTN"
        return "BB" if can_check or amount_owed <= 0 else "BTN"

    if small is not None:
        dealer = (small - 1) % table_size
    elif big is not None:
        dealer = (big - 2) % table_size
    else:
        dealer = 0

    offset = (hero_seat - dealer) % table_size
    if offset == 0:
        return "BTN"
    if small is not None and hero_seat == small:
        return "SB"
    if big is not None and hero_seat == big:
        return "BB"
    if offset == 1:
        return "SB"
    if offset == 2:
        return "BB"

    after_big = (hero_seat - (big if big is not None else 0)) % table_size
    if table_size >= 6:
        if after_big == 1:
            return "UTG"
        if after_big == 2:
            return "MP"
        if after_big == 3:
            return "CO"
        return "BTN"
    if table_size == 5:
        return "MP" if after_big == 1 else "CO"
    if table_size == 4:
        return "CO"
    return "MP"


def _count_active_opponents(players, hero_seat):
    live = 0
    for player in players:
        if _player_is_live(player):
            live += 1
    if live <= 0:
        return 1
    if hero_seat is None:
        return max(1, live - 1)
    return max(1, live - 1)


def _count_available_opponents(players, hero_seat):
    live = 0
    for player in players:
        player = _safe_dict(player)
        seat = player.get("seat", None)
        try:
            seat = int(seat)
        except Exception:
            seat = None
        if hero_seat is not None and seat == hero_seat:
            continue
        if _player_is_available(player):
            live += 1
    return max(1, live)


def _hand_action_stats(action_log, hero_seat):
    raises = 0
    calls = 0
    checks = 0
    folds = 0
    limps = 0
    before_raise = True
    last_aggressive_seat = None
    max_aggressive_amount = 0

    for item in action_log:
        name = _action_name(item)
        amount = _action_amount(item)
        seat = _action_seat(item)
        if name in ("small_blind", "big_blind"):
            continue
        if name in ("raise", "all_in"):
            raises += 1
            before_raise = False
            last_aggressive_seat = seat
            max_aggressive_amount = max(max_aggressive_amount, amount)
        elif name == "call":
            calls += 1
            if before_raise:
                limps += 1
        elif name == "check":
            checks += 1
        elif name == "fold":
            folds += 1

    hero_was_last_aggressor = hero_seat is not None and last_aggressive_seat == hero_seat
    return {
        "raises": raises,
        "calls": calls,
        "checks": checks,
        "folds": folds,
        "limps": limps,
        "hero_was_last_aggressor": hero_was_last_aggressor,
        "max_aggressive_amount": max_aggressive_amount,
    }


def build_context(game_state: dict) -> dict:
    source = _safe_dict(game_state)
    your_cards = _clean_cards(source.get("your_cards", []), 2)
    community_cards = _clean_cards(source.get("community_cards", []), 5)
    street = str(source.get("street", "preflop")).lower()
    if street not in ("preflop", "flop", "turn", "river"):
        street = "preflop"

    pot = max(0, _safe_int(source.get("pot", 0), 0))
    your_stack = max(0, _safe_int(source.get("your_stack", 0), 0))
    amount_owed = max(0, _safe_int(source.get("amount_owed", 0), 0))
    current_bet = max(0, _safe_int(source.get("current_bet", 0), 0))
    min_raise_default = max(200, current_bet * 2)
    min_raise_to = _safe_int(source.get("min_raise_to", min_raise_default), min_raise_default)
    min_raise_to = max(0, min_raise_to)
    can_check = _safe_bool(source.get("can_check", amount_owed == 0), amount_owed == 0)
    if amount_owed <= 0:
        can_check = True

    players = []
    for player in _safe_list(source.get("players", [])):
        if isinstance(player, dict):
            players.append(dict(player))

    action_log = []
    for item in _safe_list(source.get("action_log", [])):
        if isinstance(item, dict):
            action_log.append(dict(item))

    bet_this_street = max(0, current_bet - amount_owed)
    table_size = max(2, len(players))
    hero_seat = _infer_hero_seat(players, your_stack, bet_this_street)
    position = _derive_position(table_size, hero_seat, action_log, can_check, amount_owed, current_bet, street)
    active_opponents = _count_active_opponents(players, hero_seat)
    available_opponents = _count_available_opponents(players, hero_seat)
    stats = _hand_action_stats(action_log, hero_seat)

    return {
        "your_cards": your_cards,
        "community_cards": community_cards,
        "street": street,
        "pot": pot,
        "your_stack": your_stack,
        "amount_owed": amount_owed,
        "can_check": can_check,
        "current_bet": current_bet,
        "min_raise_to": min_raise_to,
        "players": players,
        "action_log": action_log,
        "bet_this_street": bet_this_street,
        "max_raise_to": your_stack + bet_this_street,
        "table_size": table_size,
        "stack_bb": your_stack / BIG_BLIND,
        "is_heads_up": table_size == 2,
        "active_opponents": active_opponents,
        "available_opponents": available_opponents,
        "position": position,
        "hero_seat": hero_seat,
        "stats": stats,
    }


# ---------------------------------------------------------------------------
# Output safety layer
# ---------------------------------------------------------------------------

def _fallback_action(ctx):
    return {"action": "check"} if ctx["can_check"] else {"action": "fold"}


def sanitize_action(action: dict, ctx: dict) -> dict:
    fallback = _fallback_action(ctx)
    if not isinstance(action, dict):
        return fallback

    name = str(action.get("action", "")).lower()
    owed = ctx["amount_owed"]
    stack = ctx["your_stack"]

    if name == "fold":
        return {"action": "check"} if ctx["can_check"] else {"action": "fold"}

    if name == "check":
        return {"action": "check"} if ctx["can_check"] else {"action": "fold"}

    if name == "call":
        if owed <= 0:
            return {"action": "check"}
        if stack <= 0:
            return fallback
        return {"action": "call"}

    if name == "raise":
        try:
            amount = int(action.get("amount"))
        except Exception:
            return fallback

        min_to = max(ctx["min_raise_to"], ctx["current_bet"] + BIG_BLIND)
        max_to = ctx["max_raise_to"]
        if max_to < min_to:
            if ctx["can_check"] or owed <= 0:
                return {"action": "check"}
            if stack <= 0:
                return fallback
            call_risk = owed / max(1, stack)
            if call_risk > 0.15:
                return {"action": "fold"}
            return {"action": "call"}
        amount = _clamp(amount, min_to, max_to)
        return {"action": "raise", "amount": int(amount)}

    if name == "all_in":
        if stack <= 0:
            return fallback
        code = hand_code(ctx["your_cards"])
        stack_bb = ctx["stack_bb"]
        if stack_bb > 35 and code not in PREFLOP_ALLIN_CORE:
            return fallback
        if ctx["street"] == "preflop" and 25 < stack_bb <= 35 and code not in PREFLOP_ALLIN_CORE:
            return fallback
        if ctx["street"] == "preflop" and stack_bb <= 25:
            shove_ok = (
                code in PREFLOP_ALLIN_CORE
                or code in SHORT_BTN_SHOVE_12BB
                or code in SHORT_BTN_SHOVE_18BB
                or code in SHORT_BTN_SHOVE_20BB
                or code in CRITICAL_BB_REJAM_12BB_VS_OPEN
                or code in SHORT_BB_REJAM_20BB_VS_OPEN
                or code in MEDIUM_REJAM_25BB
            )
            if not shove_ok:
                return fallback
        return {"action": "all_in"}

    return fallback


def _raise_to(ctx, amount):
    return {"action": "raise", "amount": int(amount)}


def _bet_pot_fraction(ctx, fraction):
    pot = max(BIG_BLIND, ctx["pot"])
    target = ctx["current_bet"] + int(pot * fraction)
    return _raise_to(ctx, target)


# ---------------------------------------------------------------------------
# Hand classification
# ---------------------------------------------------------------------------

def hand_code(cards):
    if len(cards) < 2:
        return ""
    a = cards[0]
    b = cards[1]
    r1 = _rank(a)
    r2 = _rank(b)
    s1 = _suit(a)
    s2 = _suit(b)
    if r1 not in RANK_VALUE or r2 not in RANK_VALUE:
        return ""
    if r1 == r2:
        return r1 + r2
    if RANK_VALUE[r2] > RANK_VALUE[r1]:
        r1, r2, s1, s2 = r2, r1, s2, s1
    return r1 + r2 + ("s" if s1 == s2 else "o")


def preflop_score(cards):
    code = hand_code(cards)
    if not code:
        return 0.0
    high = RANK_VALUE[code[0]]
    low = RANK_VALUE[code[1]]
    if code[0] == code[1]:
        return 42.0 + high * 3.8

    gap = high - low - 1
    score = high * 3.0 + low * 1.65
    if code.endswith("s"):
        score += 3.6
    if gap == 0:
        score += 4.6
    elif gap == 1:
        score += 2.4
    elif gap == 2:
        score += 0.8
    else:
        score -= min(9.0, gap * 1.7)
    if high == 14:
        score += 3.8
    if high >= 11 and low >= 10:
        score += 2.6
    return _clamp(score, 0.0, 100.0)


def _range_for_position(ctx):
    if ctx["is_heads_up"]:
        return HEADS_UP_BUTTON_OPEN if ctx["position"] == "BTN" else BIG_BLIND_DEFEND
    if ctx["position"] == "SB":
        return SMALL_BLIND_OPEN
    if ctx["position"] in ("BTN", "CO"):
        return LATE_OPEN
    if ctx["position"] in ("MP", "HJ"):
        return MIDDLE_OPEN
    if ctx["position"] == "BB":
        return BIG_BLIND_DEFEND
    return EARLY_OPEN


def _pot_odds(ctx):
    owed = min(ctx["amount_owed"], ctx["your_stack"])
    if owed <= 0:
        return 0.0
    return owed / max(1, ctx["pot"] + owed)


def _stack_risk(ctx):
    if ctx["your_stack"] <= 0:
        return 1.0
    return min(ctx["amount_owed"], ctx["your_stack"]) / max(1, ctx["your_stack"])


def _cheap_preflop_continue(ctx, code, score):
    price = _pot_odds(ctx)
    risk = _stack_risk(ctx)
    stack_bb = ctx["your_stack"] / BIG_BLIND
    if risk > 0.20:
        return False
    if stack_bb < 18 and code not in CONTINUE_VS_BIG_ACTION and score < 69:
        return False
    if stack_bb < 30 and code not in CALL_VS_RAISE and score < 66:
        return False
    if code in CALL_VS_RAISE and price <= (0.31 if ctx["is_heads_up"] else 0.27):
        return True
    if ctx["position"] == "BB" and code in BIG_BLIND_DEFEND and price <= 0.30 and risk <= 0.12:
        return True
    if ctx["is_heads_up"] and score >= 58 and price <= 0.26 and risk <= 0.11:
        return True
    return False


# ---------------------------------------------------------------------------
# Board danger and equity
# ---------------------------------------------------------------------------

def _straight_ready(rank_values):
    ranks = set(rank_values)
    if 14 in ranks:
        ranks.add(1)
    ordered = sorted(ranks)
    run = 1
    best = 1
    for i in range(1, len(ordered)):
        if ordered[i] == ordered[i - 1] + 1:
            run += 1
            best = max(best, run)
        elif ordered[i] != ordered[i - 1]:
            run = 1
    return best >= 5


def board_danger(board):
    if len(board) < 3:
        return 0.0

    ranks = [RANK_VALUE.get(_rank(c), 0) for c in board]
    suits = [_suit(c) for c in board]
    rank_groups = [ranks.count(r) for r in set(ranks)]
    suit_groups = [suits.count(s) for s in set(suits)]
    max_suit = max(suit_groups) if suit_groups else 1
    max_group = max(rank_groups) if rank_groups else 1

    unique = sorted(set(ranks))
    if 14 in unique:
        unique = [1] + unique
    tight_span = 12
    for i in range(len(unique)):
        window = unique[i:i + 4]
        if len(window) >= 3:
            tight_span = min(tight_span, window[-1] - window[0])

    danger = 0.0
    if max_suit >= 3:
        danger += 0.24
    if max_suit >= 4:
        danger += 0.20
    if tight_span <= 4:
        danger += 0.22
    elif tight_span <= 6:
        danger += 0.10
    if max_group >= 2:
        danger += 0.09
    if ranks and max(ranks) >= 12:
        danger += 0.04
    return _clamp(danger, 0.0, 1.0)


def board_paired(board):
    ranks = [RANK_VALUE.get(_rank(c), 0) for c in board]
    return len(ranks) != len(set(ranks))


def draw_potential(hole, board):
    if len(board) < 3 or len(hole) < 2:
        return 0.0
    cards = hole + board
    ranks = [RANK_VALUE.get(_rank(c), 0) for c in cards]
    suits = [_suit(c) for c in cards]
    flush_draw = any(suits.count(s) == 4 for s in set(suits))

    unique = sorted(set(ranks))
    if 14 in unique:
        unique = [1] + unique
    straight_draw = False
    for i in range(len(unique)):
        window = unique[i:i + 4]
        if len(window) == 4 and window[-1] - window[0] <= 4:
            straight_draw = True
            break

    value = 0.0
    if flush_draw:
        value += 0.16
    if straight_draw:
        value += 0.12
    return value


def made_strength(hole, board):
    cards = hole + board
    if len(cards) < 5:
        return "high"

    ranks = [RANK_VALUE.get(_rank(c), 0) for c in cards]
    suits = [_suit(c) for c in cards]
    counts = sorted([ranks.count(r) for r in set(ranks)], reverse=True)
    first = counts[0] if counts else 1
    second = counts[1] if len(counts) > 1 else 1
    flush = any(suits.count(s) >= 5 for s in set(suits))
    straight = _straight_ready(ranks)

    if first >= 4:
        return "quads"
    if first >= 3 and second >= 2:
        return "full"
    if flush:
        return "flush"
    if straight:
        return "straight"
    if first >= 3:
        return "trips"
    if first >= 2 and second >= 2:
        return "two_pair"
    if first >= 2:
        return "pair"
    return "high"


def hero_made_class(hole, board):
    overall = made_strength(hole, board)
    if len(hole) < 2 or len(board) < 3:
        return "high"

    hole_ranks = [RANK_VALUE.get(_rank(c), 0) for c in hole]
    board_ranks = [RANK_VALUE.get(_rank(c), 0) for c in board]
    if not board_ranks:
        return "high"

    hole_counts = {}
    board_counts = {}
    for rank in hole_ranks:
        hole_counts[rank] = hole_counts.get(rank, 0) + 1
    for rank in board_ranks:
        board_counts[rank] = board_counts.get(rank, 0) + 1

    top_board = max(board_ranks)
    board_pair_ranks = {rank for rank, count in board_counts.items() if count >= 2}
    hero_pair_ranks = {
        rank
        for rank, count in hole_counts.items()
        if count + board_counts.get(rank, 0) >= 2
    }

    if overall in ("straight", "flush", "full", "quads"):
        return overall

    if overall == "trips":
        trips_with_hero = any(
            hole_counts.get(rank, 0) > 0 and hole_counts.get(rank, 0) + board_counts.get(rank, 0) >= 3
            for rank in set(hole_ranks + board_ranks)
        )
        return "trips" if trips_with_hero else "board_pair"

    if overall == "two_pair":
        if hero_pair_ranks:
            return "two_pair"
        return "board_pair" if board_pair_ranks else "high"

    if overall == "pair":
        if not hero_pair_ranks:
            return "board_pair" if board_pair_ranks else "high"
        if hole_ranks[0] == hole_ranks[1]:
            return "over_pair" if hole_ranks[0] > top_board else "pair"
        best_hero_pair = max(hero_pair_ranks)
        return "top_pair" if best_hero_pair == top_board else "pair"

    return "board_pair" if board_pair_ranks else "high"


def fallback_equity(hole, board, opponents):
    if len(hole) < 2:
        return 0.20
    if not board:
        return _clamp(preflop_score(hole) / 100.0 - 0.065 * (opponents - 1), 0.04, 0.88)

    cards = hole + board
    ranks = [RANK_VALUE.get(_rank(c), 0) for c in cards]
    suits = [_suit(c) for c in cards]
    counts = sorted([ranks.count(r) for r in set(ranks)], reverse=True)
    first = counts[0] if counts else 1
    second = counts[1] if len(counts) > 1 else 1
    flush = any(suits.count(s) >= 5 for s in set(suits))
    straight = _straight_ready(ranks)

    if first >= 4:
        equity = 0.91
    elif first >= 3 and second >= 2:
        equity = 0.86
    elif flush or straight:
        equity = 0.75
    elif first >= 3:
        equity = 0.64
    elif first >= 2 and second >= 2:
        equity = 0.55
    elif first >= 2:
        hole_ranks = [RANK_VALUE.get(_rank(c), 0) for c in hole]
        board_top = max([RANK_VALUE.get(_rank(c), 0) for c in board] or [2])
        equity = 0.49 if max(hole_ranks) >= board_top else 0.39
    else:
        equity = 0.25 + preflop_score(hole) / 420.0 + draw_potential(hole, board)

    equity -= 0.065 * (opponents - 1)
    equity -= board_danger(board) * 0.04
    return _clamp(equity, 0.02, 0.95)


def estimate_equity(hole, board, num_opponents, street, deadline):
    opponents = max(1, min(5, _safe_int(num_opponents, 1)))
    key = (tuple(sorted(hole)), tuple(board), opponents, street)
    if key in EQUITY_CACHE:
        return EQUITY_CACHE[key]
    if len(EQUITY_CACHE) > 500:
        EQUITY_CACHE.clear()

    if time.time() > deadline:
        return fallback_equity(hole, board, opponents)

    if not HAS_EVAL7:
        equity = fallback_equity(hole, board, opponents)
        EQUITY_CACHE[key] = equity
        return equity

    try:
        used = set(hole + board)
        if len(used) != len(hole) + len(board):
            raise ValueError("duplicate cards")
        need_board = 5 - len(board)
        need_cards = opponents * 2 + need_board
        remaining = [c for c in FULL_DECK if c not in used]
        if need_board < 0 or need_cards > len(remaining):
            raise ValueError("bad card count")

        hero_cards = [eval7.Card(c) for c in hole]
        known_board = [eval7.Card(c) for c in board]
        base_sims = SIMS_BY_STREET.get(street, 300)
        if opponents >= 2:
            base_sims = int(base_sims * 0.76)
        if opponents >= 4:
            base_sims = int(base_sims * 0.58)
        sims = max(80, base_sims)
        rng = random.Random(len(board) * 1009 + opponents * 917 + sum(RANK_VALUE.get(_rank(c), 0) for c in hole + board))

        share = 0.0
        done = 0
        for i in range(sims):
            if i % 24 == 0 and time.time() > deadline:
                break
            draw = rng.sample(remaining, need_cards)
            cursor = 0
            villains = []
            for _ in range(opponents):
                villains.append([eval7.Card(draw[cursor]), eval7.Card(draw[cursor + 1])])
                cursor += 2
            final_board = known_board + [eval7.Card(c) for c in draw[cursor:]]
            hero_score = eval7.evaluate(hero_cards + final_board)
            best = hero_score
            tied = 1
            for villain in villains:
                score = eval7.evaluate(villain + final_board)
                if score > best:
                    best = score
                    tied = 1
                elif score == best:
                    tied += 1
            if hero_score == best:
                share += 1.0 / tied
            done += 1

        if done < 40:
            equity = fallback_equity(hole, board, opponents)
        else:
            equity = share / done
    except Exception:
        equity = fallback_equity(hole, board, opponents)

    equity = _clamp(equity, 0.0, 1.0)
    EQUITY_CACHE[key] = equity
    return equity


def equity_bucket(equity):
    if equity >= 0.88:
        return "monster"
    if equity >= 0.72:
        return "strong"
    if equity >= 0.52:
        return "medium"
    if equity >= 0.35:
        return "marginal"
    return "trash"


# ---------------------------------------------------------------------------
# Preflop strategy
# ---------------------------------------------------------------------------

def _allow_preflop_allin(ctx, code):
    stack_bb = ctx["your_stack"] / BIG_BLIND
    risk = _stack_risk(ctx)
    if code in PREFLOP_ALLIN_CORE and stack_bb <= 18:
        return True
    if code in PREFLOP_ALLIN_CORE and risk >= 0.50:
        return True
    return False


def preflop_decision(ctx, rng):
    cards = ctx["your_cards"]
    code = hand_code(cards)
    score = preflop_score(cards)
    owed = ctx["amount_owed"]
    stack = ctx["your_stack"]
    stack_bb = ctx["stack_bb"]
    raises = ctx["stats"]["raises"]
    limps = ctx["stats"]["limps"]
    price = _pot_odds(ctx)
    risk = _stack_risk(ctx)
    preserve = stack_bb <= 35
    multiway_tax = 0 if ctx["is_heads_up"] else 5
    playable_range = _range_for_position(ctx)

    if ctx["is_heads_up"]:
        open_ratio = ctx["current_bet"] / BIG_BLIND
        small_open = open_ratio <= 2.2
        normal_open = open_ratio <= 2.5

        if stack_bb <= 12:
            if raises <= 0 and ctx["position"] == "BTN":
                if code in SHORT_BTN_SHOVE_12BB:
                    return {"action": "all_in"}
                if code in HU_BTN_STEAL_18_35 or score >= 54:
                    return {"action": "check"} if ctx["can_check"] else _raise_to(ctx, BIG_BLIND * 2.0)
                return {"action": "fold"} if not ctx["can_check"] else {"action": "check"}
            if raises == 1 and ctx["position"] == "BB":
                if normal_open and code in CRITICAL_BB_REJAM_12BB_VS_OPEN:
                    return {"action": "all_in"}
                if code in CONTINUE_VS_BIG_ACTION:
                    return {"action": "call"}
                return {"action": "fold"}

        if 12 < stack_bb <= 18:
            if raises <= 0 and ctx["position"] == "BTN":
                if stack_bb <= 15 and code in BTN_SHOVE_12_15 and mix(ctx, "btn_shove_12_15", 0.55):
                    return {"action": "all_in"}
                if 15 < stack_bb <= 18 and code in BTN_SHOVE_15_18 and mix(ctx, "btn_shove_15_18", 0.40):
                    return {"action": "all_in"}
                if code in HU_BTN_STEAL_18_35 or score >= 54:
                    return _raise_to(ctx, BIG_BLIND * 2.05)
                return {"action": "fold"} if not ctx["can_check"] else {"action": "check"}
            if raises == 1 and ctx["position"] == "BB":
                if normal_open and code in BB_REJAM_12_18:
                    return {"action": "all_in"}
                if small_open and code in _range_items("KQs,KQo,QJs,JTs,88,77,66") and risk <= 0.11:
                    return {"action": "call"}
                if code in CONTINUE_VS_BIG_ACTION and risk <= 0.30:
                    return {"action": "call"}
                return {"action": "fold"}

        if 18 < stack_bb <= 25:
            if raises <= 0 and ctx["position"] == "BTN":
                if code in CONTINUE_VS_BIG_ACTION and mix(ctx, "btn_shove_25_top", 0.20):
                    return {"action": "all_in"}
                if code in HU_BTN_STEAL_18_35 or score >= 53:
                    return _raise_to(ctx, BIG_BLIND * 2.15)
                return {"action": "fold"} if not ctx["can_check"] else {"action": "check"}
            if raises == 1 and ctx["position"] == "BB":
                if normal_open and code in MEDIUM_REJAM_25BB:
                    return {"action": "all_in"}
                if small_open and code in HEADS_UP_BB_CALL and risk <= 0.12:
                    return {"action": "call"}
                if (not normal_open) and code in CONTINUE_VS_BIG_ACTION and risk <= 0.25:
                    return {"action": "call"}
                return {"action": "fold"}

        if 25 < stack_bb <= 35 and raises == 1 and ctx["position"] == "BB":
            if small_open and code in HU_BB_3BET_VALUE and risk <= 0.20:
                return _raise_to(ctx, max(ctx["min_raise_to"], int(ctx["current_bet"] * 3.05)))
            if (
                small_open
                and code in HU_BB_3BET_MIXED
                and risk <= 0.16
                and mix(ctx, "hu_bb_mixed_3bet_25_35", 0.06 if preserve else 0.12)
            ):
                return _raise_to(ctx, max(ctx["min_raise_to"], int(ctx["current_bet"] * 3.0)))
            if small_open and code in HEADS_UP_BB_CALL and risk <= 0.12:
                return {"action": "call"}
            if code in CONTINUE_VS_BIG_ACTION and risk <= 0.22:
                return {"action": "call"}
            return {"action": "fold"}

    if _allow_preflop_allin(ctx, code) and owed > stack * 0.45:
        return {"action": "all_in"}

    if owed <= 0:
        if ctx["can_check"] and ctx["position"] == "BB" and code not in THREE_BET_VALUE:
            if limps <= 1 or score < 72:
                return {"action": "check"}

        if code in playable_range or score >= 74 + multiway_tax:
            size_bb = 2.05 if ctx["is_heads_up"] else 2.55
            size_bb += min(1.5, limps * 0.45)
            if stack_bb < 22:
                size_bb = min(size_bb, 2.05)
            return _raise_to(ctx, BIG_BLIND * size_bb)
        return {"action": "check"}

    if raises <= 0:
        if ctx["is_heads_up"] and ctx["position"] == "BTN":
            if code in HEADS_UP_BUTTON_OPEN or score >= 54:
                open_size = 2.15 if stack_bb >= 25 else 2.10
                return _raise_to(ctx, BIG_BLIND * open_size)
            if score >= 48 and risk <= 0.06:
                return {"action": "call"}
            return {"action": "fold"}

        should_open = code in playable_range or score >= (68 if ctx["is_heads_up"] else 73 + multiway_tax)
        if should_open and ctx["position"] not in ("BB",):
            size_bb = 2.05 if ctx["is_heads_up"] else 2.55
            size_bb += min(1.2, limps * 0.45)
            return _raise_to(ctx, BIG_BLIND * size_bb)

        if code in playable_range and price <= (0.28 if ctx["is_heads_up"] else 0.23) and risk <= 0.12:
            return {"action": "call"}
        if code in THREE_BET_VALUE and risk <= 0.18:
            return {"action": "call"}
        return {"action": "fold"}

    if raises == 1:
        if ctx["is_heads_up"] and ctx["position"] == "BB":
            open_bb = ctx["current_bet"] / BIG_BLIND
            small_open = open_bb <= 2.35
            if code in HU_BB_3BET_VALUE and risk <= 0.24:
                if code in PREFLOP_ALLIN_CORE and stack_bb <= 15:
                    return {"action": "all_in"}
                size = 3.05 if small_open else 3.25
                return _raise_to(ctx, max(ctx["min_raise_to"], int(ctx["current_bet"] * size)))
            if (
                stack_bb > 35
                and small_open
                and code in HU_BB_3BET_MIXED
                and risk <= 0.16
                and mix(ctx, "hu_bb_mixed_3bet", 0.08 if preserve else 0.18)
            ):
                size = 3.0
                return _raise_to(ctx, max(ctx["min_raise_to"], int(ctx["current_bet"] * size)))
            if small_open and code in HEADS_UP_BB_CALL and price <= 0.36 and risk <= 0.16:
                return {"action": "call"}
            if small_open and score >= 55 and price <= 0.32 and risk <= 0.12:
                return {"action": "call"}
            if (not small_open) and code in HEADS_UP_BB_CALL and price <= 0.25 and risk <= 0.10:
                return {"action": "call"}
            if code in CONTINUE_VS_BIG_ACTION and risk <= 0.22:
                return {"action": "call"}
            return {"action": "fold"}

        if code in THREE_BET_VALUE:
            if code in PREFLOP_ALLIN_CORE and stack_bb <= 15:
                return {"action": "all_in"}
            if risk <= 0.24:
                target = max(ctx["min_raise_to"], int(ctx["current_bet"] * (3.0 if ctx["is_heads_up"] else 3.25)))
                return _raise_to(ctx, target)
            return {"action": "call"} if risk <= 0.34 else {"action": "fold"}

        if (
            code in THREE_BET_BLUFF
            and ctx["is_heads_up"]
            and ctx["position"] in ("BTN", "BB")
            and risk <= 0.09
            and mix(ctx, "wheel_3bet", 0.08)
        ):
            return _raise_to(ctx, max(ctx["min_raise_to"], int(ctx["current_bet"] * 2.8)))

        if _cheap_preflop_continue(ctx, code, score):
            return {"action": "call"}
        if code in CONTINUE_VS_BIG_ACTION and risk <= 0.22:
            return {"action": "call"}
        return {"action": "fold"}

    if raises == 2:
        if code in PREFLOP_ALLIN_CORE and stack_bb <= 20:
            return {"action": "all_in"}
        if code in PREFLOP_ALLIN_CORE and risk <= 0.34:
            return _raise_to(ctx, max(ctx["min_raise_to"], int(ctx["current_bet"] * 2.15)))
        if code in CONTINUE_VS_BIG_ACTION and risk <= (0.16 if ctx["is_heads_up"] else 0.12):
            return {"action": "call"}
        return {"action": "fold"}

    if code in PREFLOP_ALLIN_CORE and _allow_preflop_allin(ctx, code):
        return {"action": "all_in"}
    if code in CONTINUE_VS_BIG_ACTION and risk <= 0.14 and price <= 0.24:
        return {"action": "call"}
    return {"action": "fold"}


# ---------------------------------------------------------------------------
# Postflop strategy
# ---------------------------------------------------------------------------

def _required_equity(ctx, danger):
    base = _pot_odds(ctx)
    margin = 0.10 if ctx["is_heads_up"] else 0.15
    margin += min(0.07, danger * 0.08)
    if ctx["active_opponents"] >= 3:
        margin += 0.04

    risk = _stack_risk(ctx)
    if risk > 0.40:
        margin += 0.20
    elif risk > 0.25:
        margin += 0.13
    elif risk > 0.15:
        margin += 0.06

    if ctx["amount_owed"] > ctx["pot"] * 0.75:
        margin += 0.06
    if not ctx["stats"]["hero_was_last_aggressor"] and ctx["stats"]["raises"] >= 2:
        margin += 0.10
    if not ctx["stats"]["hero_was_last_aggressor"] and ctx["stats"]["raises"] >= 3:
        margin += 0.06
    if ctx["street"] == "river":
        margin += 0.08
    return _clamp(base + margin, 0.16, 0.92)


def aggression_level(ctx):
    raises = ctx["stats"]["raises"]
    max_amount = ctx["stats"]["max_aggressive_amount"]
    pot = max(1, ctx["pot"])
    owed = ctx["amount_owed"]
    allin_seen = any(_action_name(item) == "all_in" for item in ctx["action_log"])

    if allin_seen or owed > pot * 1.05 or max_amount > pot * 1.25:
        return "allin_heavy"
    if raises >= 3 or owed > pot * 0.70 or max_amount > pot * 0.85:
        return "heavy"
    if raises >= 2:
        return "two_bet"
    if raises == 1 or owed > 0:
        return "single_bet"
    return "none"


def line_pressure(ctx, danger, made):
    if ctx["amount_owed"] <= 0:
        return 0.0

    street = ctx["street"]
    raises = ctx["stats"]["raises"]
    bet_frac = ctx["amount_owed"] / max(1, ctx["pot"])
    risk = _stack_risk(ctx)

    if street == "flop":
        penalty = 0.02
    elif street == "turn":
        penalty = 0.04
    elif street == "river":
        penalty = 0.06
    else:
        penalty = 0.02

    if raises >= 2:
        penalty += 0.05
    if raises >= 3:
        penalty += 0.09
    if bet_frac >= 0.75:
        penalty += 0.05
    if bet_frac >= 1.00:
        penalty += 0.08
    if risk > 0.25:
        penalty += 0.04
    if risk > 0.40:
        penalty += 0.08
    if danger > 0.55:
        penalty += 0.03
    if street == "river":
        penalty += 0.03

    if made in ("straight", "flush", "full", "quads"):
        penalty *= 0.45
    elif made in ("trips", "two_pair"):
        penalty *= 0.65
    elif made in ("top_pair", "over_pair"):
        penalty *= 0.90

    return _clamp(penalty, 0.0, 0.25)


def range_adjusted_equity(equity, ctx, danger, made):
    penalty = line_pressure(ctx, danger, made)
    return _clamp(equity - penalty, 0.0, 1.0)


def river_required_equity(ctx, danger, made):
    owed = min(ctx["amount_owed"], ctx["your_stack"])
    pot = max(1, ctx["pot"])
    pot_price = owed / max(1, pot + owed)
    bet_frac = owed / pot
    required = pot_price + 0.10

    if bet_frac <= 0.35:
        required = min(required, 0.48)
    if bet_frac >= 0.75:
        required += 0.10
    if bet_frac >= 1.00:
        required += 0.16
    if danger > 0.55:
        required += 0.04
    if made in ("high", "board_pair", "pair"):
        required += 0.05
        if ctx["street"] == "river" and made in ("high", "board_pair") and bet_frac <= 0.33:
            required = max(required, 0.52)
    elif made in ("top_pair", "over_pair"):
        required += 0.02
    elif made in ("two_pair", "trips", "straight", "flush", "full", "quads"):
        required -= 0.04

    return _clamp(required, 0.25, 0.90)


def _value_bet_size(bucket, danger, multiway):
    if bucket == "monster":
        return 0.62 if danger > 0.45 else 0.55
    if bucket == "strong":
        return 0.50 if danger > 0.45 else 0.43
    if multiway:
        return 0.36
    return 0.32


def _has_high_card_pressure(hole):
    ranks = [_rank(c) for c in hole]
    high_cards = sum(1 for r in ranks if r in ("A", "K", "Q", "J"))
    return "A" in ranks or high_cards >= 2


def likely_preflop_aggressor(ctx):
    if ctx["street"] == "preflop":
        return False
    if ctx["stats"]["hero_was_last_aggressor"]:
        return True
    if ctx["is_heads_up"] and ctx["position"] == "BTN" and ctx["stats"]["raises"] >= 1:
        return True
    return False


def _small_cbet(ctx, hole, board, equity, bucket, danger, multiway, rng):
    if ctx["street"] != "flop":
        return None
    if not likely_preflop_aggressor(ctx) or ctx["stats"]["raises"] <= 0:
        return None
    if ctx["your_stack"] < 2500:
        return None

    draw = draw_potential(hole, board)
    dry = danger <= 0.42
    has_pressure = _has_high_card_pressure(hole) or draw >= 0.10

    if multiway:
        if equity >= 0.64 or bucket in ("strong", "monster"):
            return _bet_pot_fraction(ctx, 0.36)
        return None

    if bucket in ("strong", "monster"):
        return _bet_pot_fraction(ctx, 0.42 if dry else 0.48)
    if bucket == "medium" and dry:
        return _bet_pot_fraction(ctx, 0.30)
    cbet_freq = 0.20 if ctx["stack_bb"] <= 35 else 0.38
    if dry and has_pressure and equity >= 0.42 and mix(ctx, "dry_cbet", cbet_freq):
        return _bet_pot_fraction(ctx, 0.27)
    return None


def postflop_decision(ctx, rng, deadline):
    hole = ctx["your_cards"]
    board = ctx["community_cards"]
    opponents = ctx["active_opponents"]
    danger = board_danger(board)
    equity = estimate_equity(hole, board, opponents, ctx["street"], deadline)
    draw = draw_potential(hole, board)
    equity += draw * 0.20
    equity = _clamp(equity, 0.0, 1.0)
    bucket = equity_bucket(equity)
    made = made_strength(hole, board)
    hero_made = hero_made_class(hole, board)
    effective_made = "high" if hero_made == "board_pair" else hero_made
    if hero_made == "two_pair" and made == "two_pair" and board_paired(board):
        effective_made = "pair"
    adjusted_equity = range_adjusted_equity(equity, ctx, danger, effective_made)
    risk = _stack_risk(ctx)
    multiway = not ctx["is_heads_up"] or opponents >= 2
    spr = ctx["your_stack"] / max(1, ctx["pot"])
    bet_frac = ctx["amount_owed"] / max(1, ctx["pot"])
    strong_draw = draw >= 0.12
    preserve = ctx["stack_bb"] <= 35

    if time.time() > deadline:
        return _fallback_action(ctx)

    if ctx["stack_bb"] <= 25 and spr <= 1.5:
        if ctx["can_check"]:
            if bucket in ("monster", "strong") and effective_made not in ("pair", "top_pair", "over_pair", "high"):
                return _bet_pot_fraction(ctx, 0.42 if danger < 0.55 else 0.35)
            return {"action": "check"}

        if risk > 0.40 and adjusted_equity < 0.80:
            return {"action": "fold"}
        if hero_made in ("two_pair", "trips", "straight", "flush", "full", "quads") or adjusted_equity >= 0.76:
            return {"action": "call"}
        if hero_made in ("top_pair", "over_pair") and adjusted_equity >= 0.66 and risk <= 0.22:
            return {"action": "call"}
        if effective_made == "pair" and adjusted_equity >= 0.68 and risk <= 0.18:
            return {"action": "call"}
        if bucket == "medium" and adjusted_equity >= 0.68 and risk <= 0.25:
            return {"action": "call"}
        return {"action": "fold"}

    if ctx["can_check"]:
        if ctx["your_stack"] < 2500:
            if bucket == "monster":
                return _bet_pot_fraction(ctx, 0.45)
            if bucket == "strong" and hero_made in ("two_pair", "trips", "straight", "flush", "full", "quads"):
                return _bet_pot_fraction(ctx, 0.35)
            return {"action": "check"}

        cbet = _small_cbet(ctx, hole, board, equity, bucket, danger, multiway, rng)
        if cbet is not None:
            return cbet

        if effective_made in ("pair", "high"):
            semi_bluff = strong_draw and ctx["is_heads_up"] and danger < 0.50
            if semi_bluff and bucket == "marginal" and mix(ctx, "pair_semi", 0.05):
                return _bet_pot_fraction(ctx, 0.25)
            return {"action": "check"}

        if bucket == "monster":
            return _bet_pot_fraction(ctx, _value_bet_size(bucket, danger, multiway))

        if bucket == "strong":
            if multiway and danger > 0.65 and equity < 0.82:
                return {"action": "check"}
            return _bet_pot_fraction(ctx, _value_bet_size(bucket, danger, multiway))

        if bucket == "medium":
            return {"action": "check"}

        semi_bluff = strong_draw and ctx["is_heads_up"] and danger < 0.55
        if semi_bluff and bucket == "marginal" and mix(ctx, "late_semi", 0.02 if preserve else 0.06):
            return _bet_pot_fraction(ctx, 0.28)
        return {"action": "check"}

    if ctx["amount_owed"] <= 0:
        return {"action": "check"}

    if ctx["your_stack"] < 2500:
        if bet_frac >= 0.75 or risk > 0.30:
            if adjusted_equity < 0.80:
                return {"action": "fold"}
            return {"action": "call"}
        if spr <= 1.5:
            if hero_made in ("two_pair", "trips", "straight", "flush", "full", "quads") or adjusted_equity >= 0.76:
                return {"action": "call"}
            if hero_made in ("top_pair", "over_pair") and adjusted_equity >= 0.66 and risk <= 0.22:
                return {"action": "call"}
            return {"action": "fold"}
        if bet_frac <= 0.33 and risk <= 0.12:
            if hero_made in ("top_pair", "over_pair", "two_pair", "trips", "straight", "flush", "full", "quads"):
                return {"action": "call"}
            if hero_made == "pair" and adjusted_equity >= 0.55:
                return {"action": "call"}
            if strong_draw and adjusted_equity >= 0.48:
                return {"action": "call"}
            return {"action": "fold"}

    if ctx["amount_owed"] > ctx["your_stack"] * 0.40 and adjusted_equity < 0.88:
        return {"action": "fold"}
    if ctx["amount_owed"] > ctx["your_stack"] * 0.25 and adjusted_equity < 0.78:
        return {"action": "fold"}
    if risk > 0.40 and adjusted_equity < 0.88:
        return {"action": "fold"}
    if risk > 0.25 and adjusted_equity < 0.78:
        return {"action": "fold"}
    if effective_made in ("pair", "top_pair", "over_pair", "high") and ctx["street"] in ("turn", "river") and risk > 0.14 and adjusted_equity < 0.88:
        return {"action": "fold"}
    if ctx["street"] == "river" and effective_made in ("pair", "top_pair", "over_pair", "high") and risk > 0.10 and adjusted_equity < 0.88:
        return {"action": "fold"}
    if (
        not ctx["stats"]["hero_was_last_aggressor"]
        and ctx["stats"]["raises"] >= 3
        and effective_made in ("pair", "top_pair", "over_pair", "high")
        and adjusted_equity < 0.90
    ):
        return {"action": "fold"}

    if ctx["street"] == "river":
        required = river_required_equity(ctx, danger, effective_made)
        if (
            effective_made in ("straight", "flush", "full", "quads")
            and adjusted_equity >= 0.90
            and risk <= 0.18
        ):
            return _bet_pot_fraction(ctx, 0.42)
        return {"action": "call"} if adjusted_equity >= required else {"action": "fold"}

    required = _required_equity(ctx, danger)
    if bucket == "monster":
        if (
            adjusted_equity >= 0.90
            and risk <= 0.18
            and ctx["active_opponents"] <= 2
            and danger < 0.70
            and ctx["your_stack"] >= 2500
        ):
            return _bet_pot_fraction(ctx, 0.46)
        return {"action": "call"} if adjusted_equity >= required - 0.10 else {"action": "fold"}

    if bucket == "strong":
        if adjusted_equity >= required:
            return {"action": "call"}
        return {"action": "fold"}

    if bucket == "medium":
        if risk <= 0.12 and ctx["amount_owed"] <= ctx["pot"] * 0.35 and adjusted_equity >= required + 0.02:
            return {"action": "call"}
        return {"action": "fold"}

    if bucket == "marginal":
        if risk <= 0.06 and ctx["amount_owed"] <= ctx["pot"] * 0.18 and adjusted_equity >= required + 0.04:
            return {"action": "call"}
        return {"action": "fold"}

    return {"action": "fold"}


# ---------------------------------------------------------------------------
# Entry point
# ---------------------------------------------------------------------------

def decide(game_state: dict) -> dict:
    started = time.time()
    try:
        ctx = build_context(game_state)
        deadline = started + DECISION_BUDGET
        rng = random.Random(_stable_seed(ctx))
        fallback = _fallback_action(ctx)

        if time.time() > deadline:
            return fallback

        if ctx["street"] == "preflop":
            action = preflop_decision(ctx, rng)
        else:
            action = postflop_decision(ctx, rng, deadline)

        if time.time() > deadline:
            return fallback
        return sanitize_action(action, ctx)
    except Exception:
        try:
            ctx = build_context(game_state)
            return _fallback_action(ctx)
        except Exception:
            return {"action": "fold"}
