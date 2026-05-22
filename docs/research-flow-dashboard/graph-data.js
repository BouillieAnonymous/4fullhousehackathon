window.FullhouseGraphData = {
  "generatedFrom": "tools/generate_bot_technology_map.py",
  "summaryCsv": "docs\\swiss-objective-benchmark\\objective-swiss-benchmark-summary.csv",
  "phases": [
    {
      "id": "phase0",
      "title": "Phase 0: Official references"
    },
    {
      "id": "phase1",
      "title": "Phase 1: Logic suite / A-J concepts"
    },
    {
      "id": "phase2",
      "title": "Phase 2: Original mybot"
    },
    {
      "id": "phase3",
      "title": "Phase 3: v2 route exploration"
    },
    {
      "id": "phase4",
      "title": "Phase 4: v3 routes"
    },
    {
      "id": "phase5",
      "title": "Phase 5: v4 convergence"
    },
    {
      "id": "phase6",
      "title": "Phase 6: v5 branches"
    },
    {
      "id": "phase7",
      "title": "Phase 7: Swiss final attempts"
    },
    {
      "id": "phase8",
      "title": "Phase 8: strong-table endurance"
    },
    {
      "id": "phase9",
      "title": "Phase 9: current candidates"
    },
    {
      "id": "phase_test",
      "title": "Evaluation and decisions"
    }
  ],
  "statusColors": {
    "current": "#2ca02c",
    "strong": "#1f77b4",
    "useful": "#f2c94c",
    "frozen": "#d62728",
    "reference": "#7f7f7f",
    "test": "#7e57c2"
  },
  "statusLabels": {
    "current": "Current final / active submit candidate",
    "strong": "Strong kept branch",
    "useful": "Useful but not submitted",
    "frozen": "Frozen / failed",
    "reference": "Reference / control bot",
    "test": "Test framework / decision stage"
  },
  "nodes": [
    {
      "id": "template",
      "type": "routeNode",
      "position": {
        "x": 50,
        "y": 88
      },
      "data": {
        "id": "template",
        "label": "template",
        "phase": "phase0",
        "route": "official template",
        "route_type": "official template",
        "status": "reference",
        "kind": "bot",
        "added_logic": "",
        "avoided_logic": "",
        "reason": "Minimal legal baseline.",
        "best_known": "",
        "report": "",
        "badge": "",
        "phaseTitle": "Phase 0: Official references",
        "statusLabel": "Reference / control bot",
        "color": "#7f7f7f",
        "parents": [],
        "children": [],
        "rankBadges": [
          "combined #33",
          "6max #34",
          "9max #33"
        ]
      }
    },
    {
      "id": "shark",
      "type": "routeNode",
      "position": {
        "x": 50,
        "y": 180
      },
      "data": {
        "id": "shark",
        "label": "shark",
        "phase": "phase0",
        "route": "official shark",
        "route_type": "official shark",
        "status": "reference",
        "kind": "bot",
        "added_logic": "",
        "avoided_logic": "",
        "reason": "Official reference bot.",
        "best_known": "",
        "report": "",
        "badge": "",
        "phaseTitle": "Phase 0: Official references",
        "statusLabel": "Reference / control bot",
        "color": "#7f7f7f",
        "parents": [],
        "children": [],
        "rankBadges": [
          "combined #35",
          "6max #36",
          "9max #35"
        ]
      }
    },
    {
      "id": "mathematician",
      "type": "routeNode",
      "position": {
        "x": 50,
        "y": 272
      },
      "data": {
        "id": "mathematician",
        "label": "mathematician",
        "phase": "phase0",
        "route": "probability reference",
        "route_type": "probability reference",
        "status": "reference",
        "kind": "bot",
        "added_logic": "",
        "avoided_logic": "",
        "reason": "Reference comparison bot.",
        "best_known": "",
        "report": "",
        "badge": "",
        "phaseTitle": "Phase 0: Official references",
        "statusLabel": "Reference / control bot",
        "color": "#7f7f7f",
        "parents": [],
        "children": [],
        "rankBadges": [
          "combined #38",
          "6max #38",
          "9max #38"
        ]
      }
    },
    {
      "id": "ref_bot_2",
      "type": "routeNode",
      "position": {
        "x": 50,
        "y": 364
      },
      "data": {
        "id": "ref_bot_2",
        "label": "ref_bot_2",
        "phase": "phase0",
        "route": "reference bot",
        "route_type": "reference bot",
        "status": "reference",
        "kind": "bot",
        "added_logic": "",
        "avoided_logic": "",
        "reason": "Additional benchmark opponent.",
        "best_known": "",
        "report": "",
        "badge": "",
        "phaseTitle": "Phase 0: Official references",
        "statusLabel": "Reference / control bot",
        "color": "#7f7f7f",
        "parents": [],
        "children": [],
        "rankBadges": [
          "combined #37",
          "6max #37",
          "9max #37"
        ]
      }
    },
    {
      "id": "aggressor",
      "type": "routeNode",
      "position": {
        "x": 50,
        "y": 456
      },
      "data": {
        "id": "aggressor",
        "label": "aggressor",
        "phase": "phase0",
        "route": "aggressive control",
        "route_type": "aggressive control",
        "status": "reference",
        "kind": "bot",
        "added_logic": "",
        "avoided_logic": "",
        "reason": "Stress-tests risk control.",
        "best_known": "",
        "report": "",
        "badge": "",
        "phaseTitle": "Phase 0: Official references",
        "statusLabel": "Reference / control bot",
        "color": "#7f7f7f",
        "parents": [],
        "children": [],
        "rankBadges": [
          "combined #39",
          "6max #39",
          "9max #39"
        ]
      }
    },
    {
      "id": "logic_pot_odds",
      "type": "routeNode",
      "position": {
        "x": 410,
        "y": 88
      },
      "data": {
        "id": "logic_pot_odds",
        "label": "logic_pot_odds",
        "phase": "phase1",
        "route": "equity + pot odds",
        "route_type": "equity + pot odds",
        "status": "reference",
        "kind": "bot",
        "added_logic": "",
        "avoided_logic": "",
        "reason": "Concept module: call/fold EV gate.",
        "best_known": "",
        "report": "",
        "badge": "",
        "phaseTitle": "Phase 1: Logic suite / A-J concepts",
        "statusLabel": "Reference / control bot",
        "color": "#7f7f7f",
        "parents": [],
        "children": [],
        "rankBadges": [
          "combined #36",
          "6max #33",
          "9max #36"
        ]
      }
    },
    {
      "id": "logic_range",
      "type": "routeNode",
      "position": {
        "x": 410,
        "y": 180
      },
      "data": {
        "id": "logic_range",
        "label": "logic_range",
        "phase": "phase1",
        "route": "range pressure",
        "route_type": "range pressure",
        "status": "reference",
        "kind": "bot",
        "added_logic": "",
        "avoided_logic": "",
        "reason": "Concept module: opponent range pressure.",
        "best_known": "",
        "report": "",
        "badge": "",
        "phaseTitle": "Phase 1: Logic suite / A-J concepts",
        "statusLabel": "Reference / control bot",
        "color": "#7f7f7f",
        "parents": [],
        "children": [
          "mybot_range_v2"
        ],
        "rankBadges": [
          "combined #28",
          "6max #26",
          "9max #30"
        ]
      }
    },
    {
      "id": "logic_position",
      "type": "routeNode",
      "position": {
        "x": 410,
        "y": 272
      },
      "data": {
        "id": "logic_position",
        "label": "logic_position",
        "phase": "phase1",
        "route": "position thresholds",
        "route_type": "position thresholds",
        "status": "reference",
        "kind": "bot",
        "added_logic": "",
        "avoided_logic": "",
        "reason": "Concept module: position-aware ranges.",
        "best_known": "",
        "report": "",
        "badge": "",
        "phaseTitle": "Phase 1: Logic suite / A-J concepts",
        "statusLabel": "Reference / control bot",
        "color": "#7f7f7f",
        "parents": [],
        "children": [],
        "rankBadges": [
          "combined #32",
          "6max #32",
          "9max #31"
        ]
      }
    },
    {
      "id": "logic_texture",
      "type": "routeNode",
      "position": {
        "x": 410,
        "y": 364
      },
      "data": {
        "id": "logic_texture",
        "label": "logic_texture",
        "phase": "phase1",
        "route": "board wetness / texture",
        "route_type": "board wetness / texture",
        "status": "reference",
        "kind": "bot",
        "added_logic": "",
        "avoided_logic": "",
        "reason": "Concept module: board texture response.",
        "best_known": "",
        "report": "",
        "badge": "",
        "phaseTitle": "Phase 1: Logic suite / A-J concepts",
        "statusLabel": "Reference / control bot",
        "color": "#7f7f7f",
        "parents": [],
        "children": [
          "mybot_value_v2"
        ],
        "rankBadges": [
          "combined #27",
          "6max #28",
          "9max #27"
        ]
      }
    },
    {
      "id": "logic_bluff",
      "type": "routeNode",
      "position": {
        "x": 410,
        "y": 456
      },
      "data": {
        "id": "logic_bluff",
        "label": "logic_bluff",
        "phase": "phase1",
        "route": "fold equity / bluff",
        "route_type": "fold equity / bluff",
        "status": "reference",
        "kind": "bot",
        "added_logic": "",
        "avoided_logic": "",
        "reason": "Concept module: pure and semi-bluffing.",
        "best_known": "",
        "report": "",
        "badge": "",
        "phaseTitle": "Phase 1: Logic suite / A-J concepts",
        "statusLabel": "Reference / control bot",
        "color": "#7f7f7f",
        "parents": [],
        "children": [
          "mybot_balanced_v2"
        ],
        "rankBadges": [
          "combined #22",
          "6max #22",
          "9max #21"
        ]
      }
    },
    {
      "id": "logic_value",
      "type": "routeNode",
      "position": {
        "x": 410,
        "y": 548
      },
      "data": {
        "id": "logic_value",
        "label": "logic_value",
        "phase": "phase1",
        "route": "value/protection",
        "route_type": "value/protection",
        "status": "reference",
        "kind": "bot",
        "added_logic": "",
        "avoided_logic": "",
        "reason": "Concept module: made-hand betting.",
        "best_known": "",
        "report": "",
        "badge": "",
        "phaseTitle": "Phase 1: Logic suite / A-J concepts",
        "statusLabel": "Reference / control bot",
        "color": "#7f7f7f",
        "parents": [],
        "children": [
          "mybot_value_v2"
        ],
        "rankBadges": [
          "combined #30",
          "6max #29",
          "9max #29"
        ]
      }
    },
    {
      "id": "logic_risk",
      "type": "routeNode",
      "position": {
        "x": 410,
        "y": 640
      },
      "data": {
        "id": "logic_risk",
        "label": "logic_risk",
        "phase": "phase1",
        "route": "risk control",
        "route_type": "risk control",
        "status": "reference",
        "kind": "bot",
        "added_logic": "",
        "avoided_logic": "",
        "reason": "Concept module: tail-risk reduction.",
        "best_known": "",
        "report": "",
        "badge": "",
        "phaseTitle": "Phase 1: Logic suite / A-J concepts",
        "statusLabel": "Reference / control bot",
        "color": "#7f7f7f",
        "parents": [],
        "children": [
          "mybot_risk_v2"
        ],
        "rankBadges": [
          "combined #34",
          "6max #35",
          "9max #32"
        ]
      }
    },
    {
      "id": "logic_exploit",
      "type": "routeNode",
      "position": {
        "x": 410,
        "y": 732
      },
      "data": {
        "id": "logic_exploit",
        "label": "logic_exploit",
        "phase": "phase1",
        "route": "opponent profile",
        "route_type": "opponent profile",
        "status": "reference",
        "kind": "bot",
        "added_logic": "",
        "avoided_logic": "",
        "reason": "Concept module: exploit deviations.",
        "best_known": "",
        "report": "",
        "badge": "",
        "phaseTitle": "Phase 1: Logic suite / A-J concepts",
        "statusLabel": "Reference / control bot",
        "color": "#7f7f7f",
        "parents": [],
        "children": [
          "mybot_exploit_v2"
        ],
        "rankBadges": [
          "combined #31",
          "6max #31",
          "9max #34"
        ]
      }
    },
    {
      "id": "logic_balanced",
      "type": "routeNode",
      "position": {
        "x": 410,
        "y": 824
      },
      "data": {
        "id": "logic_balanced",
        "label": "logic_balanced",
        "phase": "phase1",
        "route": "GTO-ish mixed frequency",
        "route_type": "GTO-ish mixed frequency",
        "status": "reference",
        "kind": "bot",
        "added_logic": "",
        "avoided_logic": "",
        "reason": "Concept module and anti-balanced target.",
        "best_known": "",
        "report": "",
        "badge": "",
        "phaseTitle": "Phase 1: Logic suite / A-J concepts",
        "statusLabel": "Reference / control bot",
        "color": "#7f7f7f",
        "parents": [],
        "children": [
          "mybot_balanced_v2",
          "mybot_anti_balanced_v1"
        ],
        "rankBadges": [
          "combined #29",
          "6max #30",
          "9max #28"
        ]
      }
    },
    {
      "id": "logic_tuning",
      "type": "routeNode",
      "position": {
        "x": 410,
        "y": 916
      },
      "data": {
        "id": "logic_tuning",
        "label": "logic_tuning",
        "phase": "phase1",
        "route": "static regret tuning",
        "route_type": "static regret tuning",
        "status": "reference",
        "kind": "bot",
        "added_logic": "",
        "avoided_logic": "",
        "reason": "Concept module: lightweight regret tuning.",
        "best_known": "",
        "report": "",
        "badge": "",
        "phaseTitle": "Phase 1: Logic suite / A-J concepts",
        "statusLabel": "Reference / control bot",
        "color": "#7f7f7f",
        "parents": [],
        "children": [],
        "rankBadges": [
          "combined #26",
          "6max #27",
          "9max #26"
        ]
      }
    },
    {
      "id": "logic_random",
      "type": "routeNode",
      "position": {
        "x": 410,
        "y": 1008
      },
      "data": {
        "id": "logic_random",
        "label": "logic_random",
        "phase": "phase1",
        "route": "negative control",
        "route_type": "negative control",
        "status": "reference",
        "kind": "bot",
        "added_logic": "",
        "avoided_logic": "",
        "reason": "Random legal actions except all-in.",
        "best_known": "",
        "report": "",
        "badge": "",
        "phaseTitle": "Phase 1: Logic suite / A-J concepts",
        "statusLabel": "Reference / control bot",
        "color": "#7f7f7f",
        "parents": [],
        "children": [],
        "rankBadges": [
          "combined #40",
          "6max #40",
          "9max #40"
        ]
      }
    },
    {
      "id": "mybot",
      "type": "routeNode",
      "position": {
        "x": 770,
        "y": 88
      },
      "data": {
        "id": "mybot",
        "label": "mybot / RangeFinder",
        "phase": "phase2",
        "route": "preflop + equity + pot odds",
        "route_type": "baseline hybrid",
        "status": "reference",
        "kind": "bot",
        "added_logic": "preflop score, Monte Carlo equity, pot odds, position, texture, risk gates",
        "avoided_logic": "external services, runtime solver, slow search",
        "reason": "Original stable baseline.",
        "best_known": "Superseded, but useful as comparison baseline.",
        "report": "docs/fullhouse-research-archive.md",
        "badge": "",
        "phaseTitle": "Phase 2: Original mybot",
        "statusLabel": "Reference / control bot",
        "color": "#7f7f7f",
        "parents": [],
        "children": [
          "mybot_value_v2",
          "mybot_risk_v2",
          "mybot_balanced_v2",
          "mybot_exploit_v2",
          "mybot_range_v2"
        ],
        "rankBadges": [
          "combined #19",
          "6max #18",
          "9max #18"
        ]
      }
    },
    {
      "id": "mybot_value_v2",
      "type": "routeNode",
      "position": {
        "x": 1130,
        "y": 88
      },
      "data": {
        "id": "mybot_value_v2",
        "label": "mybot_value_v2",
        "phase": "phase3",
        "route": "value/protection",
        "route_type": "value/protection",
        "status": "strong",
        "kind": "bot",
        "added_logic": "stronger top-pair, overpair, two-pair+ value and wet-board protection",
        "avoided_logic": "large random bluffs",
        "reason": "Kept because value/protection repeatedly helped mixed tables.",
        "best_known": "Important parent of value_risk_v3.",
        "report": "docs/research-source-docs/mybot-v2-route-comparison.md",
        "badge": "",
        "phaseTitle": "Phase 3: v2 route exploration",
        "statusLabel": "Strong kept branch",
        "color": "#1f77b4",
        "parents": [
          "mybot",
          "logic_value",
          "logic_texture"
        ],
        "children": [
          "mybot_v3_core",
          "mybot_value_risk_v3"
        ],
        "rankBadges": [
          "combined #23",
          "6max #24",
          "9max #23"
        ]
      }
    },
    {
      "id": "mybot_risk_v2",
      "type": "routeNode",
      "position": {
        "x": 1130,
        "y": 180
      },
      "data": {
        "id": "mybot_risk_v2",
        "label": "mybot_risk_v2",
        "phase": "phase3",
        "route": "safety gates / tail risk",
        "route_type": "safety gates / tail risk",
        "status": "strong",
        "kind": "bot",
        "added_logic": "multiway, turn/river, and wet-board risk gates",
        "avoided_logic": "marginal stack-off spots",
        "reason": "Kept because lower tail risk improved stability.",
        "best_known": "Important parent of value_risk_v3.",
        "report": "docs/research-source-docs/mybot-v2-route-comparison.md",
        "badge": "",
        "phaseTitle": "Phase 3: v2 route exploration",
        "statusLabel": "Strong kept branch",
        "color": "#1f77b4",
        "parents": [
          "mybot",
          "logic_risk"
        ],
        "children": [
          "mybot_v3_core",
          "mybot_value_risk_v3"
        ],
        "rankBadges": [
          "combined #6",
          "6max #11",
          "9max #3"
        ]
      }
    },
    {
      "id": "mybot_balanced_v2",
      "type": "routeNode",
      "position": {
        "x": 1130,
        "y": 272
      },
      "data": {
        "id": "mybot_balanced_v2",
        "label": "mybot_balanced_v2",
        "phase": "phase3",
        "route": "low-frequency aggression",
        "route_type": "low-frequency aggression",
        "status": "useful",
        "kind": "bot",
        "added_logic": "small dry-board bluff and strong-draw semi-bluff frequency",
        "avoided_logic": "pure high-frequency bluffing",
        "reason": "Useful battle signal, not the lowest-variance Swiss route.",
        "best_known": "Battle royale strength signal.",
        "report": "docs/research-source-docs/mybot-v2-route-comparison.md",
        "badge": "",
        "phaseTitle": "Phase 3: v2 route exploration",
        "statusLabel": "Useful but not submitted",
        "color": "#f2c94c",
        "parents": [
          "mybot",
          "logic_balanced",
          "logic_bluff"
        ],
        "children": [
          "mybot_v3_core",
          "mybot_balanced_exploit_v3"
        ],
        "rankBadges": [
          "combined #24",
          "6max #23",
          "9max #25"
        ]
      }
    },
    {
      "id": "mybot_exploit_v2",
      "type": "routeNode",
      "position": {
        "x": 1130,
        "y": 364
      },
      "data": {
        "id": "mybot_exploit_v2",
        "label": "mybot_exploit_v2",
        "phase": "phase3",
        "route": "opponent profile",
        "route_type": "opponent profile",
        "status": "useful",
        "kind": "bot",
        "added_logic": "light aggression/call/fold tendency profile",
        "avoided_logic": "profile overrides of equity and pot odds",
        "reason": "Useful against weak/random/passive bots but not final alone.",
        "best_known": "Useful but variable.",
        "report": "docs/research-source-docs/mybot-v2-route-comparison.md",
        "badge": "",
        "phaseTitle": "Phase 3: v2 route exploration",
        "statusLabel": "Useful but not submitted",
        "color": "#f2c94c",
        "parents": [
          "mybot",
          "logic_exploit"
        ],
        "children": [
          "mybot_v3_core",
          "mybot_balanced_exploit_v3"
        ],
        "rankBadges": [
          "combined #17",
          "6max #15",
          "9max #22"
        ]
      }
    },
    {
      "id": "mybot_range_v2",
      "type": "routeNode",
      "position": {
        "x": 1130,
        "y": 456
      },
      "data": {
        "id": "mybot_range_v2",
        "label": "mybot_range_v2",
        "phase": "phase3",
        "route": "range pressure",
        "route_type": "range pressure",
        "status": "frozen",
        "kind": "bot",
        "added_logic": "opponent range pressure as major margin modifier",
        "avoided_logic": "none enough; pressure stacked too hard",
        "reason": "Frozen because bust rate was too high.",
        "best_known": "Failed route.",
        "report": "docs/research-source-docs/mybot-v2-route-comparison.md",
        "badge": "",
        "phaseTitle": "Phase 3: v2 route exploration",
        "statusLabel": "Frozen / failed",
        "color": "#d62728",
        "parents": [
          "mybot",
          "logic_range"
        ],
        "children": [
          "mybot_range_light_v3"
        ],
        "rankBadges": [
          "combined #25",
          "6max #25",
          "9max #20"
        ]
      }
    },
    {
      "id": "mybot_v3_core",
      "type": "routeNode",
      "position": {
        "x": 1490,
        "y": 88
      },
      "data": {
        "id": "mybot_v3_core",
        "label": "mybot_v3_core",
        "phase": "phase4",
        "route": "broad module merge",
        "route_type": "broad module merge",
        "status": "frozen",
        "kind": "bot",
        "added_logic": "value, risk, balanced, exploit modules together",
        "avoided_logic": "not enough simplification",
        "reason": "Too many modules made behavior unstable.",
        "best_known": "Objective Swiss median was poor despite high upside.",
        "report": "docs/research-source-docs/mybot-round-1-v3-report.md",
        "badge": "",
        "phaseTitle": "Phase 4: v3 routes",
        "statusLabel": "Frozen / failed",
        "color": "#d62728",
        "parents": [
          "mybot_value_v2",
          "mybot_risk_v2",
          "mybot_balanced_v2",
          "mybot_exploit_v2"
        ],
        "children": [],
        "rankBadges": [
          "combined #10",
          "6max #8",
          "9max #12"
        ]
      }
    },
    {
      "id": "mybot_value_risk_v3",
      "type": "routeNode",
      "position": {
        "x": 1490,
        "y": 180
      },
      "data": {
        "id": "mybot_value_risk_v3",
        "label": "mybot_value_risk_v3",
        "phase": "phase4",
        "route": "value + risk",
        "route_type": "value + risk",
        "status": "strong",
        "kind": "bot",
        "added_logic": "value/protection plus tail-risk control",
        "avoided_logic": "range pressure and broad bluff expansion",
        "reason": "Kept; strongest objective Swiss combined result.",
        "best_known": "objective Swiss combined #1, 6-max #3, 9-max #1",
        "report": "docs/swiss-objective-benchmark/objective-swiss-benchmark.md",
        "badge": "combined #1",
        "phaseTitle": "Phase 4: v3 routes",
        "statusLabel": "Strong kept branch",
        "color": "#1f77b4",
        "parents": [
          "mybot_value_v2",
          "mybot_risk_v2",
          "decision_objective_reopen",
          "mixed_table"
        ],
        "children": [
          "mybot_stable_v4"
        ],
        "rankBadges": [
          "combined #1",
          "6max #3",
          "9max #1"
        ]
      }
    },
    {
      "id": "mybot_balanced_exploit_v3",
      "type": "routeNode",
      "position": {
        "x": 1490,
        "y": 272
      },
      "data": {
        "id": "mybot_balanced_exploit_v3",
        "label": "mybot_balanced_exploit_v3",
        "phase": "phase4",
        "route": "high EV / variance",
        "route_type": "high EV / variance",
        "status": "useful",
        "kind": "bot",
        "added_logic": "balanced aggression plus light exploit adjustment",
        "avoided_logic": "unchecked high-pressure calls",
        "reason": "Useful high-EV signal but not stable enough as final.",
        "best_known": "Battle royale strength; objective Swiss mid-table.",
        "report": "docs/research-source-docs/mybot-round-1-v3-report.md",
        "badge": "",
        "phaseTitle": "Phase 4: v3 routes",
        "statusLabel": "Useful but not submitted",
        "color": "#f2c94c",
        "parents": [
          "mybot_balanced_v2",
          "mybot_exploit_v2"
        ],
        "children": [
          "mybot_v4_high_ev_guarded"
        ],
        "rankBadges": [
          "combined #18",
          "6max #20",
          "9max #16"
        ]
      }
    },
    {
      "id": "mybot_range_light_v3",
      "type": "routeNode",
      "position": {
        "x": 1490,
        "y": 364
      },
      "data": {
        "id": "mybot_range_light_v3",
        "label": "mybot_range_light_v3",
        "phase": "phase4",
        "route": "lighter range pressure",
        "route_type": "lighter range pressure",
        "status": "frozen",
        "kind": "bot",
        "added_logic": "small margin-only range pressure",
        "avoided_logic": "full range module override",
        "reason": "Frozen because range line still retained high bust risk.",
        "best_known": "Did not beat safer routes.",
        "report": "docs/research-source-docs/mybot-round-1-v3-report.md",
        "badge": "",
        "phaseTitle": "Phase 4: v3 routes",
        "statusLabel": "Frozen / failed",
        "color": "#d62728",
        "parents": [
          "mybot_range_v2"
        ],
        "children": [],
        "rankBadges": [
          "combined #21",
          "6max #21",
          "9max #24"
        ]
      }
    },
    {
      "id": "mybot_anti_balanced_v1",
      "type": "routeNode",
      "position": {
        "x": 1490,
        "y": 456
      },
      "data": {
        "id": "mybot_anti_balanced_v1",
        "label": "mybot_anti_balanced_v1",
        "phase": "phase4",
        "route": "anti logic_balanced",
        "route_type": "anti logic_balanced",
        "status": "useful",
        "kind": "bot",
        "added_logic": "adjustments versus balanced c-bet/bluff patterns",
        "avoided_logic": "broad use as final",
        "reason": "Useful for targeted diagnosis but volatile in open pools.",
        "best_known": "Specialist route only.",
        "report": "docs/research-source-docs/mybot-round-1-v3-report.md",
        "badge": "",
        "phaseTitle": "Phase 4: v3 routes",
        "statusLabel": "Useful but not submitted",
        "color": "#f2c94c",
        "parents": [
          "logic_balanced",
          "hu_tests"
        ],
        "children": [
          "mybot_anti_balanced_v2"
        ],
        "rankBadges": [
          "combined #16",
          "6max #17",
          "9max #17"
        ]
      }
    },
    {
      "id": "mybot_stable_v4",
      "type": "routeNode",
      "position": {
        "x": 1850,
        "y": 88
      },
      "data": {
        "id": "mybot_stable_v4",
        "label": "mybot_stable_v4",
        "phase": "phase5",
        "route": "Swiss stable base",
        "route_type": "Swiss stable base",
        "status": "strong",
        "kind": "bot",
        "added_logic": "stable value-risk convergence",
        "avoided_logic": "high-variance broad aggression",
        "reason": "Became Swiss base after qualifier-style testing.",
        "best_known": "objective Swiss 6-max #1, combined #3",
        "report": "docs/swiss-objective-benchmark/objective-swiss-benchmark.md",
        "badge": "6-max #1",
        "phaseTitle": "Phase 5: v4 convergence",
        "statusLabel": "Strong kept branch",
        "color": "#1f77b4",
        "parents": [
          "mybot_value_risk_v3",
          "decision_stable_base",
          "decision_objective_reopen"
        ],
        "children": [
          "mybot_v5_candidate",
          "mybot_v5_low_variance",
          "mybot_v5_anti_balanced",
          "old_mybot_v_final",
          "mybot_v_final_a",
          "mybot_v_final_b",
          "mybot_v_final_c",
          "mybot_v_final"
        ],
        "rankBadges": [
          "combined #3",
          "6max #1",
          "9max #7"
        ]
      }
    },
    {
      "id": "mybot_v4_high_ev_guarded",
      "type": "routeNode",
      "position": {
        "x": 1850,
        "y": 180
      },
      "data": {
        "id": "mybot_v4_high_ev_guarded",
        "label": "mybot_v4_high_ev_guarded",
        "phase": "phase5",
        "route": "guarded high EV",
        "route_type": "guarded high EV",
        "status": "useful",
        "kind": "bot",
        "added_logic": "some high-EV aggression with guardrails",
        "avoided_logic": "fully loose battle style",
        "reason": "Kept as reference; not final.",
        "best_known": "objective Swiss combined #8.",
        "report": "docs/swiss-objective-benchmark/objective-swiss-benchmark.md",
        "badge": "",
        "phaseTitle": "Phase 5: v4 convergence",
        "statusLabel": "Useful but not submitted",
        "color": "#f2c94c",
        "parents": [
          "mybot_balanced_exploit_v3"
        ],
        "children": [],
        "rankBadges": [
          "combined #8",
          "6max #10",
          "9max #10"
        ]
      }
    },
    {
      "id": "mybot_anti_balanced_v2",
      "type": "routeNode",
      "position": {
        "x": 1850,
        "y": 272
      },
      "data": {
        "id": "mybot_anti_balanced_v2",
        "label": "mybot_anti_balanced_v2",
        "phase": "phase5",
        "route": "anti-balanced v2",
        "route_type": "anti-balanced v2",
        "status": "frozen",
        "kind": "bot",
        "added_logic": "more anti-balanced specialization",
        "avoided_logic": "broad Swiss robustness",
        "reason": "Failed/frozen because specialization did not generalize.",
        "best_known": "Poor objective Swiss median.",
        "report": "docs/research-source-docs/mybot-round-2-v4-report.md",
        "badge": "",
        "phaseTitle": "Phase 5: v4 convergence",
        "statusLabel": "Frozen / failed",
        "color": "#d62728",
        "parents": [
          "mybot_anti_balanced_v1"
        ],
        "children": [],
        "rankBadges": [
          "combined #20",
          "6max #19",
          "9max #19"
        ]
      }
    },
    {
      "id": "mybot_v5_candidate",
      "type": "routeNode",
      "position": {
        "x": 2210,
        "y": 88
      },
      "data": {
        "id": "mybot_v5_candidate",
        "label": "mybot_v5_candidate",
        "phase": "phase6",
        "route": "battle strong, Swiss weaker",
        "route_type": "battle strong, Swiss weaker",
        "status": "useful",
        "kind": "bot",
        "added_logic": "higher-EV draw and active pressure ideas",
        "avoided_logic": "not enough Swiss tail control",
        "reason": "Battle-royale strong but Swiss median/positive rate weaker.",
        "best_known": "objective Swiss combined #7.",
        "report": "docs/swiss-objective-benchmark/objective-swiss-benchmark.md",
        "badge": "",
        "phaseTitle": "Phase 6: v5 branches",
        "statusLabel": "Useful but not submitted",
        "color": "#f2c94c",
        "parents": [
          "mybot_stable_v4",
          "decision_v5_strong"
        ],
        "children": [],
        "rankBadges": [
          "combined #7",
          "6max #7",
          "9max #8"
        ]
      }
    },
    {
      "id": "mybot_v5_low_variance",
      "type": "routeNode",
      "position": {
        "x": 2210,
        "y": 180
      },
      "data": {
        "id": "mybot_v5_low_variance",
        "label": "mybot_v5_low_variance",
        "phase": "phase6",
        "route": "low variance attempt",
        "route_type": "low variance attempt",
        "status": "useful",
        "kind": "bot",
        "added_logic": "tighter weak steals and draw calls",
        "avoided_logic": "strong-draw aggression as-is",
        "reason": "Lower busts in places, but not enough EV.",
        "best_known": "objective Swiss combined #15.",
        "report": "docs/swiss-objective-benchmark/objective-swiss-benchmark.md",
        "badge": "",
        "phaseTitle": "Phase 6: v5 branches",
        "statusLabel": "Useful but not submitted",
        "color": "#f2c94c",
        "parents": [
          "mybot_stable_v4"
        ],
        "children": [],
        "rankBadges": [
          "combined #15",
          "6max #16",
          "9max #9"
        ]
      }
    },
    {
      "id": "mybot_v5_anti_balanced",
      "type": "routeNode",
      "position": {
        "x": 2210,
        "y": 272
      },
      "data": {
        "id": "mybot_v5_anti_balanced",
        "label": "mybot_v5_anti_balanced",
        "phase": "phase6",
        "route": "anti-balanced HU",
        "route_type": "anti-balanced HU",
        "status": "useful",
        "kind": "bot",
        "added_logic": "specialist heads-up anti-balanced adjustments",
        "avoided_logic": "broad final adoption",
        "reason": "Specialized branch; not robust enough as broad Swiss bot.",
        "best_known": "objective Swiss combined #9.",
        "report": "docs/swiss-objective-benchmark/objective-swiss-benchmark.md",
        "badge": "",
        "phaseTitle": "Phase 6: v5 branches",
        "statusLabel": "Useful but not submitted",
        "color": "#f2c94c",
        "parents": [
          "mybot_stable_v4"
        ],
        "children": [],
        "rankBadges": [
          "combined #9",
          "6max #5",
          "9max #11"
        ]
      }
    },
    {
      "id": "old_mybot_v_final",
      "type": "routeNode",
      "position": {
        "x": 2570,
        "y": 88
      },
      "data": {
        "id": "old_mybot_v_final",
        "label": "old mybot_v_final",
        "phase": "phase7",
        "route": "old final from stable_v4",
        "route_type": "old final from stable_v4",
        "status": "useful",
        "kind": "bot",
        "added_logic": "clean final packaging of stable_v4 direction",
        "avoided_logic": "broad final A/B/C merge",
        "reason": "Useful parent for endurance branches; replaced later.",
        "best_known": "Pre-endurance final candidate.",
        "report": "docs/research-source-docs/mybot-v-final-swiss-research.md",
        "badge": "",
        "phaseTitle": "Phase 7: Swiss final attempts",
        "statusLabel": "Useful but not submitted",
        "color": "#f2c94c",
        "parents": [
          "mybot_stable_v4"
        ],
        "children": [
          "mybot_final_pressure_v1",
          "mybot_final_potcontrol_v1",
          "mybot_final_drawdiscipline_v1"
        ],
        "rankBadges": []
      }
    },
    {
      "id": "mybot_v_final_a",
      "type": "routeNode",
      "position": {
        "x": 2570,
        "y": 180
      },
      "data": {
        "id": "mybot_v_final_a",
        "label": "mybot_v_final_a",
        "phase": "phase7",
        "route": "low-variance gates",
        "route_type": "low-variance gates",
        "status": "frozen",
        "kind": "bot",
        "added_logic": "light v5 low-variance gates",
        "avoided_logic": "v5 candidate draw aggression",
        "reason": "EV reduced too much.",
        "best_known": "Not enough objective Swiss score.",
        "report": "docs/research-source-docs/mybot-v-final-swiss-research.md",
        "badge": "",
        "phaseTitle": "Phase 7: Swiss final attempts",
        "statusLabel": "Frozen / failed",
        "color": "#d62728",
        "parents": [
          "mybot_stable_v4"
        ],
        "children": [],
        "rankBadges": [
          "combined #11",
          "6max #13",
          "9max #6"
        ]
      }
    },
    {
      "id": "mybot_v_final_b",
      "type": "routeNode",
      "position": {
        "x": 2570,
        "y": 272
      },
      "data": {
        "id": "mybot_v_final_b",
        "label": "mybot_v_final_b",
        "phase": "phase7",
        "route": "conservative endurance",
        "route_type": "conservative endurance",
        "status": "frozen",
        "kind": "bot",
        "added_logic": "stricter multiway and non-nut hand controls",
        "avoided_logic": "thin marginal calls",
        "reason": "Partial tail improvement, not enough EV.",
        "best_known": "Not selected.",
        "report": "docs/research-source-docs/mybot-v-final-swiss-research.md",
        "badge": "",
        "phaseTitle": "Phase 7: Swiss final attempts",
        "statusLabel": "Frozen / failed",
        "color": "#d62728",
        "parents": [
          "mybot_stable_v4"
        ],
        "children": [],
        "rankBadges": [
          "combined #14",
          "6max #14",
          "9max #15"
        ]
      }
    },
    {
      "id": "mybot_v_final_c",
      "type": "routeNode",
      "position": {
        "x": 2570,
        "y": 364
      },
      "data": {
        "id": "mybot_v_final_c",
        "label": "mybot_v_final_c",
        "phase": "phase7",
        "route": "high EV semi-bluff",
        "route_type": "high EV semi-bluff",
        "status": "useful",
        "kind": "bot",
        "added_logic": "very low-frequency semi-bluff under low pressure",
        "avoided_logic": "multiway wet-board air bluff",
        "reason": "9-max upside but 6-max instability.",
        "best_known": "objective Swiss combined #5, 9-max #4.",
        "report": "docs/swiss-objective-benchmark/objective-swiss-benchmark.md",
        "badge": "",
        "phaseTitle": "Phase 7: Swiss final attempts",
        "statusLabel": "Useful but not submitted",
        "color": "#f2c94c",
        "parents": [
          "mybot_stable_v4"
        ],
        "children": [],
        "rankBadges": [
          "combined #5",
          "6max #9",
          "9max #4"
        ]
      }
    },
    {
      "id": "mybot_final_pressure_v1",
      "type": "routeNode",
      "position": {
        "x": 2930,
        "y": 88
      },
      "data": {
        "id": "mybot_final_pressure_v1",
        "label": "mybot_final_pressure_v1",
        "phase": "phase8",
        "route": "turn/river pressure gate",
        "route_type": "turn/river pressure gate",
        "status": "useful",
        "kind": "bot",
        "added_logic": "tighter high-pressure one-pair and weak two-pair calls",
        "avoided_logic": "preflop and bluff changes",
        "reason": "9-max stress strong, not the 6-max final.",
        "best_known": "objective Swiss combined #12.",
        "report": "docs/research-source-docs/mybot-final-strong-table-endurance.md",
        "badge": "",
        "phaseTitle": "Phase 8: strong-table endurance",
        "statusLabel": "Useful but not submitted",
        "color": "#f2c94c",
        "parents": [
          "old_mybot_v_final"
        ],
        "children": [],
        "rankBadges": [
          "combined #12",
          "6max #6",
          "9max #14"
        ]
      }
    },
    {
      "id": "mybot_final_potcontrol_v1",
      "type": "routeNode",
      "position": {
        "x": 2930,
        "y": 180
      },
      "data": {
        "id": "mybot_final_potcontrol_v1",
        "label": "mybot_final_potcontrol_v1",
        "phase": "phase8",
        "route": "pot control",
        "route_type": "pot control",
        "status": "useful",
        "kind": "bot",
        "added_logic": "reduced thin value and marginal protection bets",
        "avoided_logic": "over-checking obvious value",
        "reason": "Improved but dominated.",
        "best_known": "objective Swiss combined #13.",
        "report": "docs/research-source-docs/mybot-final-strong-table-endurance.md",
        "badge": "",
        "phaseTitle": "Phase 8: strong-table endurance",
        "statusLabel": "Useful but not submitted",
        "color": "#f2c94c",
        "parents": [
          "old_mybot_v_final"
        ],
        "children": [],
        "rankBadges": [
          "combined #13",
          "6max #12",
          "9max #13"
        ]
      }
    },
    {
      "id": "mybot_final_drawdiscipline_v1",
      "type": "routeNode",
      "position": {
        "x": 2930,
        "y": 272
      },
      "data": {
        "id": "mybot_final_drawdiscipline_v1",
        "label": "mybot_final_drawdiscipline_v1",
        "phase": "phase8",
        "route": "high-pressure draw discipline",
        "route_type": "high-pressure draw discipline",
        "status": "strong",
        "kind": "bot",
        "added_logic": "stricter high-pressure non-nut draw calls",
        "avoided_logic": "new semi-bluff aggression",
        "reason": "Endurance winner and source of updated final.",
        "best_known": "objective Swiss 6-max #2, combined #4.",
        "report": "docs/research-source-docs/mybot-final-strong-table-endurance.md",
        "badge": "6-max #2",
        "phaseTitle": "Phase 8: strong-table endurance",
        "statusLabel": "Strong kept branch",
        "color": "#1f77b4",
        "parents": [
          "old_mybot_v_final",
          "decision_draw_final",
          "decision_objective_reopen"
        ],
        "children": [
          "mybot_v_final"
        ],
        "rankBadges": [
          "combined #4",
          "6max #2",
          "9max #5"
        ]
      }
    },
    {
      "id": "mybot_v_final",
      "type": "routeNode",
      "position": {
        "x": 3290,
        "y": 88
      },
      "data": {
        "id": "mybot_v_final",
        "label": "mybot_v_final",
        "phase": "phase9",
        "route": "current final candidate",
        "route_type": "current final candidate",
        "status": "current",
        "kind": "bot",
        "added_logic": "stable_v4 base updated with draw discipline",
        "avoided_logic": "range pressure, anti-balanced trap expansion, broad v5 aggression",
        "reason": "Current clean final; objective Swiss combined #2.",
        "best_known": "objective Swiss combined #2, 6-max #4, 9-max #2.",
        "report": "docs/swiss-objective-benchmark/objective-swiss-benchmark.md",
        "badge": "combined #2",
        "phaseTitle": "Phase 9: current candidates",
        "statusLabel": "Current final / active submit candidate",
        "color": "#2ca02c",
        "parents": [
          "mybot_final_drawdiscipline_v1",
          "mybot_stable_v4",
          "decision_draw_final",
          "decision_objective_reopen"
        ],
        "children": [],
        "rankBadges": [
          "combined #2",
          "6max #4",
          "9max #2"
        ]
      }
    },
    {
      "id": "hu_tests",
      "type": "routeNode",
      "position": {
        "x": 3650,
        "y": 88
      },
      "data": {
        "id": "hu_tests",
        "label": "hu_tests",
        "phase": "phase_test",
        "route": "HU tests",
        "route_type": "HU tests",
        "status": "test",
        "kind": "test",
        "added_logic": "",
        "avoided_logic": "",
        "reason": "Per-route heads-up checks against references.",
        "best_known": "",
        "report": "",
        "badge": "",
        "phaseTitle": "Evaluation and decisions",
        "statusLabel": "Test framework / decision stage",
        "color": "#7e57c2",
        "parents": [],
        "children": [
          "mybot_anti_balanced_v1"
        ],
        "rankBadges": []
      }
    },
    {
      "id": "mixed_table",
      "type": "routeNode",
      "position": {
        "x": 3650,
        "y": 180
      },
      "data": {
        "id": "mixed_table",
        "label": "mixed_table",
        "phase": "phase_test",
        "route": "mixed table",
        "route_type": "mixed table",
        "status": "test",
        "kind": "test",
        "added_logic": "",
        "avoided_logic": "",
        "reason": "9-player mixed-table stress tests.",
        "best_known": "",
        "report": "",
        "badge": "",
        "phaseTitle": "Evaluation and decisions",
        "statusLabel": "Test framework / decision stage",
        "color": "#7e57c2",
        "parents": [],
        "children": [
          "mybot_value_risk_v3"
        ],
        "rankBadges": []
      }
    },
    {
      "id": "battle_royale",
      "type": "routeNode",
      "position": {
        "x": 3650,
        "y": 272
      },
      "data": {
        "id": "battle_royale",
        "label": "battle_royale",
        "phase": "phase_test",
        "route": "battle royale",
        "route_type": "battle royale",
        "status": "test",
        "kind": "test",
        "added_logic": "",
        "avoided_logic": "",
        "reason": "Large rotating pool, high-EV signal.",
        "best_known": "",
        "report": "",
        "badge": "",
        "phaseTitle": "Evaluation and decisions",
        "statusLabel": "Test framework / decision stage",
        "color": "#7e57c2",
        "parents": [],
        "children": [
          "decision_v5_strong"
        ],
        "rankBadges": []
      }
    },
    {
      "id": "swiss_simulator",
      "type": "routeNode",
      "position": {
        "x": 3650,
        "y": 364
      },
      "data": {
        "id": "swiss_simulator",
        "label": "swiss_simulator",
        "phase": "phase_test",
        "route": "Swiss simulator",
        "route_type": "Swiss simulator",
        "status": "test",
        "kind": "test",
        "added_logic": "",
        "avoided_logic": "",
        "reason": "Qualifier-style cumulative-delta ranking.",
        "best_known": "",
        "report": "",
        "badge": "",
        "phaseTitle": "Evaluation and decisions",
        "statusLabel": "Test framework / decision stage",
        "color": "#7e57c2",
        "parents": [],
        "children": [
          "decision_stable_base"
        ],
        "rankBadges": []
      }
    },
    {
      "id": "sixmax_swiss",
      "type": "routeNode",
      "position": {
        "x": 3650,
        "y": 456
      },
      "data": {
        "id": "sixmax_swiss",
        "label": "sixmax_swiss",
        "phase": "phase_test",
        "route": "6-max Swiss",
        "route_type": "6-max Swiss",
        "status": "test",
        "kind": "test",
        "added_logic": "",
        "avoided_logic": "",
        "reason": "Short-handed qualifier proxy.",
        "best_known": "",
        "report": "",
        "badge": "",
        "phaseTitle": "Evaluation and decisions",
        "statusLabel": "Test framework / decision stage",
        "color": "#7e57c2",
        "parents": [],
        "children": [
          "decision_stable_base"
        ],
        "rankBadges": []
      }
    },
    {
      "id": "ninemax_stress",
      "type": "routeNode",
      "position": {
        "x": 3650,
        "y": 548
      },
      "data": {
        "id": "ninemax_stress",
        "label": "ninemax_stress",
        "phase": "phase_test",
        "route": "9-max stress",
        "route_type": "9-max stress",
        "status": "test",
        "kind": "test",
        "added_logic": "",
        "avoided_logic": "",
        "reason": "Full-ring pressure and tail-risk test.",
        "best_known": "",
        "report": "",
        "badge": "",
        "phaseTitle": "Evaluation and decisions",
        "statusLabel": "Test framework / decision stage",
        "color": "#7e57c2",
        "parents": [],
        "children": [
          "decision_draw_final"
        ],
        "rankBadges": []
      }
    },
    {
      "id": "strong_table_endurance",
      "type": "routeNode",
      "position": {
        "x": 3650,
        "y": 640
      },
      "data": {
        "id": "strong_table_endurance",
        "label": "strong_table_endurance",
        "phase": "phase_test",
        "route": "strong-table endurance",
        "route_type": "strong-table endurance",
        "status": "test",
        "kind": "test",
        "added_logic": "",
        "avoided_logic": "",
        "reason": "Promotion/collapse endurance study.",
        "best_known": "",
        "report": "",
        "badge": "",
        "phaseTitle": "Evaluation and decisions",
        "statusLabel": "Test framework / decision stage",
        "color": "#7e57c2",
        "parents": [],
        "children": [
          "decision_draw_final"
        ],
        "rankBadges": []
      }
    },
    {
      "id": "objective_swiss_benchmark",
      "type": "routeNode",
      "position": {
        "x": 3650,
        "y": 732
      },
      "data": {
        "id": "objective_swiss_benchmark",
        "label": "objective_swiss_benchmark",
        "phase": "phase_test",
        "route": "objective Swiss benchmark",
        "route_type": "objective Swiss benchmark",
        "status": "test",
        "kind": "test",
        "added_logic": "",
        "avoided_logic": "",
        "reason": "79 successful Swiss runs, 1.58M hands, 100% pair coverage.",
        "best_known": "",
        "report": "",
        "badge": "",
        "phaseTitle": "Evaluation and decisions",
        "statusLabel": "Test framework / decision stage",
        "color": "#7e57c2",
        "parents": [],
        "children": [
          "decision_objective_reopen"
        ],
        "rankBadges": []
      }
    },
    {
      "id": "decision_v5_strong",
      "type": "routeNode",
      "position": {
        "x": 3650,
        "y": 824
      },
      "data": {
        "id": "decision_v5_strong",
        "label": "decision_v5_strong",
        "phase": "phase_test",
        "route": "v5 looked strong",
        "route_type": "v5 looked strong",
        "status": "test",
        "kind": "decision",
        "added_logic": "",
        "avoided_logic": "",
        "reason": "Battle royale favored v5 candidate before Swiss re-evaluation.",
        "best_known": "",
        "report": "",
        "badge": "",
        "phaseTitle": "Evaluation and decisions",
        "statusLabel": "Test framework / decision stage",
        "color": "#7e57c2",
        "parents": [
          "battle_royale"
        ],
        "children": [
          "mybot_v5_candidate"
        ],
        "rankBadges": []
      }
    },
    {
      "id": "decision_stable_base",
      "type": "routeNode",
      "position": {
        "x": 3650,
        "y": 916
      },
      "data": {
        "id": "decision_stable_base",
        "label": "decision_stable_base",
        "phase": "phase_test",
        "route": "stable_v4 became base",
        "route_type": "stable_v4 became base",
        "status": "test",
        "kind": "decision",
        "added_logic": "",
        "avoided_logic": "",
        "reason": "Swiss simulator changed recommendation toward stability.",
        "best_known": "",
        "report": "",
        "badge": "",
        "phaseTitle": "Evaluation and decisions",
        "statusLabel": "Test framework / decision stage",
        "color": "#7e57c2",
        "parents": [
          "swiss_simulator",
          "sixmax_swiss"
        ],
        "children": [
          "mybot_stable_v4"
        ],
        "rankBadges": []
      }
    },
    {
      "id": "decision_draw_final",
      "type": "routeNode",
      "position": {
        "x": 3650,
        "y": 1008
      },
      "data": {
        "id": "decision_draw_final",
        "label": "decision_draw_final",
        "phase": "phase_test",
        "route": "drawdiscipline updated final",
        "route_type": "drawdiscipline updated final",
        "status": "test",
        "kind": "decision",
        "added_logic": "",
        "avoided_logic": "",
        "reason": "Endurance study selected stricter draw calls.",
        "best_known": "",
        "report": "",
        "badge": "",
        "phaseTitle": "Evaluation and decisions",
        "statusLabel": "Test framework / decision stage",
        "color": "#7e57c2",
        "parents": [
          "strong_table_endurance",
          "ninemax_stress"
        ],
        "children": [
          "mybot_final_drawdiscipline_v1",
          "mybot_v_final"
        ],
        "rankBadges": []
      }
    },
    {
      "id": "decision_objective_reopen",
      "type": "routeNode",
      "position": {
        "x": 3650,
        "y": 1100
      },
      "data": {
        "id": "decision_objective_reopen",
        "label": "decision_objective_reopen",
        "phase": "phase_test",
        "route": "objective comparison reopened",
        "route_type": "objective comparison reopened",
        "status": "test",
        "kind": "decision",
        "added_logic": "",
        "avoided_logic": "",
        "reason": "Objective benchmark put value_risk_v3 #1 and final #2.",
        "best_known": "",
        "report": "",
        "badge": "",
        "phaseTitle": "Evaluation and decisions",
        "statusLabel": "Test framework / decision stage",
        "color": "#7e57c2",
        "parents": [
          "objective_swiss_benchmark"
        ],
        "children": [
          "mybot_value_risk_v3",
          "mybot_v_final",
          "mybot_stable_v4",
          "mybot_final_drawdiscipline_v1"
        ],
        "rankBadges": []
      }
    }
  ],
  "phaseNodes": [
    {
      "id": "phase::phase0",
      "type": "phase",
      "position": {
        "x": 28,
        "y": 18
      },
      "data": {
        "label": "Phase 0: Official references"
      },
      "style": {
        "width": 342,
        "height": 572
      },
      "selectable": false,
      "draggable": false
    },
    {
      "id": "phase::phase1",
      "type": "phase",
      "position": {
        "x": 388,
        "y": 18
      },
      "data": {
        "label": "Phase 1: Logic suite / A-J concepts"
      },
      "style": {
        "width": 342,
        "height": 1124
      },
      "selectable": false,
      "draggable": false
    },
    {
      "id": "phase::phase2",
      "type": "phase",
      "position": {
        "x": 748,
        "y": 18
      },
      "data": {
        "label": "Phase 2: Original mybot"
      },
      "style": {
        "width": 342,
        "height": 220
      },
      "selectable": false,
      "draggable": false
    },
    {
      "id": "phase::phase3",
      "type": "phase",
      "position": {
        "x": 1108,
        "y": 18
      },
      "data": {
        "label": "Phase 3: v2 route exploration"
      },
      "style": {
        "width": 342,
        "height": 572
      },
      "selectable": false,
      "draggable": false
    },
    {
      "id": "phase::phase4",
      "type": "phase",
      "position": {
        "x": 1468,
        "y": 18
      },
      "data": {
        "label": "Phase 4: v3 routes"
      },
      "style": {
        "width": 342,
        "height": 572
      },
      "selectable": false,
      "draggable": false
    },
    {
      "id": "phase::phase5",
      "type": "phase",
      "position": {
        "x": 1828,
        "y": 18
      },
      "data": {
        "label": "Phase 5: v4 convergence"
      },
      "style": {
        "width": 342,
        "height": 388
      },
      "selectable": false,
      "draggable": false
    },
    {
      "id": "phase::phase6",
      "type": "phase",
      "position": {
        "x": 2188,
        "y": 18
      },
      "data": {
        "label": "Phase 6: v5 branches"
      },
      "style": {
        "width": 342,
        "height": 388
      },
      "selectable": false,
      "draggable": false
    },
    {
      "id": "phase::phase7",
      "type": "phase",
      "position": {
        "x": 2548,
        "y": 18
      },
      "data": {
        "label": "Phase 7: Swiss final attempts"
      },
      "style": {
        "width": 342,
        "height": 480
      },
      "selectable": false,
      "draggable": false
    },
    {
      "id": "phase::phase8",
      "type": "phase",
      "position": {
        "x": 2908,
        "y": 18
      },
      "data": {
        "label": "Phase 8: strong-table endurance"
      },
      "style": {
        "width": 342,
        "height": 388
      },
      "selectable": false,
      "draggable": false
    },
    {
      "id": "phase::phase9",
      "type": "phase",
      "position": {
        "x": 3268,
        "y": 18
      },
      "data": {
        "label": "Phase 9: current candidates"
      },
      "style": {
        "width": 342,
        "height": 220
      },
      "selectable": false,
      "draggable": false
    },
    {
      "id": "phase::phase_test",
      "type": "phase",
      "position": {
        "x": 3628,
        "y": 18
      },
      "data": {
        "label": "Evaluation and decisions"
      },
      "style": {
        "width": 342,
        "height": 1216
      },
      "selectable": false,
      "draggable": false
    }
  ],
  "edges": [
    {
      "id": "mybot->mybot_value_v2:0",
      "source": "mybot",
      "target": "mybot_value_v2",
      "label": "copied from; value route",
      "type": "smoothstep"
    },
    {
      "id": "mybot->mybot_risk_v2:1",
      "source": "mybot",
      "target": "mybot_risk_v2",
      "label": "copied from; risk route",
      "type": "smoothstep"
    },
    {
      "id": "mybot->mybot_balanced_v2:2",
      "source": "mybot",
      "target": "mybot_balanced_v2",
      "label": "copied from; balanced route",
      "type": "smoothstep"
    },
    {
      "id": "mybot->mybot_exploit_v2:3",
      "source": "mybot",
      "target": "mybot_exploit_v2",
      "label": "copied from; exploit route",
      "type": "smoothstep"
    },
    {
      "id": "mybot->mybot_range_v2:4",
      "source": "mybot",
      "target": "mybot_range_v2",
      "label": "copied from; range route",
      "type": "smoothstep"
    },
    {
      "id": "logic_value->mybot_value_v2:5",
      "source": "logic_value",
      "target": "mybot_value_v2",
      "label": "inspired value/protection",
      "type": "smoothstep"
    },
    {
      "id": "logic_texture->mybot_value_v2:6",
      "source": "logic_texture",
      "target": "mybot_value_v2",
      "label": "added texture sizing",
      "type": "smoothstep"
    },
    {
      "id": "logic_risk->mybot_risk_v2:7",
      "source": "logic_risk",
      "target": "mybot_risk_v2",
      "label": "inspired risk gates",
      "type": "smoothstep"
    },
    {
      "id": "logic_balanced->mybot_balanced_v2:8",
      "source": "logic_balanced",
      "target": "mybot_balanced_v2",
      "label": "mixed frequency idea",
      "type": "smoothstep"
    },
    {
      "id": "logic_bluff->mybot_balanced_v2:9",
      "source": "logic_bluff",
      "target": "mybot_balanced_v2",
      "label": "semi-bluff idea",
      "type": "smoothstep"
    },
    {
      "id": "logic_exploit->mybot_exploit_v2:10",
      "source": "logic_exploit",
      "target": "mybot_exploit_v2",
      "label": "profile idea",
      "type": "smoothstep"
    },
    {
      "id": "logic_range->mybot_range_v2:11",
      "source": "logic_range",
      "target": "mybot_range_v2",
      "label": "range pressure idea",
      "type": "smoothstep"
    },
    {
      "id": "mybot_value_v2->mybot_v3_core:12",
      "source": "mybot_value_v2",
      "target": "mybot_v3_core",
      "label": "merged value",
      "type": "smoothstep"
    },
    {
      "id": "mybot_risk_v2->mybot_v3_core:13",
      "source": "mybot_risk_v2",
      "target": "mybot_v3_core",
      "label": "merged risk",
      "type": "smoothstep"
    },
    {
      "id": "mybot_balanced_v2->mybot_v3_core:14",
      "source": "mybot_balanced_v2",
      "target": "mybot_v3_core",
      "label": "merged balanced",
      "type": "smoothstep"
    },
    {
      "id": "mybot_exploit_v2->mybot_v3_core:15",
      "source": "mybot_exploit_v2",
      "target": "mybot_v3_core",
      "label": "merged exploit",
      "type": "smoothstep"
    },
    {
      "id": "mybot_value_v2->mybot_value_risk_v3:16",
      "source": "mybot_value_v2",
      "target": "mybot_value_risk_v3",
      "label": "merged value+risk",
      "type": "smoothstep"
    },
    {
      "id": "mybot_risk_v2->mybot_value_risk_v3:17",
      "source": "mybot_risk_v2",
      "target": "mybot_value_risk_v3",
      "label": "merged value+risk",
      "type": "smoothstep"
    },
    {
      "id": "mybot_balanced_v2->mybot_balanced_exploit_v3:18",
      "source": "mybot_balanced_v2",
      "target": "mybot_balanced_exploit_v3",
      "label": "merged balanced+exploit",
      "type": "smoothstep"
    },
    {
      "id": "mybot_exploit_v2->mybot_balanced_exploit_v3:19",
      "source": "mybot_exploit_v2",
      "target": "mybot_balanced_exploit_v3",
      "label": "merged balanced+exploit",
      "type": "smoothstep"
    },
    {
      "id": "mybot_range_v2->mybot_range_light_v3:20",
      "source": "mybot_range_v2",
      "target": "mybot_range_light_v3",
      "label": "lighter range pressure",
      "type": "smoothstep"
    },
    {
      "id": "logic_balanced->mybot_anti_balanced_v1:21",
      "source": "logic_balanced",
      "target": "mybot_anti_balanced_v1",
      "label": "anti-balanced target",
      "type": "smoothstep"
    },
    {
      "id": "mybot_value_risk_v3->mybot_stable_v4:22",
      "source": "mybot_value_risk_v3",
      "target": "mybot_stable_v4",
      "label": "Swiss selected",
      "type": "smoothstep"
    },
    {
      "id": "mybot_balanced_exploit_v3->mybot_v4_high_ev_guarded:23",
      "source": "mybot_balanced_exploit_v3",
      "target": "mybot_v4_high_ev_guarded",
      "label": "guarded high EV",
      "type": "smoothstep"
    },
    {
      "id": "mybot_anti_balanced_v1->mybot_anti_balanced_v2:24",
      "source": "mybot_anti_balanced_v1",
      "target": "mybot_anti_balanced_v2",
      "label": "specialist iteration",
      "type": "smoothstep"
    },
    {
      "id": "mybot_stable_v4->mybot_v5_candidate:25",
      "source": "mybot_stable_v4",
      "target": "mybot_v5_candidate",
      "label": "higher-EV branch",
      "type": "smoothstep"
    },
    {
      "id": "mybot_stable_v4->mybot_v5_low_variance:26",
      "source": "mybot_stable_v4",
      "target": "mybot_v5_low_variance",
      "label": "low-variance branch",
      "type": "smoothstep"
    },
    {
      "id": "mybot_stable_v4->mybot_v5_anti_balanced:27",
      "source": "mybot_stable_v4",
      "target": "mybot_v5_anti_balanced",
      "label": "anti-balanced branch",
      "type": "smoothstep"
    },
    {
      "id": "mybot_stable_v4->old_mybot_v_final:28",
      "source": "mybot_stable_v4",
      "target": "old_mybot_v_final",
      "label": "copied final base",
      "type": "smoothstep"
    },
    {
      "id": "mybot_stable_v4->mybot_v_final_a:29",
      "source": "mybot_stable_v4",
      "target": "mybot_v_final_a",
      "label": "low-variance gates",
      "type": "smoothstep"
    },
    {
      "id": "mybot_stable_v4->mybot_v_final_b:30",
      "source": "mybot_stable_v4",
      "target": "mybot_v_final_b",
      "label": "conservative endurance",
      "type": "smoothstep"
    },
    {
      "id": "mybot_stable_v4->mybot_v_final_c:31",
      "source": "mybot_stable_v4",
      "target": "mybot_v_final_c",
      "label": "low-frequency semi-bluff",
      "type": "smoothstep"
    },
    {
      "id": "old_mybot_v_final->mybot_final_pressure_v1:32",
      "source": "old_mybot_v_final",
      "target": "mybot_final_pressure_v1",
      "label": "pressure gate study",
      "type": "smoothstep"
    },
    {
      "id": "old_mybot_v_final->mybot_final_potcontrol_v1:33",
      "source": "old_mybot_v_final",
      "target": "mybot_final_potcontrol_v1",
      "label": "pot-control study",
      "type": "smoothstep"
    },
    {
      "id": "old_mybot_v_final->mybot_final_drawdiscipline_v1:34",
      "source": "old_mybot_v_final",
      "target": "mybot_final_drawdiscipline_v1",
      "label": "draw-discipline study",
      "type": "smoothstep"
    },
    {
      "id": "mybot_final_drawdiscipline_v1->mybot_v_final:35",
      "source": "mybot_final_drawdiscipline_v1",
      "target": "mybot_v_final",
      "label": "endurance updated",
      "type": "smoothstep"
    },
    {
      "id": "mybot_stable_v4->mybot_v_final:36",
      "source": "mybot_stable_v4",
      "target": "mybot_v_final",
      "label": "stable base retained",
      "type": "smoothstep"
    },
    {
      "id": "battle_royale->decision_v5_strong:37",
      "source": "battle_royale",
      "target": "decision_v5_strong",
      "label": "battle result",
      "type": "smoothstep"
    },
    {
      "id": "decision_v5_strong->mybot_v5_candidate:38",
      "source": "decision_v5_strong",
      "target": "mybot_v5_candidate",
      "label": "looked strong",
      "type": "smoothstep"
    },
    {
      "id": "swiss_simulator->decision_stable_base:39",
      "source": "swiss_simulator",
      "target": "decision_stable_base",
      "label": "Swiss changed decision",
      "type": "smoothstep"
    },
    {
      "id": "sixmax_swiss->decision_stable_base:40",
      "source": "sixmax_swiss",
      "target": "decision_stable_base",
      "label": "6-max signal",
      "type": "smoothstep"
    },
    {
      "id": "decision_stable_base->mybot_stable_v4:41",
      "source": "decision_stable_base",
      "target": "mybot_stable_v4",
      "label": "became base",
      "type": "smoothstep"
    },
    {
      "id": "strong_table_endurance->decision_draw_final:42",
      "source": "strong_table_endurance",
      "target": "decision_draw_final",
      "label": "collapse study",
      "type": "smoothstep"
    },
    {
      "id": "ninemax_stress->decision_draw_final:43",
      "source": "ninemax_stress",
      "target": "decision_draw_final",
      "label": "9-max stress check",
      "type": "smoothstep"
    },
    {
      "id": "decision_draw_final->mybot_final_drawdiscipline_v1:44",
      "source": "decision_draw_final",
      "target": "mybot_final_drawdiscipline_v1",
      "label": "endurance winner",
      "type": "smoothstep"
    },
    {
      "id": "decision_draw_final->mybot_v_final:45",
      "source": "decision_draw_final",
      "target": "mybot_v_final",
      "label": "updated final",
      "type": "smoothstep"
    },
    {
      "id": "objective_swiss_benchmark->decision_objective_reopen:46",
      "source": "objective_swiss_benchmark",
      "target": "decision_objective_reopen",
      "label": "100% pair coverage",
      "type": "smoothstep"
    },
    {
      "id": "decision_objective_reopen->mybot_value_risk_v3:47",
      "source": "decision_objective_reopen",
      "target": "mybot_value_risk_v3",
      "label": "combined #1",
      "type": "smoothstep"
    },
    {
      "id": "decision_objective_reopen->mybot_v_final:48",
      "source": "decision_objective_reopen",
      "target": "mybot_v_final",
      "label": "combined #2",
      "type": "smoothstep"
    },
    {
      "id": "decision_objective_reopen->mybot_stable_v4:49",
      "source": "decision_objective_reopen",
      "target": "mybot_stable_v4",
      "label": "6-max #1",
      "type": "smoothstep"
    },
    {
      "id": "decision_objective_reopen->mybot_final_drawdiscipline_v1:50",
      "source": "decision_objective_reopen",
      "target": "mybot_final_drawdiscipline_v1",
      "label": "6-max #2",
      "type": "smoothstep"
    },
    {
      "id": "hu_tests->mybot_anti_balanced_v1:51",
      "source": "hu_tests",
      "target": "mybot_anti_balanced_v1",
      "label": "anti-balanced diagnosis",
      "type": "smoothstep"
    },
    {
      "id": "mixed_table->mybot_value_risk_v3:52",
      "source": "mixed_table",
      "target": "mybot_value_risk_v3",
      "label": "stable mixed signal",
      "type": "smoothstep"
    }
  ]
};
