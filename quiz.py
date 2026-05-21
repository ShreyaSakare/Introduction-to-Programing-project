"""
=============================================================
  GlowScore — Skin & Hair Health Assessment
  Introduction to Programming — Final Project
=============================================================
  Topic: Skincare & Haircare
  
  How to run:
      python quiz.py          → command-line version
      python quiz.py --web    → launch web UI (opens browser)
      
  What it does:
      1. Asks user to choose Skincare or Haircare mode
      2. Asks 16 questions across 4 scales
      3. Scores answers across 6 dimensions:
           Hydra    — Hydration level
           React    — Reactivity / sensitivity
           Env      — Environmental protection
           Cell     — Cellular repair / sleep
           Nourish  — Nutrition & internal health
           Routine  — Routine discipline
      4. Calculates overall GlowScore (0–100)
      5. Rates skin/hair quality (Poor → Elite)
      6. Gives personalised diet + exercise recommendations
=============================================================
"""

import json
import os
import sys
import http.server
import webbrowser
import threading

# ─────────────────────────────────────────────────────────────
#  SECTION 1 — DATA: QUESTIONS & WEIGHTS
#  Data types: dict, list, tuple, int
# ─────────────────────────────────────────────────────────────

# Six scoring dimensions — dict of str → int (starts at 0)
DIMENSIONS = {
    "Hydra":   0,   # Hydration
    "React":   0,   # Reactivity / sensitivity
    "Env":     0,   # Environmental protection
    "Cell":    0,   # Cellular repair
    "Nourish": 0,   # Nutrition
    "Routine": 0,   # Routine discipline
}

# Dimension display names and descriptions
DIM_META = {
    "Hydra":   {"label": "Hydration",      "icon": "💧", "desc": "How well your skin/hair retains moisture"},
    "React":   {"label": "Reactivity",     "icon": "🌡️", "desc": "Sensitivity and inflammation levels"},
    "Env":     {"label": "Environment",    "icon": "🌿", "desc": "Protection from external aggressors"},
    "Cell":    {"label": "Cell Repair",    "icon": "🔬", "desc": "Sleep, stress & cellular regeneration"},
    "Nourish": {"label": "Nutrition",      "icon": "🥗", "desc": "Internal nourishment & diet quality"},
    "Routine": {"label": "Routine",        "icon": "✨", "desc": "Consistency and discipline of care routine"},
}

# ── All 4 scales × 4 questions each ──────────────────────────
# Structure: list of dicts with scale name, question, and 4 options
# Each option: {"text": str, "weights": {dim: int, ...}}

