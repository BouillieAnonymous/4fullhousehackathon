/**
 * Convert Pav's PokerCoaching "Implementable GTO" ranges to MyBot 6.0 format.
 *
 * Source: https://github.com/Pav1602/fullhouse-engine/blob/main/bots/skantbot7.13/bot.py
 * Data: PokerCoaching GTO charts, 100bb cash, no rake
 *
 * Usage: node tools/convert_pav_gto.js
 * Output: tools/gto_charts_pav.py (bot-ready chart dicts)
 */

const fs = require('fs');
const path = require('path');

// ═══════════════════════════════════════════════════════════════
// Range String Parser
// ═══════════════════════════════════════════════════════════════

const RANKS = 'AKQJT98765432';
const RANK_IDX = {};
for (let i = 0; i < RANKS.length; i++) RANK_IDX[RANKS[i]] = i;

function expandRange(rangeStr, freq = 1.0) {
  const result = {};
  const parts = rangeStr.replace(/\s/g, '').split(',').filter(Boolean);

  for (const part of parts) {
    try {
      parsePart(part, freq, result);
    } catch (e) {
      console.warn(`  Warning: skipping "${part}" — ${e.message}`);
    }
  }
  return result;
}

function parsePart(part, freq, result) {
  // "22-99" pair range
  if (/^[2-9AKQJT]{2}-[2-9AKQJT]{2}$/.test(part) && !part.includes('s') && !part.includes('o')) {
    const [lo, hi] = part.split('-');
    const loIdx = RANK_IDX[lo[0]], hiIdx = RANK_IDX[hi[0]];
    for (let i = 0; i < RANKS.length; i++) {
      if (RANK_IDX[RANKS[i]] >= hiIdx && RANK_IDX[RANKS[i]] <= loIdx) {
        result[RANKS[i] + RANKS[i]] = freq;
      }
    }
    return;
  }

  // "A2s-AJs" suited range
  if (/^[AKQJT98765432][2-9AKQJT]s-[AKQJT98765432][2-9AKQJT]s$/.test(part)) {
    const [lo, hi] = part.split('-');
    const hiCard = lo[0];  // Same high card
    const loIdx2 = RANK_IDX[lo[1]], hiIdx2 = RANK_IDX[hi[1]];
    for (let i = 0; i < RANKS.length; i++) {
      if (RANK_IDX[RANKS[i]] >= hiIdx2 && RANK_IDX[RANKS[i]] <= loIdx2 && RANKS[i] !== hiCard) {
        result[hiCard + RANKS[i] + 's'] = freq;
      }
    }
    return;
  }

  // "A2o-ATo" offsuit range
  if (/^[AKQJT98765432][2-9AKQJT]o-[AKQJT98765432][2-9AKQJT]o$/.test(part)) {
    const [lo, hi] = part.split('-');
    const hiCard = lo[0];
    const loIdx2 = RANK_IDX[lo[1]], hiIdx2 = RANK_IDX[hi[1]];
    for (let i = 0; i < RANKS.length; i++) {
      if (RANK_IDX[RANKS[i]] >= hiIdx2 && RANK_IDX[RANKS[i]] <= loIdx2 && RANKS[i] !== hiCard) {
        result[hiCard + RANKS[i] + 'o'] = freq;
      }
    }
    return;
  }

  // "66+" pair plus
  if (/^[2-9AKQJT]{2}\+$/.test(part)) {
    const base = part.replace('+', '');
    const baseIdx = RANK_IDX[base[0]];
    for (let i = 0; i < RANKS.length; i++) {
      if (RANK_IDX[RANKS[i]] <= baseIdx) {
        result[RANKS[i] + RANKS[i]] = freq;
      }
    }
    return;
  }

  // "A3s+" suited plus
  if (/^[AKQJT98765432][2-9AKQJT]s\+$/.test(part)) {
    const base = part.replace('s+', '');
    const hi = base[0], lo = base[1];
    const hiIdx = RANK_IDX[hi], loIdx = RANK_IDX[lo];
    for (let i = 0; i < RANKS.length; i++) {
      const idx = RANK_IDX[RANKS[i]];
      // Kicker must be: strictly lower rank than hi (idx > hiIdx)
      // AND at most the given kicker (idx <= loIdx)
      if (idx > hiIdx && idx <= loIdx && RANKS[i] !== hi) {
        result[hi + RANKS[i] + 's'] = freq;
      }
    }
    return;
  }

  // "ATo+" offsuit plus
  if (/^[AKQJT98765432][2-9AKQJT]o\+$/.test(part)) {
    const base = part.replace('o+', '');
    const hi = base[0], lo = base[1];
    const hiIdx = RANK_IDX[hi], loIdx = RANK_IDX[lo];
    for (let i = 0; i < RANKS.length; i++) {
      const idx = RANK_IDX[RANKS[i]];
      if (idx > hiIdx && idx <= loIdx && RANKS[i] !== hi) {
        result[hi + RANKS[i] + 'o'] = freq;
      }
    }
    return;
  }

  // Single hand: "AA", "AKs", "T9o", etc.
  if (/^[AKQJT98765432]{2}[so]?$/.test(part)) {
    result[part] = freq;
    return;
  }

  // Unknown — skip silently
}

