"""
Experimental local demo with one human player.

This file is intentionally separate from the official demo.py so the copied
engine can prove that a browser-submitted action can drive one seat.
"""

import atexit
import os
import random
import sys
import threading
import time
import uuid
from pathlib import Path

from flask import Flask, jsonify, render_template_string, request

BASE_DIR = Path(__file__).resolve().parent
os.chdir(BASE_DIR)
sys.path.insert(0, str(BASE_DIR))

from engine.game import PokerEngine, STARTING_STACK
from sandbox.match import BotProcess, MATCH_LOG_MAX_ENTRIES


HUMAN_ID = "You"
BOT_PATHS = {
    HUMAN_ID: None,
    "The Shark": "bots/shark/bot.py",
    "The Mathematician": "bots/mathematician/bot.py",
    "Template Bot": "bots/template/bot.py",
    "Testing Bot": "bots/mybot/bot.py",
}

app = Flask(__name__)
lock = threading.RLock()

bot_procs = {
    bot_id: BotProcess(bot_id, str(BASE_DIR / path))
    for bot_id, path in BOT_PATHS.items()
    if path is not None
}
for proc in bot_procs.values():
    proc.warmup()


def _cleanup():
    for proc in bot_procs.values():
        proc.stop()


atexit.register(_cleanup)


game = {
    "engine": None,
    "state": None,
    "active_ids": [],
    "stacks": {bot_id: STARTING_STACK for bot_id in BOT_PATHS},
    "dealer": 0,
    "hand_num": 0,
    "hand_result": None,
    "match_log": [],
    "messages": [],
}


def _log(message, kind="info"):
    game["messages"].append({
        "t": round(time.time(), 3),
        "message": message,
        "kind": kind,
    })
    game["messages"] = game["messages"][-80:]


def _alive_ids():
    alive = [bot_id for bot_id in BOT_PATHS if game["stacks"].get(bot_id, 0) > 0]
    return alive if len(alive) >= 2 else list(BOT_PATHS)


def _inject_match_log(state):
    if state and state.get("type") == "action_request":
        state["match_action_log"] = game["match_log"][-MATCH_LOG_MAX_ENTRIES:]
    return state


def _start_hand():
    active_ids = _alive_ids()
    game["active_ids"] = active_ids
    game["hand_result"] = None

    hand_id = "human_" + uuid.uuid4().hex[:8] + "_h" + str(game["hand_num"]).zfill(4)
    engine = PokerEngine(
        hand_id=hand_id,
        bot_ids=active_ids,
        dealer_seat=game["dealer"] % len(active_ids),
        starting_stacks={bot_id: game["stacks"][bot_id] for bot_id in active_ids},
        seed=random.randint(1, 2_000_000_000),
    )
    game["engine"] = engine
    game["state"] = _inject_match_log(engine.start_hand())
    _log("Hand " + str(game["hand_num"] + 1) + " started", "info")
    _advance_until_human_or_done()


def _finish_hand(result):
    game["hand_result"] = result
    for bot_id, stack in result.get("final_stacks", {}).items():
        game["stacks"][bot_id] = stack
    game["dealer"] += 1
    game["hand_num"] += 1

    winners = ", ".join(
        w.get("bot_id", "?") + " +" + str(w.get("amount", 0))
        for w in result.get("winners", [])
    )
    _log("Hand complete: " + (winners or "no winner"), "win")


def _advance_until_human_or_done():
    state = game["state"]
    while state and state.get("type") == "action_request":
        seat = state["seat_to_act"]
        actor = game["active_ids"][seat]

        if actor == HUMAN_ID:
            game["state"] = state
            _log("Waiting for your action", "human")
            return

        proc = bot_procs.get(actor)
        action = proc.act(state) if proc is not None else {"action": "fold"}
        game["match_log"].append({
            "hand_num": game["hand_num"],
            "seat": seat,
            "bot_id": actor,
            "action": action.get("action"),
            "amount": action.get("amount"),
        })
        game["match_log"] = game["match_log"][-MATCH_LOG_MAX_ENTRIES:]

        amount = action.get("amount")
        suffix = "" if amount in (None, 0) else " " + str(amount)
        _log(actor + ": " + str(action.get("action", "fold")) + suffix, "bot")

        state = _inject_match_log(game["engine"].apply_action(seat, action))
        game["state"] = state

    if state and state.get("type") == "hand_complete":
        _finish_hand(state)


def _public_payload():
    state = game["state"] or {}
    waiting = (
        state.get("type") == "action_request"
        and game["active_ids"][state.get("seat_to_act", -1)] == HUMAN_ID
    )

    return {
        "waiting_for_human": waiting,
        "hand_num": game["hand_num"],
        "active_ids": game["active_ids"],
        "stacks": game["stacks"],
        "state": state if waiting else None,
        "hand_result": game["hand_result"],
        "messages": game["messages"],
        "bot_errors": {bot_id: proc.errors[-5:] for bot_id, proc in bot_procs.items()},
    }


