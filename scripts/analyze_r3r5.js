const fs = require('fs');
const path = require('path');

const YUNFEI_BOT_ID = '73b5f367-f80a-47cf-9dbe-c48a2b3ebc24';
const YUNFEI_NAME = 'Yunfei_8';

const targetFiles = [
    'match-011bd186-7c1f-4a69-a2f9-0b73bcef996e.json',
    'match-2b40d69f-a659-4d1d-bd45-b86ab004cdc7.json',
    'match-4c105272-d1fe-4dc7-bc48-f56af30506cd.json',
    'match-abcdc7fa-5c6c-4d06-9932-bc67ead0fdd1.json',
    'match-d2eb7b3f-1d55-42b9-a91f-1b0676e8b8df.json',
    'match-74f28da3-a373-4bbe-8731-eeb3982f48e2.json',
    'match-a08ef8d7-93d8-4e23-92f9-a944f013c2b3.json',
    'match-a0f83ac7-7e0c-4f92-b9f6-60691f5449e3.json',
    'match-ad9ed0f9-c75a-4932-af83-617f78401c0e.json',
];

const dir = 'round1data';

function getYunfeiHands(hand, yfSeat) {
    return hand.action_log.filter(a => a.seat === yfSeat);
}

function calculateHandCost(hand, yfSeat) {
    const actions = getYunfeiHands(hand, yfSeat);
    let invested = 0;
    for (const a of actions) {
        if (a.action !== 'small_blind' && a.action !== 'big_blind') {
            invested += a.amount;
        }
    }
    const blinds = actions.filter(a => a.action === 'small_blind' || a.action === 'big_blind')
        .reduce((s, a) => s + a.amount, 0);

    const winnerBotIds = (hand.winners || []).map(w => w.bot_id);
    const yfWon = winnerBotIds.includes(YUNFEI_BOT_ID);

    let netCost = invested + blinds;
    if (yfWon) {
        const wonAmt = (hand.winners || []).filter(w => w.bot_id === YUNFEI_BOT_ID).reduce((s,w) => s + w.amount, 0);
        netCost = -(wonAmt - invested - blinds);
        return { cost: netCost, won: true };
    }
    return { cost: netCost, won: false };
}

function detectPatterns(hand, yfSeat) {
    const actions = hand.action_log;
    const yfActions = actions.filter(a => a.seat === yfSeat);
    const yfDecisionActions = yfActions.filter(a => !['small_blind', 'big_blind'].includes(a.action));
    const community = hand.community_cards || [];
    const patterns = [];

    // 1. River raise war: Yunfei raised 2+ times on river
    if (community.length === 5) {
        const yfRiverRaises = yfActions.filter(a => a.action === 'raise');
        if (yfRiverRaises.length >= 2) {
            patterns.push('river_raise_war');
        }
    }

    // 2. Preflop overbet all-in (>30BB = 3000)
    if (community.length === 0) {
        const yfAllIns = yfActions.filter(a => a.action === 'all_in');
        if (yfAllIns.length > 0 && yfAllIns.some(a => a.amount > 3000)) {
            patterns.push('preflop_overbet_allin');
        }
    }

    // 3. Calling station: 3+ consecutive calls by Yunfei
    let consecutiveCalls = 0;
    for (const a of yfDecisionActions) {
        if (a.action === 'call') {
            consecutiveCalls++;
            if (consecutiveCalls >= 3) {
                patterns.push('calling_station');
                break;
            }
        } else {
            consecutiveCalls = 0;
        }
    }

    // 4. Large pot loss
    if (hand.pot > 5000) {
        patterns.push('large_pot_loss');
    }

    // 5. Last action classification
    if (yfDecisionActions.length > 0) {
        const lastAction = yfDecisionActions[yfDecisionActions.length - 1];
        if (lastAction.action === 'all_in') patterns.push('ended_allin');
        else if (lastAction.action === 'call') patterns.push('ended_call');
        else if (lastAction.action === 'raise') patterns.push('ended_raise');
        else if (lastAction.action === 'fold') patterns.push('ended_fold');
    }

    // 6. All streets raised: preflop, flop, turn, river
    // Crude check: if YF raised on multiple streets
    const yfRaises = yfActions.filter(a => a.action === 'raise').length;
    if (yfRaises >= 3 && community.length >= 5) {
        patterns.push('multi_street_aggression');
    }

    return patterns;
}

function findOpponentName(botId, bots) {
    const b = bots.find(b => b.bot_id === botId);
    return b ? b.bot_name : botId.slice(0, 8);
}