QUESTIONS = [
    # ── SCALE 1: THE CANVAS (Genetics & Baseline) ──
    {
        "scale": "The Canvas",
        "scale_sub": "Genetics & Baseline",
        "id": "1.1",
        "text": "Describe your skin by midday.",
        "options": [
            {"text": "Greasy / Shiny",        "weights": {"Hydra": +2, "React": -1}},
            {"text": "Tight / Flaky",          "weights": {"Hydra": -4, "React": -2}},
            {"text": "Comfortable & Balanced", "weights": {"Hydra": +4, "React": +2}},
            {"text": "Red / Flushed",          "weights": {"React": -4}},
        ]
    },
    {
        "scale": "The Canvas",
        "scale_sub": "Genetics & Baseline",
        "id": "1.2",
        "text": "How does your scalp feel 2 days post-wash?",
        "options": [
            {"text": "Heavy / Oily",           "weights": {"Hydra": +1}},
            {"text": "Itchy / Flaky",          "weights": {"React": -3, "Hydra": -2}},
            {"text": "Normal & comfortable",   "weights": {"Hydra": +3}},
            {"text": "Dry / Brittle ends",     "weights": {"Hydra": -3, "Cell": -1}},
        ]
    },
    {
        "scale": "The Canvas",
        "scale_sub": "Genetics & Baseline",
        "id": "1.3",
        "text": "How does your skin react to sun exposure?",
        "options": [
            {"text": "Burns immediately",      "weights": {"Env": -3, "React": -3}},
            {"text": "Tans easily",            "weights": {"Env": +2, "Cell": +1}},
            {"text": "Breaks out / Sweats",    "weights": {"React": -2}},
            {"text": "Gets freckles / spots",  "weights": {"Cell": -2}},
        ]
    },
    {
        "scale": "The Canvas",
        "scale_sub": "Genetics & Baseline",
        "id": "1.4",
        "text": "What is your natural hair texture?",
        "options": [
            {"text": "Fine & Straight",        "weights": {"Env": -1}},
            {"text": "Thick & Coarse",         "weights": {"Env": +2}},
            {"text": "Curly & Coily",          "weights": {"Hydra": -3}},
            {"text": "Chemically Bleached",    "weights": {"Cell": -4, "Hydra": -3}},
        ]
    },

    # ── SCALE 2: THE ELEMENTS (Environment) ──
    {
        "scale": "The Elements",
        "scale_sub": "Environment & Climate",
        "id": "2.1",
        "text": "What is your primary daily climate?",
        "options": [
            {"text": "Hot & Humid",            "weights": {"Hydra": +2, "React": -1}},
            {"text": "Cold & Dry",             "weights": {"Hydra": -4, "Env": -2}},
            {"text": "Urban / Polluted",       "weights": {"Env": -4, "Cell": -2}},
            {"text": "AC-heavy / Indoors",     "weights": {"Hydra": -3, "Env": -1}},
        ]
    },
    {
        "scale": "The Elements",
        "scale_sub": "Environment & Climate",
        "id": "2.2",
        "text": "What is the water quality in your city?",
        "options": [
            {"text": "Hard (leaves scale)",    "weights": {"React": -3, "Hydra": -2}},
            {"text": "Soft (slippery feel)",   "weights": {"Hydra": +2}},
            {"text": "I use a shower filter",  "weights": {"Env": +4, "Routine": +3}},
            {"text": "I don't know",           "weights": {"Routine": -1}},
        ]
    },
    {
        "scale": "The Elements",
        "scale_sub": "Environment & Climate",
        "id": "2.3",
        "text": "Daily screen time (blue light exposure)?",
        "options": [
            {"text": "10+ hours",              "weights": {"Env": -3, "Cell": -2}},
            {"text": "5–9 hours",              "weights": {"Env": -1}},
            {"text": "Minimal (under 4)",      "weights": {"Cell": +2, "Env": +2}},
            {"text": "I use blue-light blocks","weights": {"Env": +3, "Routine": +2}},
        ]
    },
    {
        "scale": "The Elements",
        "scale_sub": "Environment & Climate",
        "id": "2.4",
        "text": "Sunscreen application habits?",
        "options": [
            {"text": "Religious & reapply",    "weights": {"Env": +5, "Routine": +4}},
            {"text": "Once in the morning",    "weights": {"Env": +2, "Routine": +2}},
            {"text": "Only at the beach",      "weights": {"Env": -3, "Routine": -2}},
            {"text": "Never",                  "weights": {"Env": -5, "Routine": -4}},
        ]
    },

    # ── SCALE 3: THE FUEL (Lifestyle & Diet) ──
    {
        "scale": "The Fuel",
        "scale_sub": "Lifestyle & Diet",
        "id": "3.1",
        "text": "Average sleep quality?",
        "options": [
            {"text": "8+ hours, deep sleep",   "weights": {"Cell": +5, "Nourish": +2}},
            {"text": "6–7 hours, wake tired",  "weights": {"Cell": -1}},
            {"text": "Broken / Insomnia",      "weights": {"Cell": -4, "React": -2}},
            {"text": "Less than 5 hours",      "weights": {"Cell": -5, "Nourish": -3}},
        ]
    },
    {
        "scale": "The Fuel",
        "scale_sub": "Lifestyle & Diet",
        "id": "3.2",
        "text": "Daily liquid intake?",
        "options": [
            {"text": "3L+ mostly water",       "weights": {"Hydra": +5, "Nourish": +3}},
            {"text": "Mostly coffee / tea",    "weights": {"Hydra": -2, "Nourish": -1}},
            {"text": "Mix of water & sugary",  "weights": {"Nourish": -3, "React": -2}},
            {"text": "Barely drink liquids",   "weights": {"Hydra": -5, "Cell": -3}},
        ]
    },
    {
        "scale": "The Fuel",
        "scale_sub": "Lifestyle & Diet",
        "id": "3.3",
        "text": "Primary dietary focus?",
        "options": [
            {"text": "Whole foods & greens",   "weights": {"Nourish": +5, "Cell": +3}},
            {"text": "High protein & dairy",   "weights": {"React": -2, "Nourish": +2}},
            {"text": "Fast food & sugar heavy","weights": {"Nourish": -4, "React": -3}},
            {"text": "Balanced / Average",     "weights": {"Nourish": +1}},
        ]
    },
    {
        "scale": "The Fuel",
        "scale_sub": "Lifestyle & Diet",
        "id": "3.4",
        "text": "Current stress levels?",
        "options": [
            {"text": "Zen and relaxed",        "weights": {"Cell": +4, "React": +3}},
            {"text": "Manageable",             "weights": {"Cell": +1}},
            {"text": "High but surviving",     "weights": {"Cell": -2, "React": -2}},
            {"text": "Total burnout",          "weights": {"Cell": -5, "React": -4}},
        ]
    },

    # ── SCALE 4: THE RITUAL (Routine Discipline) ──
    {
        "scale": "The Ritual",
        "scale_sub": "Routine Discipline",
        "id": "4.1",
        "text": "Current skincare / haircare routine?",
        "options": [
            {"text": "5+ steps (toners, serums)","weights": {"Routine": +5, "Hydra": +3}},
            {"text": "Cleanse & moisturise",    "weights": {"Routine": +2, "Hydra": +1}},
            {"text": "Just a splash of water",  "weights": {"Routine": -3, "Env": -2}},
            {"text": "Highly inconsistent",     "weights": {"Routine": -4, "React": -1}},
        ]
    },
    {
        "scale": "The Ritual",
        "scale_sub": "Routine Discipline",
        "id": "4.2",
        "text": "Approach to active ingredients (Retinol, Acids)?",
        "options": [
            {"text": "Skin cycling (careful)",  "weights": {"Routine": +4, "Cell": +3}},
            {"text": "Layer everything on",     "weights": {"React": -4, "Cell": +1}},
            {"text": "Afraid to use them",      "weights": {"React": +2, "Cell": -2}},
            {"text": "What are actives?",       "weights": {"Routine": -2}},
        ]
    },
    {
        "scale": "The Ritual",
        "scale_sub": "Routine Discipline",
        "id": "4.3",
        "text": "Daily hair styling habits?",
        "options": [
            {"text": "Daily heat tools",        "weights": {"Hydra": -4, "Env": -3}},
            {"text": "Air dry / Natural",       "weights": {"Hydra": +2, "Env": +1}},
            {"text": "Heavy gels / sprays",     "weights": {"React": -2, "Routine": +1}},
            {"text": "Protective styles",       "weights": {"Env": +3, "Hydra": +2}},
        ]
    },
    {
        "scale": "The Ritual",
        "scale_sub": "Routine Discipline",
        "id": "4.4",
        "text": "Time willing to spend on care daily?",
        "options": [
            {"text": "15+ minutes",             "weights": {"Routine": +5}},
            {"text": "5 minutes max",           "weights": {"Routine": +2}},
            {"text": "1 minute (wash & go)",    "weights": {"Routine": -3}},
            {"text": "Weekend deep care only",  "weights": {"Routine": -1, "Cell": +1}},
        ]
    },
]