def _coerce_action(payload):
    action = str(payload.get("action", "fold")).lower().strip()
    if action not in {"fold", "check", "call", "raise", "all_in"}:
        action = "fold"

    result = {"action": action}
    if action == "raise":
        state = game["state"] or {}
        raw_amount = payload.get("amount", state.get("min_raise_to", 0))
        try:
            result["amount"] = int(raw_amount)
        except (TypeError, ValueError):
            result["amount"] = int(state.get("min_raise_to", 0))
    return result


PAGE = r"""
<!doctype html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>Fullhouse Human Demo</title>
<style>
:root {
  color-scheme: dark;
  --felt: #116149;
  --felt-dark: #083529;
  --ink: #f5f2e8;
  --muted: #9db7ad;
  --line: rgba(255,255,255,.16);
  --gold: #f0c65a;
  --red: #d95b59;
  --blue: #6aa5ff;
}
* { box-sizing: border-box; }
html {
  height: 100%;
  overflow: hidden;
}
body {
  margin: 0;
  background: #111611;
  color: var(--ink);
  font-family: Arial, Helvetica, sans-serif;
  height: 100%;
  min-height: 100%;
  overflow: hidden;
}
.table {
  height: 100dvh;
  max-height: 100dvh;
  min-height: 0;
  display: grid;
  grid-template-columns: minmax(0, 1fr) clamp(300px, 28vw, 520px);
  gap: 0;
  overflow: hidden;
}
.felt {
  background:
    radial-gradient(circle at 50% 42%, rgba(255,255,255,.08), transparent 28%),
    linear-gradient(150deg, var(--felt), var(--felt-dark));
  padding: 24px;
  display: grid;
  grid-template-rows: auto auto 1fr;
  gap: 18px;
  height: 100dvh;
  max-height: 100dvh;
  min-height: 0;
  overflow: hidden;
  position: sticky;
  top: 0;
  align-self: start;
}
.topbar, .panel {
  border: 1px solid var(--line);
  background: rgba(0,0,0,.22);
  border-radius: 8px;
}
.topbar {
  display: flex;
  justify-content: space-between;
  gap: 16px;
  padding: 14px 16px;
}
.brand { font-weight: 700; letter-spacing: .08em; text-transform: uppercase; }
.metric { color: var(--muted); font-size: 13px; }
.center {
  display: grid;
  align-content: start;
  justify-items: center;
  gap: 16px;
  padding-top: 18px;
}
.board, .hand {
  display: flex;
  gap: 10px;
  flex-wrap: wrap;
  justify-content: center;
}
.card {
  width: clamp(42px, 4vw, 64px);
  height: clamp(58px, 5.5vw, 88px);
  border-radius: 7px;
  background: #fffaf0;
  color: #171717;
  display: flex;
  flex-direction: column;
  align-items: center;
  justify-content: center;
  gap: 2px;
  font-weight: 800;
  box-shadow: 0 8px 22px rgba(0,0,0,.25);
}
.card.red { color: #b82828; }
.rank {
  font-size: clamp(16px, 1.45vw, 23px);
  line-height: 1;
}
.suit {
  font-size: clamp(18px, 1.8vw, 28px);
  line-height: 1;
}
.empty {
  display: grid;
  place-items: center;
  font-size: clamp(16px, 1.5vw, 23px);
  border: 1px dashed rgba(255,255,255,.25);
  background: rgba(0,0,0,.14);
  color: rgba(255,255,255,.38);
}
.pot { font-size: 44px; font-weight: 800; }
.players {
  display: grid;
  grid-template-columns: repeat(4, minmax(120px, 1fr));
  gap: 10px;
}
.seat {
  padding: 12px;
  border: 1px solid var(--line);
  background: rgba(0,0,0,.24);
  border-radius: 8px;
}
.seat.active { outline: 2px solid var(--gold); }
.seat.you { background: rgba(240,198,90,.12); }
.name { font-weight: 700; white-space: nowrap; overflow: hidden; text-overflow: ellipsis; }
.stack { margin-top: 6px; color: var(--muted); }
.side {
  padding: 20px;
  background: #171a18;
  display: grid;
  grid-template-rows: auto auto auto minmax(0, 1fr);
  gap: 14px;
  border-left: 1px solid var(--line);
  height: 100dvh;
  max-height: 100dvh;
  min-height: 0;
  overflow: hidden;
}
.panel {
  padding: 14px;
  min-height: 0;
}
.panel h2 {
  margin: 0 0 12px;
  font-size: 13px;
  letter-spacing: .08em;
  text-transform: uppercase;
  color: var(--muted);
}
.actions {
  display: grid;
  grid-template-columns: repeat(2, minmax(0, 1fr));
  gap: 8px;
}
button, input {
  min-height: 42px;
  border-radius: 7px;
  border: 1px solid var(--line);
  background: #242925;
  color: var(--ink);
  font: inherit;
}
button {
  cursor: pointer;
  font-weight: 700;
}
button:hover { border-color: rgba(255,255,255,.38); }
button:disabled {
  opacity: .4;
  cursor: default;
}
.primary { background: var(--blue); color: #06111f; }
.danger { background: var(--red); color: #210808; }
.gold { background: var(--gold); color: #1e1702; }
input {
  width: 100%;
  padding: 0 10px;
}
.facts {
  display: grid;
  grid-template-columns: repeat(2, 1fr);
  gap: 8px;
}
.fact {
  padding: 10px;
  border: 1px solid var(--line);
  border-radius: 7px;
  background: rgba(255,255,255,.04);
}
.fact span { display: block; color: var(--muted); font-size: 12px; margin-bottom: 4px; }
.log {
  overflow-y: auto;
  display: flex;
  flex-direction: column;
  gap: 6px;
  min-height: 0;
}
.line {
  color: var(--muted);
  font-size: 13px;
  border-bottom: 1px solid rgba(255,255,255,.08);
  padding-bottom: 6px;
}
.line.human { color: var(--gold); }
.line.win { color: #65e6a6; }
.line.bot { color: #a9c8ff; }
@media (max-width: 620px) {
  .felt {
    padding: 12px;
    gap: 10px;
  }
  .side {
    padding: 12px;
    gap: 10px;
  }
  .topbar {
    padding: 10px;
  }
  .center {
    gap: 10px;
    padding-top: 8px;
  }
  .pot {
    font-size: 34px;
  }
  .players {
    grid-template-columns: 1fr;
    gap: 6px;
  }
  .seat {
    padding: 8px;
  }
  .actions {
    grid-template-columns: 1fr;
  }
}
</style>
</head>
<body>
<main class="table">
  <section class="felt">
    <div class="topbar">
      <div class="brand">Fullhouse Human Demo</div>
      <div class="metric" id="status">Loading</div>
    </div>
    <div class="center">
      <div class="metric">Pot</div>
      <div class="pot" id="pot">0</div>
      <div class="board" id="board"></div>
      <div class="metric">Your Hand</div>
      <div class="hand" id="hand"></div>
    </div>
    <div class="players" id="players"></div>
  </section>
  <aside class="side">
    <div class="panel">
      <h2>Action</h2>
      <div class="facts">
        <div class="fact"><span>Street</span><b id="street">-</b></div>
        <div class="fact"><span>To Call</span><b id="owed">0</b></div>
        <div class="fact"><span>Min Raise</span><b id="minraise">0</b></div>
        <div class="fact"><span>Your Stack</span><b id="stack">0</b></div>
      </div>
    </div>
    <div class="panel">
      <h2>Controls</h2>
      <div class="actions">
        <button class="danger" data-action="fold">Fold</button>
        <button data-action="check">Check</button>
        <button class="primary" data-action="call">Call</button>
        <button class="gold" data-action="all_in">All In</button>
      </div>
      <div style="height:8px"></div>
      <input id="raiseAmount" type="number" min="0" step="50">
      <div style="height:8px"></div>
      <button class="gold" id="raiseBtn">Raise</button>
      <div style="height:8px"></div>
      <button id="newHandBtn">New Hand</button>
    </div>
    <div class="panel">
      <h2>Result</h2>
      <div id="result" class="metric">-</div>
    </div>
    <div class="panel log" id="log"></div>
  </aside>
</main>
<script>
let latest = null;

function cardClass(card) {
  return card.endsWith("h") || card.endsWith("d") ? "card red" : "card";
}

function cardParts(card) {
  const rankMap = { T: "10" };
  const suitMap = { c: "♣", h: "♥", s: "♠", d: "♦" };
  const rank = rankMap[card[0]] || card[0];
  const suit = suitMap[card.slice(-1)] || card.slice(-1);
  return { rank, suit };
}

function renderCards(el, cards, slots) {
  el.innerHTML = "";
  const shown = cards || [];
  for (let i = 0; i < slots; i++) {
    const card = shown[i];
    const node = document.createElement("div");
    node.className = card ? cardClass(card) : "card empty";
    if (card) {
      const { rank, suit } = cardParts(card);
      node.innerHTML = `<span class="rank">${rank}</span><span class="suit">${suit}</span>`;
      node.title = card;
    } else {
      node.textContent = "--";
    }
    el.appendChild(node);
  }
}

function render(data) {
  latest = data;
  const state = data.state || {};
  const result = data.hand_result || {};
  const waiting = data.waiting_for_human;
  const boardCards = waiting ? state.community_cards : (result.community_cards || []);
  const pot = waiting ? state.pot : (result.pot || 0);
  const activeSeat = waiting ? state.seat_to_act : -1;

  document.getElementById("status").textContent = waiting ? "Your turn" : (result.type ? "Hand complete" : "Running");
  document.getElementById("pot").textContent = pot;
  document.getElementById("street").textContent = waiting ? state.street : (result.street || "-");
  document.getElementById("owed").textContent = waiting ? state.amount_owed : 0;
  document.getElementById("minraise").textContent = waiting ? state.min_raise_to : 0;
  document.getElementById("stack").textContent = waiting ? state.your_stack : (data.stacks.You || 0);
  document.getElementById("raiseAmount").value = waiting ? state.min_raise_to : "";

  renderCards(document.getElementById("board"), boardCards, 5);
  renderCards(document.getElementById("hand"), waiting ? state.your_cards : [], 2);

  const players = document.getElementById("players");
  players.innerHTML = "";
  data.active_ids.forEach((id, index) => {
    const seat = document.createElement("div");
    seat.className = "seat" + (id === "You" ? " you" : "") + (index === activeSeat ? " active" : "");
    seat.innerHTML = `<div class="name">${id}</div><div class="stack">${data.stacks[id] ?? 0}</div>`;
    players.appendChild(seat);
  });

  document.querySelectorAll("button[data-action], #raiseBtn").forEach(btn => {
    btn.disabled = !waiting;
  });
  document.getElementById("newHandBtn").disabled = !result.type;

  const winners = (result.winners || []).map(w => `${w.bot_id} +${w.amount}`).join("<br>");
  document.getElementById("result").innerHTML = winners || "-";

  const log = document.getElementById("log");
  log.innerHTML = "";
  data.messages.slice().reverse().forEach(item => {
    const line = document.createElement("div");
    line.className = "line " + item.kind;
    line.textContent = item.message;
    log.appendChild(line);
  });
}

async function refresh() {
  const res = await fetch("/state");
  render(await res.json());
}

async function submitAction(action, amount) {
  await fetch("/action", {
    method: "POST",
    headers: {"Content-Type": "application/json"},
    body: JSON.stringify({action, amount})
  });
  await refresh();
}

document.querySelectorAll("button[data-action]").forEach(btn => {
  btn.addEventListener("click", () => submitAction(btn.dataset.action));
});
document.getElementById("raiseBtn").addEventListener("click", () => {
  submitAction("raise", document.getElementById("raiseAmount").value);
});
document.getElementById("newHandBtn").addEventListener("click", async () => {
  await fetch("/new-hand", {method: "POST"});
  await refresh();
});

refresh();
setInterval(refresh, 1000);
</script>
</body>
</html>
"""