console.log('=== YUNFEI_8 R3-R5 COMPREHENSIVE ANALYSIS ===\n');

const allMatches = [];

for (const f of targetFiles) {
    const fp = path.join(dir, f);
    if (!fs.existsSync(fp)) {
        console.log('FILE NOT FOUND: ' + f);
        continue;
    }

    const d = JSON.parse(fs.readFileSync(fp, 'utf8'));
    const yf = d.bots.find(b => b.bot_name === YUNFEI_NAME);
    if (!yf) continue;

    const yfSeat = yf.seat;
    const matchId = d.match_id.slice(0, 8);

    const allHands = [];
    for (const hand of d.hands) {
        const yfActs = getYunfeiHands(hand, yfSeat);
        if (yfActs.length === 0) continue;

        const { cost, won } = calculateHandCost(hand, yfSeat);
        const patterns = detectPatterns(hand, yfSeat);

        // Get winner names
        const winnerNames = (hand.winners || []).map(w => findOpponentName(w.bot_id, d.bots) + ' +' + w.amount);

        allHands.push({
            hand_num: hand.hand_num,
            street: hand.street_ended,
            pot: hand.pot,
            community: (hand.community_cards || []).join(' '),
            yf_actions: yfActs.map(a => a.action + ' ' + a.amount),
            cost: won ? -Math.abs(cost) : cost,
            won,
            patterns,
            winnerNames,
            revealed_cards: hand.revealed_cards || {},
            action_log: hand.action_log,
        });
    }

    const lostHands = allHands.filter(h => h.cost > 0).sort((a, b) => b.cost - a.cost);
    const wonHands = allHands.filter(h => h.cost < 0);

    const result = {
        file: path.basename(fp),
        match_id: matchId,
        round: d.round,
        chip_delta: yf.chip_delta,
        final_stack: yf.final_stack,
        n_hands: d.hands.length,
        hands_played_by_yf: allHands.length,
        total_cost: allHands.reduce((s, h) => s + h.cost, 0),
        lost_hands: lostHands,
        won_hands: wonHands,
        opponents: d.bots.filter(b => b.bot_name !== YUNFEI_NAME).map(b => b.bot_name),
        all_hands: allHands,
        seat: yfSeat,
        seats: d.bots,
    };

    allMatches.push(result);

    console.log('===========================================');
    console.log('MATCH: ' + result.match_id + ' | Round ' + result.round);
    console.log('File: ' + result.file);
    console.log('Seat: ' + result.seat + ' | Delta: ' + (result.chip_delta >= 0 ? '+' : '') + result.chip_delta);
    console.log('Opponents: ' + result.opponents.join(', '));
    console.log('Hands YF played: ' + result.hands_played_by_yf + '/' + result.n_hands);

    const totalLost = lostHands.reduce((s, h) => s + h.cost, 0);
    const totalWon = wonHands.reduce((s, h) => s + Math.abs(h.cost), 0);
    console.log('Total lost: ' + totalLost.toLocaleString() + ' | Won: ' + totalWon.toLocaleString() + ' | Lost hands: ' + lostHands.length + ' | Won hands: ' + wonHands.length);

    // Top 5 losses
    console.log('\n--- TOP 5 LARGEST LOSSES ---');
    for (let i = 0; i < Math.min(5, lostHands.length); i++) {
        const h = lostHands[i];
        console.log('  #' + (i+1) + ' Hand ' + h.hand_num + ' | Street: ' + h.street + ' | Pot: ' + h.pot.toLocaleString() + ' | Cost: ' + h.cost.toLocaleString());
        console.log('     Board: ' + (h.community || '(none)'));
        console.log('     YF Actions: ' + h.yf_actions.join(', '));
        console.log('     Patterns: ' + (h.patterns.length > 0 ? h.patterns.join(', ') : '(none)'));
        console.log('     Winners: ' + h.winnerNames.join(', '));

        // Show revealed cards
        const rk = Object.keys(h.revealed_cards);
        if (rk.length > 0) {
            for (const key of rk) {
                const name = findOpponentName(key, result.seats);
                console.log('     Revealed [' + name + ']: ' + h.revealed_cards[key].join(' '));
            }
        }
        console.log('');
    }

    // Pattern distribution
    const patternCosts = {};
    const patternCounts = {};
    for (const h of lostHands) {
        for (const p of h.patterns) {
            patternCounts[p] = (patternCounts[p] || 0) + 1;
            patternCosts[p] = (patternCosts[p] || 0) + h.cost;
        }
    }
    if (Object.keys(patternCounts).length > 0) {
        console.log('Loss Patterns:');
        for (const [p, c] of Object.entries(patternCounts).sort((a,b) => b[1]-a[1])) {
            console.log('  ' + p + ': ' + c + ' hands, ' + (patternCosts[p] || 0).toLocaleString() + ' chips');
        }
    }

    // Street costs
    const streetCosts = {};
    for (const h of lostHands) {
        const st = h.street;
        streetCosts[st] = (streetCosts[st] || 0) + h.cost;
    }
    console.log('Loss by street:');
    for (const [st, c] of Object.entries(streetCosts).sort((a,b) => b[1]-a[1])) {
        const count = lostHands.filter(h => h.street === st).length;
        console.log('  ' + st + ': ' + count + ' hands, ' + c.toLocaleString() + ' chips');
    }

    console.log('');
}