// ═══════════════════════════════════════════════════════════════
// Pav's GTO Range Definitions (from skantbot7.13)
// Source: PokerCoaching "Implementable GTO", 100bb cash, no rake
// ═══════════════════════════════════════════════════════════════

const RFI_STRINGS = {
  LJ:  "66+,A3s+,K8s+,Q9s+,J9s+,T9s,ATo+,KJo+,QJo",
  HJ:  "55+,A2s+,K6s+,Q9s+,J9s+,T9s,98s,87s,76s,ATo+,KTo+,QTo+",
  CO:  "33+,A2s+,K3s+,Q6s+,J8s+,T7s+,97s+,87s,76s,A8o+,KTo+,QTo+,JTo",
  BTN: "22+,A2s+,K2s+,Q3s+,J4s+,T6s+,96s+,85s+,75s+,64s+,53s+,A4o+,K8o+,Q9o+,J9o+,T8o+,98o",
  SB:  "22+,A2s+,K2s+,Q4s+,J6s+,T7s+,96s+,85s+,75s+,64s+,54s,A2o+,K7o+,Q8o+,J8o+,T8o+,98o",
};

const THREEBET_STRINGS = {
  "HJ,LJ":   "TT+,AKs,AQs,AJs,A5s,KQs,KJs,KTs,AKo,AQo",
  "CO,LJ":   "TT+,AKs,AQs,AJs,A5s,A4s,KQs,KJs,KTs,AKo,AQo",
  "CO,HJ":   "TT+,AKs,AQs,AJs,A5s,A4s,KQs,KJs,KTs,AKo,AQo,AJo",
  "BTN,LJ":  "JJ+,AKs,AQs,AJs,A5s,A4s,KQs,AKo,AQo",
  "BTN,HJ":  "QQ+,AKs,AQs,AJs,A5s,A4s,KQs,KJs,AKo,AQo",
  "BTN,CO":  "TT+,AKs,AQs,AJs,A5s,A4s,KQs,KJs,AKo,AQo,AJo",
  "SB,LJ":   "TT+,AKs,AQs,AJs,A5s,KQs,AKo,AQo",
  "SB,HJ":   "TT+,AKs,AQs,AJs,A5s,A4s,KQs,AKo,AQo,AJo",
  "SB,CO":   "99+,AKs,AQs,AJs,ATs,A5s,A4s,KQs,KJs,AKo,AQo,AJo",
  "SB,BTN":  "88+,A9s+,A5s,A4s,KTs+,QTs+,JTs,AKo,AQo,AJo,KQo",
  "BB,LJ":   "QQ+,AKs,A5s,AKo,AQs",
  "BB,HJ":   "JJ+,AKs,AQs,A5s,A4s,KQs,AKo,AQo",
  "BB,CO":   "TT+,AKs,AQs,AJs,A5s,A4s,KQs,AKo,AQo",
  "BB,BTN":  "99+,AKs,AQs,AJs,ATs,A5s,A4s,A3s,KQs,KJs,AKo,AQo,AJo,KQo",
  "BB,SB":   "88+,A9s+,A5s,A4s,KTs+,QTs+,JTs,AKo,AQo,AJo,KQo",
};

const CALL_VS_OPEN_STRINGS = {
  "BTN,LJ":  "TT,99,88,77,76s,65s,54s,JTs,T9s,98s,QJs,KJs,KTs,ATs,QTs",
  "BTN,HJ":  "JJ-77,T9s,98s,87s,76s,JTs,QJs,KJs,KTs,ATs",
  "BTN,CO":  "99-66,T9s,98s,87s,76s,JTs,QJs,KTs",
  "BB,LJ":   "22-JJ,A2s-AJs,K9s-KQs,Q9s+,J9s+,T9s,98s,87s,76s,65s,ATo+,KTo+,QTo+,JTo",
  "BB,HJ":   "22-TT,A2s-AJs,K8s-KJs,Q8s+,J8s+,T8s,97s+,86s+,75s+,65s,54s,A9o+,KTo+,QTo+,JTo",
  "BB,CO":   "22-99,A2s-ATs,K6s-KJs,Q6s+,J7s+,T7s+,96s+,85s+,75s+,65s,54s,43s,A7o+,K9o+,Q9o+,J9o+,T9o",
  "BB,BTN":  "22-88,A2s-A9s,K2s-KTs,Q2s+,J5s+,T5s+,95s+,84s+,74s+,63s+,53s+,42s+,32s,A2o-ATo,K6o-KJo,Q8o+,J8o+,T8o,97o+,87o,76o,65o",
  "BB,SB":   "22-88,A2s-A9s,K2s-KTs,Q2s+,J5s+,T5s+,95s+,84s+,74s+,63s+,53s+,42s+,32s,A2o-ATo,K6o-KJo,Q8o+,J8o+,T8o,97o+,87o,76o,65o",
};