@app.route("/")
def index():
    return render_template_string(PAGE)


@app.route("/state")
def state():
    with lock:
        return jsonify(_public_payload())


@app.route("/action", methods=["POST"])
def action():
    payload = request.get_json(silent=True) or {}
    with lock:
        state = game["state"] or {}
        if state.get("type") != "action_request":
            return jsonify({"ok": False, "error": "no_action_pending"}), 409

        seat = state["seat_to_act"]
        actor = game["active_ids"][seat]
        if actor != HUMAN_ID:
            return jsonify({"ok": False, "error": "not_human_turn"}), 409

        human_action = _coerce_action(payload)
        amount = human_action.get("amount")
        suffix = "" if amount in (None, 0) else " " + str(amount)
        _log(HUMAN_ID + ": " + human_action["action"] + suffix, "human")
        game["match_log"].append({
            "hand_num": game["hand_num"],
            "seat": seat,
            "bot_id": HUMAN_ID,
            "action": human_action.get("action"),
            "amount": human_action.get("amount"),
        })
        game["match_log"] = game["match_log"][-MATCH_LOG_MAX_ENTRIES:]
        game["state"] = _inject_match_log(game["engine"].apply_action(seat, human_action))
        _advance_until_human_or_done()
        return jsonify(_public_payload())


@app.route("/new-hand", methods=["POST"])
def new_hand():
    with lock:
        _start_hand()
        return jsonify(_public_payload())


with lock:
    _start_hand()


if __name__ == "__main__":
    port = int(os.environ.get("HUMAN_DEMO_PORT", "5001"))
    print("\n" + "=" * 52)
    print("  FULLHOUSE HUMAN DEMO")
    print("=" * 52)
    print("  Open: http://127.0.0.1:" + str(port))
    print("  Seat: " + HUMAN_ID)
    print("=" * 52 + "\n")
    app.run(debug=False, threaded=True, port=port)