# ─────────────────────────────────────────────────────────────
#  SECTION 2 — SCORING & NORMALISATION
#  Functions, arithmetic, containers
# ─────────────────────────────────────────────────────────────

# Maximum possible score per dimension (sum of all best answers)
DIM_MAX = {
    "Hydra":   31,   # calculated from best-case answers
    "React":   10,
    "Env":     24,
    "Cell":    24,
    "Nourish": 18,
    "Routine": 25,
}

# Minimum possible score per dimension
DIM_MIN = {
    "Hydra":   -27,
    "React":   -23,
    "Env":     -23,
    "Cell":    -22,
    "Nourish": -13,
    "Routine": -17,
}


def normalise_dimension(raw: int, dim: str) -> float:
    """
    Normalise a raw dimension score to 0–100.
    
    Formula: (raw - min) / (max - min) * 100
    
    Args:
        raw: raw score (can be negative)
        dim: dimension key string
    Returns:
        float between 0 and 100
    """
    lo  = DIM_MIN[dim]
    hi  = DIM_MAX[dim]
    pct = (raw - lo) / (hi - lo) * 100
    return round(max(0.0, min(100.0, pct)), 1)


def calculate_glow_score(dim_scores: dict) -> float:
    """
    Calculate the overall GlowScore from normalised dimension scores.
    
    Weights give more importance to nutrition, hydration, and cell repair
    as these have the most biological impact.
    
    Args:
        dim_scores: dict of dimension → normalised 0-100 score
    Returns:
        float GlowScore 0–100
    """
    weights = {
        "Hydra":   0.20,
        "React":   0.15,
        "Env":     0.15,
        "Cell":    0.20,
        "Nourish": 0.20,
        "Routine": 0.10,
    }
    total = sum(dim_scores[d] * weights[d] for d in weights)
    return round(total, 1)