const FOURBET_VALUE_STRING = "QQ+,AKs,AKo";
const FOURBET_BLUFF_STRING = "A5s,A4s";
const FIVEBET_STRING = "KK+,AKs";

const HU_BTN_OPEN_STRING = "22+,A2s+,K2s+,Q2s+,J2s+,T2s+,93s+,82s+,72s+,62s+,52s+,42s+,32s,A2o+,K2o+,Q4o+,J5o+,T6o+,97o+,87o,76o,65o,54o";
const HU_BB_3BET_STRING = "TT+,A9s+,A5s,A4s,KQs,KJs,QJs,JTs,AJo+,KQo";
const HU_BB_CALL_STRING = "22-99,A2s-A8s,K2s-KJs,Q2s-QTs,J3s-JTs,T3s-T9s,93s-98s,83s-87s,73s-76s,63s-65s,53s-54s,A2o-ATo,K2o-KJo,Q4o-QTo,J5o-J9o,T6o-T9o,97o-98o,87o,76o";
const HU_BTN_4BET_STRING = "KK+,AKs,AKo";
const HU_BB_5BET_STRING = "KK+,AKs";

// ═══════════════════════════════════════════════════════════════
// Formatting
// ═══════════════════════════════════════════════════════════════

function formatDict(data, indent = 8) {
  const pairs = [], suited = [], offsuit = [];
  for (const [hand, freq] of Object.entries(data).sort()) {
    const entry = freq === 1.0 ? `"${hand}": 1.0` : `"${hand}": ${Math.round(freq * 10000) / 10000}`;
    if (hand.length === 2) pairs.push(entry);
    else if (hand.endsWith('s')) suited.push(entry);
    else offsuit.push(entry);
  }

  const prefix = ' '.repeat(indent);
  const lines = ['{'];
  if (pairs.length) lines.push(prefix + pairs.join(', ') + ',');
  if (suited.length) lines.push(prefix + suited.join(', ') + ',');
  if (offsuit.length) lines.push(prefix + offsuit.join(', ') + ',');
  lines.push(' '.repeat(indent - 4) + '}');
  return lines.join('\n');
}

function stats(data) {
  const count = Object.keys(data).length;
  const pct = (count / 1326 * 100).toFixed(1);
  return `${count} hands (${pct}%)`;
}

// ═══════════════════════════════════════════════════════════════
// Generator
// ═══════════════════════════════════════════════════════════════