// CROSS-MATCH SUMMARY
console.log('\n===========================================');
console.log('CROSS-MATCH SUMMARY');
console.log('===========================================\n');

const busted = allMatches.filter(m => m.chip_delta <= -5000);
const survived = allMatches.filter(m => m.chip_delta > -5000);

console.log('BUSTED matches (' + busted.length + '):');
for (const m of busted) {
    console.log('  R' + m.round + ' ' + m.match_id + ': ' + (m.chip_delta >= 0 ? '+' : '') + m.chip_delta + ' | top loss=' + (m.lost_hands[0] ? m.lost_hands[0].cost.toLocaleString() : 'N/A') + ' | avg loss=' + Math.round(m.lost_hands.reduce((s,h)=>s+h.cost,0)/Math.max(1,m.lost_hands.length)).toLocaleString());
}

console.log('\nSURVIVED matches (' + survived.length + '):');
for (const m of survived) {
    console.log('  R' + m.round + ' ' + m.match_id + ': ' + (m.chip_delta >= 0 ? '+' : '') + m.chip_delta + ' | lost hands=' + m.lost_hands.length + ' | won hands=' + m.won_hands.length);
}

// Aggregate all lost hands from busted matches
console.log('\n--- AGGREGATE PATTERNS IN BUSTED MATCHES ---');
const allBustedLost = [];
const allBustedPatterns = {};
const allBustedPatternCosts = {};
for (const m of busted) {
    for (const h of m.lost_hands) {
        allBustedLost.push(h);
        for (const p of h.patterns) {
            allBustedPatterns[p] = (allBustedPatterns[p] || 0) + 1;
            allBustedPatternCosts[p] = (allBustedPatternCosts[p] || 0) + h.cost;
        }
    }
}
allBustedLost.sort((a,b) => b.cost - a.cost);

console.log('Total bust lost hands: ' + allBustedLost.length);
console.log('Total bust chips lost: ' + allBustedLost.reduce((s,h) => s + h.cost, 0).toLocaleString());
console.log('\nPattern frequencies in busted matches:');
for (const [p, c] of Object.entries(allBustedPatterns).sort((a,b) => b[1]-a[1])) {
    console.log('  ' + p + ': ' + c + ' hands, ' + allBustedPatternCosts[p].toLocaleString() + ' chips');
}

// Street distribution in busted
const bustStreet = {};
for (const h of allBustedLost) {
    bustStreet[h.street] = (bustStreet[h.street] || 0) + h.cost;
}
console.log('\nBusted losses by street:');
for (const [st, c] of Object.entries(bustStreet).sort((a,b) => b[1]-a[1])) {
    const count = allBustedLost.filter(h => h.street === st).length;
    console.log('  ' + st + ': ' + count + ' hands, ' + c.toLocaleString() + ' chips');
}

// Top 10 all-time losses across all busted matches
console.log('\n--- TOP 10 LARGEST LOSSES ACROSS ALL BUSTED R3-R5 MATCHES ---');
for (let i = 0; i < Math.min(10, allBustedLost.length); i++) {
    const h = allBustedLost[i];
    const match = allMatches.find(m => m.all_hands.includes(h));
    console.log('  #' + (i+1) + ' [R' + (match ? match.round : '?') + ' M' + (match ? match.match_id : '?') + '] Hand ' + h.hand_num + ' | ' + h.street + ' | Pot: ' + h.pot.toLocaleString() + ' | Cost: ' + h.cost.toLocaleString());
    console.log('     Board: ' + (h.community || '(none)'));
    console.log('     YF Actions: ' + h.yf_actions.join(', '));
    console.log('     Patterns: ' + (h.patterns.length > 0 ? h.patterns.join(', ') : '(none)'));
}