def score_to_tier(score: float) -> dict:
    """
    Convert GlowScore to a named tier with description.
    
    Args:
        score: float 0–100
    Returns:
        dict with tier name, emoji, description, colour
    """
    if   score >= 85: return {"tier": "Elite Glow",     "emoji": "✨", "colour": "#a855f7", "desc": "Your skin & hair are thriving. Rare, radiant, and resilient."}
    elif score >= 70: return {"tier": "Healthy Glow",   "emoji": "🌟", "colour": "#f59e0b", "desc": "Above average with strong foundations. Minor refinements needed."}
    elif score >= 55: return {"tier": "Building Glow",  "emoji": "🌱", "colour": "#10b981", "desc": "Good base with clear room to grow. Targeted changes will pay off fast."}
    elif score >= 40: return {"tier": "Stressed Skin",  "emoji": "⚡", "colour": "#f97316", "desc": "Multiple stressors at play. Consistent routine changes are essential."}
    else:             return {"tier": "Recovery Mode",  "emoji": "🆘", "colour": "#ef4444", "desc": "Your skin & hair need urgent care. Start with foundations: sleep, water, SPF."}


# ─────────────────────────────────────────────────────────────
#  SECTION 3 — RECOMMENDATIONS
#  Flow control, containers, string formatting
# ─────────────────────────────────────────────────────────────