function generate() {
  const lines = [
    '"""GTO Preflop Charts from PokerCoaching "Implementable GTO".',
    '',
    'Source: Pav skantbot7.13 (https://github.com/Pav1602/fullhouse-engine)',
    'Charts: PokerCoaching GTO, 100bb cash, no rake',
    'Format: Simplified binary (all freq=1.0) — no mixed strategies.',
    '',
    'Auto-generated by tools/convert_pav_gto.js',
    '"""',
    '',
  ];

  // ── RFI ──
  lines.push('# ═══════════════════════════════════════════════════════');
  lines.push('# RFI Frequencies by Position');
  lines.push('# ═══════════════════════════════════════════════════════');
  lines.push('RFI_FREQS = {');
  for (const pos of ['LJ', 'HJ', 'CO', 'BTN', 'SB']) {
    const data = expandRange(RFI_STRINGS[pos]);
    lines.push(`    "${pos}":  # ${stats(data)}`);
    lines.push(formatDict(data, 8) + ',');
  }
  lines.push('}');
  lines.push('');

  // ── 3bet ──
  lines.push('# ═══════════════════════════════════════════════════════');
  lines.push('# 3bet vs Open by (hero_position, aggressor_position)');
  lines.push('# ═══════════════════════════════════════════════════════');
  lines.push('THREEBET_FREQS = {}');
  for (const [key, s] of Object.entries(THREEBET_STRINGS).sort()) {
    const [hero, agg] = key.split(',');
    const data = expandRange(s);
    lines.push(`THREEBET_FREQS[("${hero}", "${agg}")] = \\  # ${stats(data)}`);
    lines.push('    ' + formatDict(data, 4));
  }
  lines.push('');

  // ── Call vs Open ──
  lines.push('# ═══════════════════════════════════════════════════════');
  lines.push('# Call vs Open by (hero_position, aggressor_position)');
  lines.push('# ═══════════════════════════════════════════════════════');
  lines.push('CALL_VS_OPEN = {}');
  for (const [key, s] of Object.entries(CALL_VS_OPEN_STRINGS).sort()) {
    const [hero, agg] = key.split(',');
    const data = expandRange(s);
    lines.push(`CALL_VS_OPEN[("${hero}", "${agg}")] = \\  # ${stats(data)}`);
    lines.push('    ' + formatDict(data, 4));
  }
  lines.push('');

  // ── 4bet / 5bet ──
  lines.push('# ═══════════════════════════════════════════════════════');
  lines.push('# 4bet / 5bet Ranges');
  lines.push('# ═══════════════════════════════════════════════════════');
  for (const [name, varName, s] of [
    ['4bet Value', 'FOURBET_VALUE', FOURBET_VALUE_STRING],
    ['4bet Bluff', 'FOURBET_BLUFF', FOURBET_BLUFF_STRING],
    ['5bet Jam',  'FIVEBET_JAM', FIVEBET_STRING],
  ]) {
    const data = expandRange(s);
    lines.push(`# ${name}: ${stats(data)}`);
    lines.push(`${varName} = ${formatDict(data, 4)}`);
    lines.push('');
  }

  lines.push(`TIGHT_MONSTERS = ${JSON.stringify([...['AA','KK','QQ','AKs']])}`);
  lines.push(`PURE_MONSTERS = ${JSON.stringify([...['AA','KK']])}`);
  lines.push('');

  // ── HU Charts ──
  lines.push('# ═══════════════════════════════════════════════════════');
  lines.push('# Heads-Up Charts');
  lines.push('# ═══════════════════════════════════════════════════════');
  for (const [name, varName, s] of [
    ['BTN Open', 'HU_BTN_OPEN', HU_BTN_OPEN_STRING],
    ['BB 3bet', 'HU_BB_3BET', HU_BB_3BET_STRING],
    ['BB Call vs BTN', 'HU_BB_CALL_VS_BTN', HU_BB_CALL_STRING],
    ['BTN 4bet', 'HU_BTN_4BET', HU_BTN_4BET_STRING],
    ['BB 5bet', 'HU_BB_5BET', HU_BB_5BET_STRING],
  ]) {
    const data = expandRange(s);
    lines.push(`# ${name}: ${stats(data)}`);
    lines.push(`${varName} = ${formatDict(data, 4)}`);
    lines.push('');
  }

  const code = lines.join('\n');
  const outputPath = path.join(__dirname, 'gto_charts_pav.py');
  fs.writeFileSync(outputPath, code, 'utf-8');
  console.log(`✅ Generated: ${outputPath}`);
  console.log(`   ${code.length} chars, ${code.split('\n').length} lines`);
  return outputPath;
}

// ═══════════════════════════════════════════════════════════════
// Comparison Report
// ═══════════════════════════════════════════════════════════════

function compare() {
  console.log('\n' + '='.repeat(60));
  console.log('  Pav GTO (PokerCoaching) vs Current 6.0 Beta Charts');
  console.log('='.repeat(60) + '\n');

  const currentEstimates = { LJ: 38, HJ: 42, CO: 54, BTN: 65, SB: 64 };

  console.log('  RFI Comparison:');
  console.log('  Position   Pav GTO        6.0 Beta (approx)');
  console.log('  --------   -------        ------------------');
  for (const pos of ['LJ', 'HJ', 'CO', 'BTN', 'SB']) {
    const pavData = expandRange(RFI_STRINGS[pos]);
    const pavCount = Object.keys(pavData).length;
    const curCount = currentEstimates[pos];
    const diff = pavCount - curCount;
    const sign = diff > 0 ? '+' : '';
    console.log(`  ${pos}         ${pavCount} hands (binary)  ~${curCount} (mixed)  [${sign}${diff}]`);
  }

  console.log('\n  Key differences:');
  console.log('    - Pav charts are BINARY (all freq=1.0), 6.0 Beta has mixed frequencies');
  console.log('    - Pav has MORE hands per position (wider, GTO-based)');
  console.log('    - Pav covers ALL position pairs for 3bet/call (was missing some)');
  console.log('    - Pav includes BB vs SB, BTN flatting ranges (new coverage)');
  console.log('    - 6.0 Beta has edge with mixed freqs for borderline hands');
  console.log('\n  Recommendation: Use Pav coverage + add mixed freqs for border hands');
}

// ═══════════════════════════════════════════════════════════════

console.log('🔄 Expanding Pav GTO ranges...\n');
generate();
compare();