def generate_recommendations(dim_scores: dict, mode: str) -> dict:
    """
    Generate personalised diet, exercise, and routine recommendations
    based on which dimensions scored lowest.
    
    Args:
        dim_scores: dict of normalised dimension scores
        mode:       "skin" or "hair"
    Returns:
        dict with diet, exercise, routine, and priority keys
    """
    # Find the 3 weakest dimensions
    sorted_dims = sorted(dim_scores.items(), key=lambda x: x[1])
    weakest     = [d for d, _ in sorted_dims[:3]]

    recs = {"diet": [], "exercise": [], "routine": [], "priority": weakest}

    # ── HYDRATION recommendations ─────────────────────────────
    if "Hydra" in weakest:
        recs["diet"] += [
            "Drink 2.5–3L of water daily — set phone reminders every 90 min",
            "Add electrolyte-rich foods: cucumber, watermelon, celery",
            "Include omega-3 sources: salmon, walnuts, flaxseed (2×/week)",
            "Reduce caffeine & alcohol — both dehydrate from the inside",
        ]
        recs["exercise"] += [
            "Hot yoga or sauna (1×/week) — sweating flushes toxins and boosts circulation",
            "Swimming — gentle full-body cardio that doesn't dry out skin",
        ]
        recs["routine"] += [
            "Apply hyaluronic acid serum to damp skin before moisturiser",
            "Switch to a sulfate-free shampoo to preserve natural oils",
            "Use a humidifier in your bedroom at night",
        ]

    # ── REACTIVITY recommendations ────────────────────────────
    if "React" in weakest:
        recs["diet"] += [
            "Anti-inflammatory diet: turmeric, ginger, green tea daily",
            "Cut refined sugar — it spikes cortisol and triggers breakouts",
            "Add probiotic foods: yoghurt, kefir, kimchi (gut–skin axis)",
            "Avoid high-glycaemic foods: white bread, instant noodles, soda",
        ]
        recs["exercise"] += [
            "Low-intensity steady-state cardio: walking 30 min/day reduces cortisol",
            "Yoga or stretching — proven to lower inflammatory markers within 8 weeks",
        ]
        recs["routine"] += [
            "Patch-test every new product on your inner arm for 48 hours",
            "Use fragrance-free, minimal ingredient products",
            "Never sleep in makeup — remove thoroughly every night",
        ]

    # ── ENVIRONMENT recommendations ───────────────────────────
    if "Env" in weakest:
        recs["diet"] += [
            "Increase antioxidant intake: blueberries, dark chocolate, spinach",
            "Vitamin C foods: citrus, capsicum, kiwi — fights oxidative stress",
            "Brazil nuts (2/day) — selenium protects against UV damage",
        ]
        recs["exercise"] += [
            "Exercise indoors or early morning (before 9am) to avoid peak UV",
            "Post-workout: rinse face within 20 min to remove sweat + pollutants",
        ]
        recs["routine"] += [
            "SPF 50 every morning — non-negotiable regardless of weather",
            "Double cleanse at night to remove pollution particles from pores",
            "Install a shower filter to reduce chlorine and hard water damage",
        ]

    # ── CELL REPAIR recommendations ───────────────────────────
    if "Cell" in weakest:
        recs["diet"] += [
            "Collagen-boosting foods: bone broth, eggs, citrus, berries",
            "Zinc-rich foods: pumpkin seeds, chickpeas, oysters (crucial for repair)",
            "Magnesium before bed: pumpkin seeds or a supplement — improves deep sleep",
            "Cut alcohol entirely for 4 weeks — it suppresses REM sleep by 40%",
        ]
        recs["exercise"] += [
            "Resistance training 3×/week — stimulates collagen synthesis directly",
            "No vigorous exercise after 8pm — it delays melatonin release",
            "10-min evening walk after dinner — lowers cortisol before sleep",
        ]
        recs["routine"] += [
            "Sleep on a silk pillowcase — reduces friction and moisture loss",
            "Retinol 0.025% twice a week at night — start slow, build tolerance",
            "Consistent sleep schedule (same time 7 days/week) is more important than hours",
        ]

    # ── NUTRITION recommendations ─────────────────────────────
    if "Nourish" in weakest:
        recs["diet"] += [
            "Follow the 'Glow Plate': 50% vegetables, 25% protein, 25% whole grains",
            "Biotin-rich foods: eggs, almonds, sweet potato (essential for hair)",
            "Iron sources: lentils, spinach, red meat — deficiency directly causes hair loss",
            "Vitamin D: 15 min sun exposure daily or supplement (5000 IU) — most people are deficient",
        ]
        recs["exercise"] += [
            "30 min cardio 4×/week — improves nutrient delivery to hair follicles",
            "Scalp massage 5 min/day — increases blood flow and follicle stimulation by ~25%",
        ]
        recs["routine"] += [
            "Take a hair/skin supplement: Viviscal, Nutrafol, or biotin 5000mcg",
            "Meal prep Sundays — consistent nutrition is only possible with prep",
        ]

    # ── ROUTINE recommendations ───────────────────────────────
    if "Routine" in weakest:
        recs["diet"] += [
            "Morning ritual: warm water + lemon before coffee — alkalises the body",
            "Consistent meal times — irregular eating patterns raise cortisol",
        ]
        recs["exercise"] += [
            "Build a 3-day/week workout schedule — consistency beats intensity",
            "Tie exercise to an existing habit (after work, before coffee) for adherence",
        ]
        recs["routine"] += [
            "Start with a 3-step routine: cleanser → toner → moisturiser + SPF",
            "Use the same 3 products for 6 weeks before adding anything new",
            "Track your routine with a habit app — what gets measured gets done",
            "Wash pillowcases every 3 days — they accumulate bacteria and oil",
        ]

    # Mode-specific bonus tip
    if mode == "hair":
        recs["routine"] += [
            "Deep condition weekly with a protein mask if hair is bleached or heat-styled",
            "Trim every 8 weeks — split ends travel up the shaft and cause breakage",
        ]
    else:
        recs["routine"] += [
            "Gua sha massage 3×/week — drains lymph and depuffs face naturally",
            "Cold water face splash after cleansing — closes pores and boosts circulation",
        ]

    # Deduplicate
    recs["diet"]    = list(dict.fromkeys(recs["diet"]))[:6]
    recs["exercise"]= list(dict.fromkeys(recs["exercise"]))[:4]
    recs["routine"] = list(dict.fromkeys(recs["routine"]))[:6]

    return recs


# ─────────────────────────────────────────────────────────────
#  SECTION 4 — COMMAND-LINE QUIZ ENGINE
#  Interactive programs, flow control, functions
# ─────────────────────────────────────────────────────────────

def print_banner():
    """Print welcome banner."""
    print("\n" + "═"*58)
    print("  ✨  G L O W S C O R E  —  Skin & Hair Assessment  ✨")
    print("═"*58)
    print("  Discover your true skin & hair health. Get a personal")
    print("  GlowScore and targeted recommendations to glow up.\n")


def run_cli_quiz():
    """Run the full quiz in the command line."""
    print_banner()

    # Step 1 — choose mode
    print("  What would you like guidance on today?\n")
    print("  1.  Skincare  — face, skin texture, complexion")
    print("  2.  Haircare  — scalp, hair quality, growth\n")

    while True:
        choice = input("  Enter 1 or 2: ").strip()
        if choice == "1":
            mode = "skin"
            print("\n  Great! Let's assess your SKIN health.\n")
            break
        elif choice == "2":
            mode = "hair"
            print("\n  Great! Let's assess your HAIR health.\n")
            break
        else:
            print("  Please enter 1 or 2.")

    # Step 2 — ask all 16 questions
    scores = {d: 0 for d in DIMENSIONS}
    answers = []
    current_scale = ""

    for i, q in enumerate(QUESTIONS):
        # Print scale header when scale changes
        if q["scale"] != current_scale:
            current_scale = q["scale"]
            print(f"\n  ── Scale {q['id'][0]}: {q['scale']} ({q['scale_sub']}) ──\n")

        print(f"  Q{i+1}. {q['text']}")
        for j, opt in enumerate(q["options"], 1):
            print(f"      {j}. {opt['text']}")

        while True:
            raw = input(f"  Your answer (1-4): ").strip()
            if raw in ("1","2","3","4"):
                chosen = q["options"][int(raw)-1]
                for dim, val in chosen["weights"].items():
                    scores[dim] += val
                answers.append(int(raw)-1)
                print(f"  ✓ {chosen['text']}\n")
                break
            else:
                print("  Please enter 1, 2, 3, or 4.")

    # Step 3 — calculate results
    dim_norm    = {d: normalise_dimension(scores[d], d) for d in scores}
    glow_score  = calculate_glow_score(dim_norm)
    tier        = score_to_tier(glow_score)
    recs        = generate_recommendations(dim_norm, mode)

    # Step 4 — display results
    print("\n" + "═"*58)
    print(f"  {tier['emoji']}  YOUR GLOWSCORE: {glow_score}/100 — {tier['tier']}")
    print("═"*58)
    print(f"\n  {tier['desc']}\n")

    print("  DIMENSION BREAKDOWN:")
    print("  " + "─"*40)
    for dim, norm in sorted(dim_norm.items(), key=lambda x: x[1], reverse=True):
        bar = "█" * round(norm/10) + "░" * (10 - round(norm/10))
        meta = DIM_META[dim]
        print(f"  {meta['icon']} {meta['label']:<12}  [{bar}]  {norm:5.1f}/100")

    weakest = recs["priority"]
    print(f"\n  🎯 FOCUS AREAS: {', '.join(DIM_META[d]['label'] for d in weakest)}\n")

    print("  🥗 NUTRITION RECOMMENDATIONS:")
    for tip in recs["diet"]:
        print(f"    • {tip}")

    print("\n  🏃 EXERCISE RECOMMENDATIONS:")
    for tip in recs["exercise"]:
        print(f"    • {tip}")

    print("\n  ✨ ROUTINE RECOMMENDATIONS:")
    for tip in recs["routine"]:
        print(f"    • {tip}")

    print("\n" + "═"*58)
    print("  Track your progress. Reassess in 8 weeks.")
    print("═"*58 + "\n")

    return {
        "mode": mode,
        "raw_scores": scores,
        "dim_scores": dim_norm,
        "glow_score": glow_score,
        "tier": tier,
        "recs": recs,
    }


# ─────────────────────────────────────────────────────────────
#  SECTION 5 — WEB SERVER (serves the HTML UI)
#  File I/O, HTTP server
# ─────────────────────────────────────────────────────────────

def start_web_server(port=8080):
    """
    Start a simple HTTP server to serve the web UI.
    The server serves files from the same directory as this script.
    """
    script_dir = os.path.dirname(os.path.abspath(__file__))
    os.chdir(script_dir)

    class Handler(http.server.SimpleHTTPRequestHandler):
        def log_message(self, format, *args):
            pass  # suppress server logs

        def do_POST(self):
            """Handle quiz submission from web UI."""
            if self.path == "/api/score":
                length = int(self.headers.get("Content-Length", 0))
                body   = self.rfile.read(length)
                data   = json.loads(body)

                answers = data.get("answers", [])  # list of answer indices
                mode    = data.get("mode", "skin")

                # Calculate scores from answers
                scores = {d: 0 for d in DIMENSIONS}
                for q_idx, a_idx in enumerate(answers):
                    if 0 <= q_idx < len(QUESTIONS) and 0 <= a_idx <= 3:
                        chosen = QUESTIONS[q_idx]["options"][a_idx]
                        for dim, val in chosen["weights"].items():
                            scores[dim] += val

                dim_norm   = {d: normalise_dimension(scores[d], d) for d in scores}
                glow_score = calculate_glow_score(dim_norm)
                tier       = score_to_tier(glow_score)
                recs       = generate_recommendations(dim_norm, mode)

                result = {
                    "raw_scores": scores,
                    "dim_scores": dim_norm,
                    "glow_score": glow_score,
                    "tier":       tier,
                    "recs":       recs,
                    "dim_meta":   DIM_META,
                }

                self.send_response(200)
                self.send_header("Content-Type", "application/json")
                self.send_header("Access-Control-Allow-Origin", "*")
                self.end_headers()
                self.wfile.write(json.dumps(result).encode())

        def do_OPTIONS(self):
            self.send_response(200)
            self.send_header("Access-Control-Allow-Origin", "*")
            self.send_header("Access-Control-Allow-Methods", "POST, GET, OPTIONS")
            self.send_header("Access-Control-Allow-Headers", "Content-Type")
            self.end_headers()

    server = http.server.HTTPServer(("", port), Handler)
    print(f"\n  🌸 GlowScore web server running at http://localhost:{port}")
    print(f"  Opening browser automatically...")
    print(f"  Press Ctrl+C to stop.\n")

    # Open browser after short delay
    def open_browser():
        import time
        time.sleep(0.8)
        webbrowser.open(f"http://localhost:{port}/index.html")

    threading.Thread(target=open_browser, daemon=True).start()
    server.serve_forever()


# ─────────────────────────────────────────────────────────────
#  SECTION 6 — ENTRY POINT
# ─────────────────────────────────────────────────────────────

def get_questions_json():
    """Return QUESTIONS as JSON string (used by web UI)."""
    return json.dumps(QUESTIONS)


if __name__ == "__main__":
    if "--web" in sys.argv:
        start_web_server()
    else:
        run_cli_quiz()
