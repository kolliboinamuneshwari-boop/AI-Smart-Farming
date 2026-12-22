"""
Core agronomy recommendation engines, Pillow-based plant leaf disease analyzer,
weather service with Open-Meteo integration + offline fallback, and robot helpers.
"""

from __future__ import annotations

import json
import math
import urllib.parse
import urllib.request
from datetime import datetime, timedelta

from PIL import Image, ImageStat


# Crop knowledge base: ideal ranges (N, P, K, temp, humidity, ph, rainfall), seasons, soils, tips
CROP_DB = [
    {
        "name": "Rice",
        "N": (70, 120), "P": (35, 60), "K": (35, 55),
        "temp": (22, 34), "humidity": (70, 95), "ph": (5.5, 7.0), "rain": (160, 320),
        "seasons": ["Kharif", "Rabi", "All"], "soils": ["Clay", "Loamy", "Silt"],
        "yield": "24–30 qtl/acre", "duration": "110–140 days", "water": "High",
        "tip": "Maintain 2–5 cm standing water during transplanting and apply Urea in 3 split doses.",
    },
    {
        "name": "Wheat",
        "N": (80, 130), "P": (40, 70), "K": (30, 55),
        "temp": (12, 24), "humidity": (40, 70), "ph": (6.0, 7.5), "rain": (40, 120),
        "seasons": ["Rabi", "All"], "soils": ["Loamy", "Clay", "Silt"],
        "yield": "18–24 qtl/acre", "duration": "110–130 days", "water": "Moderate",
        "tip": "Crown root initiation (21 days after sowing) is the most critical irrigation stage.",
    },
    {
        "name": "Maize",
        "N": (70, 120), "P": (35, 65), "K": (25, 55),
        "temp": (18, 32), "humidity": (50, 80), "ph": (5.8, 7.2), "rain": (60, 150),
        "seasons": ["Kharif", "Rabi", "All"], "soils": ["Loamy", "Red", "Black"],
        "yield": "22–30 qtl/acre", "duration": "90–115 days", "water": "Moderate",
        "tip": "Ensure good drainage and top-dress nitrogen at knee-high and tasseling stages.",
    },
    {
        "name": "Cotton",
        "N": (90, 140), "P": (35, 65), "K": (35, 60),
        "temp": (22, 36), "humidity": (45, 78), "ph": (6.0, 8.0), "rain": (50, 120),
        "seasons": ["Kharif", "All"], "soils": ["Black", "Loamy", "Clay"],
        "yield": "10–14 qtl/acre", "duration": "150–180 days", "water": "Moderate",
        "tip": "Use pheromone traps for pink bollworm monitoring and avoid excess late nitrogen.",
    },
    {
        "name": "Sugarcane",
        "N": (110, 180), "P": (50, 90), "K": (60, 120),
        "temp": (24, 36), "humidity": (60, 88), "ph": (6.0, 7.8), "rain": (120, 260),
        "seasons": ["All", "Kharif"], "soils": ["Loamy", "Clay", "Black"],
        "yield": "350–450 qtl/acre", "duration": "10–12 months", "water": "High",
        "tip": "Drip fertigation with trash mulching saves up to 40% water and boosts cane weight.",
    },
    {
        "name": "Tomato",
        "N": (60, 110), "P": (45, 80), "K": (55, 100),
        "temp": (18, 30), "humidity": (55, 80), "ph": (6.0, 7.0), "rain": (50, 130),
        "seasons": ["All", "Rabi", "Kharif"], "soils": ["Loamy", "Red", "Sandy"],
        "yield": "120–180 qtl/acre", "duration": "75–100 days", "water": "Moderate",
        "tip": "Stake plants early and use drip irrigation to prevent foliar blight and blossom-end rot.",
    },
    {
        "name": "Potato",
        "N": (80, 130), "P": (50, 90), "K": (80, 140),
        "temp": (14, 24), "humidity": (60, 85), "ph": (5.2, 6.5), "rain": (45, 110),
        "seasons": ["Rabi", "All"], "soils": ["Loamy", "Sandy", "Silt"],
        "yield": "90–130 qtl/acre", "duration": "85–110 days", "water": "Moderate",
        "tip": "Earth up ridges after 30 days and keep potassium high for tuber quality.",
    },
    {
        "name": "Chilli",
        "N": (60, 105), "P": (35, 65), "K": (45, 80),
        "temp": (20, 34), "humidity": (50, 78), "ph": (6.0, 7.2), "rain": (55, 130),
        "seasons": ["Kharif", "Rabi", "All"], "soils": ["Black", "Red", "Loamy"],
        "yield": "12–18 qtl dry/acre", "duration": "120–150 days", "water": "Moderate",
        "tip": "Neem oil sprays every 12 days help control thrips and leaf curl virus vectors.",
    },
    {
        "name": "Groundnut",
        "N": (15, 40), "P": (35, 65), "K": (30, 55),
        "temp": (22, 34), "humidity": (45, 75), "ph": (6.0, 7.2), "rain": (50, 120),
        "seasons": ["Kharif", "Rabi", "Zaid", "All"], "soils": ["Red", "Sandy", "Loamy"],
        "yield": "9–13 qtl/acre", "duration": "100–120 days", "water": "Low–Moderate",
        "tip": "Apply gypsum (200 kg/acre) at pegging stage to improve pod filling.",
    },
    {
        "name": "Soybean",
        "N": (20, 45), "P": (45, 75), "K": (30, 60),
        "temp": (20, 32), "humidity": (55, 82), "ph": (6.0, 7.2), "rain": (65, 160),
        "seasons": ["Kharif", "All"], "soils": ["Black", "Loamy", "Clay"],
        "yield": "8–12 qtl/acre", "duration": "90–110 days", "water": "Moderate",
        "tip": "Inoculate seeds with Rhizobium culture to naturally fix atmospheric nitrogen.",
    },
    {
        "name": "Chickpea",
        "N": (15, 40), "P": (40, 75), "K": (20, 45),
        "temp": (14, 26), "humidity": (30, 60), "ph": (6.2, 7.8), "rain": (25, 85),
        "seasons": ["Rabi", "All"], "soils": ["Black", "Loamy", "Clay"],
        "yield": "7–10 qtl/acre", "duration": "95–115 days", "water": "Low",
        "tip": "Avoid over-irrigation during flowering; one light irrigation at pod set is ideal.",
    },
    {
        "name": "Banana",
        "N": (100, 160), "P": (45, 85), "K": (120, 200),
        "temp": (24, 35), "humidity": (65, 92), "ph": (5.8, 7.2), "rain": (100, 250),
        "seasons": ["All", "Kharif"], "soils": ["Loamy", "Clay", "Silt"],
        "yield": "180–260 qtl/acre", "duration": "11–13 months", "water": "High",
        "tip": "Potash-rich fertigation during bunch development maximizes fruit size and sweetness.",
    },
    {
        "name": "Mango",
        "N": (40, 90), "P": (25, 60), "K": (50, 110),
        "temp": (24, 38), "humidity": (40, 75), "ph": (5.5, 7.5), "rain": (60, 160),
        "seasons": ["All", "Zaid"], "soils": ["Red", "Loamy", "Sandy"],
        "yield": "35–55 qtl/acre", "duration": "Perennial (Mar–Jun)", "water": "Low–Moderate",
        "tip": "Withhold irrigation before flowering to encourage uniform panicle emergence.",
    },
    {
        "name": "Onion",
        "N": (60, 100), "P": (35, 65), "K": (45, 85),
        "temp": (16, 28), "humidity": (45, 72), "ph": (6.0, 7.2), "rain": (35, 100),
        "seasons": ["Rabi", "Kharif", "All"], "soils": ["Loamy", "Red", "Black"],
        "yield": "90–130 qtl/acre", "duration": "110–130 days", "water": "Moderate",
        "tip": "Stop irrigation 12–15 days before harvest for better bulb curing and shelf life.",
    },
    {
        "name": "Millets",
        "N": (25, 60), "P": (20, 45), "K": (20, 45),
        "temp": (22, 36), "humidity": (30, 68), "ph": (5.5, 7.8), "rain": (25, 95),
        "seasons": ["Kharif", "Zaid", "All"], "soils": ["Red", "Sandy", "Loamy"],
        "yield": "8–12 qtl/acre", "duration": "85–110 days", "water": "Very Low",
        "tip": "Highly drought-resilient; ideal for rainfed farms with low fertilizer budgets.",
    },
]

CROP_BY_NAME = {c["name"]: c for c in CROP_DB}

# Default crop reference market prices & yields for Profit Estimator
MARKET_REF = {
    "Rice": (26, 2320, 22000),
    "Wheat": (20, 2425, 17000),
    "Maize": (24, 2225, 16000),
    "Cotton": (11, 7121, 26000),
    "Sugarcane": (380, 340, 48000),
    "Tomato": (135, 1400, 42000),
    "Potato": (105, 1250, 38000),
    "Chilli": (14, 12500, 45000),
    "Groundnut": (10, 6783, 21000),
    "Soybean": (9, 4892, 16500),
    "Chickpea": (8, 5650, 14000),
    "Banana": (210, 1100, 65000),
    "Mango": (42, 3800, 36000),
    "Onion": (105, 1550, 34000),
    "Millets": (10, 3846, 11000),
}


def _range_score(value: float, low: float, high: float, tolerance: float) -> float:
    if low <= value <= high:
        return 1.0
    dist = low - value if value < low else value - high
    return max(0.0, 1.0 - dist / max(tolerance, 1.0))


def recommend_crops(
    nitrogen: float,
    phosphorus: float,
    potassium: float,
    temperature: float,
    humidity: float,
    ph: float,
    rainfall: float,
    soil_type: str = "Loamy",
    season: str = "All",
) -> dict:
    """Rank crops using weighted suitability across NPK, climate, pH, soil, and season."""
    scored = []
    for crop in CROP_DB:
        s_n = _range_score(nitrogen, *crop["N"], 65)
        s_p = _range_score(phosphorus, *crop["P"], 50)
        s_k = _range_score(potassium, *crop["K"], 65)
        s_t = _range_score(temperature, *crop["temp"], 12)
        s_h = _range_score(humidity, *crop["humidity"], 35)
        s_ph = _range_score(ph, *crop["ph"], 2.0)
        s_r = _range_score(rainfall, *crop["rain"], 120)
        s_soil = 1.0 if soil_type in crop["soils"] else 0.55
        s_season = 1.0 if (season == "All" or season in crop["seasons"]) else 0.5

        weighted = (
            0.16 * s_n
            + 0.12 * s_p
            + 0.12 * s_k
            + 0.15 * s_t
            + 0.11 * s_h
            + 0.12 * s_ph
            + 0.12 * s_r
            + 0.05 * s_soil
            + 0.05 * s_season
        )
        pct = round(min(99.2, max(28.0, weighted * 100.0)), 1)
        scored.append(
            {
                "name": crop["name"],
                "confidence": pct,
                "yield": crop["yield"],
                "duration": crop["duration"],
                "water": crop["water"],
                "tip": crop["tip"],
                "soils": crop["soils"],
                "seasons": [s for s in crop["seasons"] if s != "All"] or ["All"],
            }
        )

    scored.sort(key=lambda item: item["confidence"], reverse=True)
    best = scored[0]
    advisory = (
        f"{best['name']} is the strongest match ({best['confidence']}%) for your "
        f"{soil_type.lower()} soil at pH {ph:.1f}, {temperature:.1f}°C, and {rainfall:.0f} mm rainfall. "
        f"{best['tip']}"
    )
    return {
        "recommended_crop": best["name"],
        "confidence": best["confidence"],
        "top_matches": scored[:4],
        "advisory": advisory,
    }


def recommend_fertilizer(
    crop: str,
    growth_stage: str,
    soil_type: str,
    nitrogen: float,
    phosphorus: float,
    potassium: float,
    ph: float,
    area_acres: float,
    preference: str = "Balanced",
) -> dict:
    """Compute NPK deficit and build an actionable organic/chemical fertilizer plan."""
    ref = CROP_BY_NAME.get(crop, CROP_DB[0])
    stage_mult = {
        "Basal": (0.85, 1.15, 0.90),
        "Vegetative": (1.20, 0.90, 0.90),
        "Flowering": (0.95, 1.10, 1.10),
        "Fruiting": (0.80, 0.95, 1.25),
    }.get(growth_stage, (1.0, 1.0, 1.0))

    target_n = round(sum(ref["N"]) / 2 * stage_mult[0], 1)
    target_p = round(sum(ref["P"]) / 2 * stage_mult[1], 1)
    target_k = round(sum(ref["K"]) / 2 * stage_mult[2], 1)

    def_n = round(target_n - nitrogen, 1)
    def_p = round(target_p - phosphorus, 1)
    def_k = round(target_k - potassium, 1)

    deficits = {
        "current": {"N": nitrogen, "P": phosphorus, "K": potassium},
        "target": {"N": target_n, "P": target_p, "K": target_k},
        "deficit": {"N": max(0.0, def_n), "P": max(0.0, def_p), "K": max(0.0, def_k)},
    }

    # Convert deficits (mg/kg proxy) into practical kg/acre application rates
    plan_items = []
    pos_n = max(0.0, def_n)
    pos_p = max(0.0, def_p)
    pos_k = max(0.0, def_k)

    if preference == "Organic":
        compost_kg = round(max(400, (pos_n + pos_p + pos_k) * 8), 0)
        neem_kg = round(max(60, pos_n * 2.2), 0)
        bone_meal_kg = round(max(0, pos_p * 1.8), 0)
        wood_ash_kg = round(max(0, pos_k * 1.6), 0)
        plan_items.append({
            "name": "Vermicompost / Well-Rotted FYM",
            "per_acre": f"{compost_kg:.0f} kg",
            "total": f"{compost_kg * area_acres:.0f} kg",
            "timing": "Incorporate 7–10 days before sowing or around root zone",
            "role": "Improves microbial activity, humus, and slow-release NPK",
        })
        plan_items.append({
            "name": "Neem Cake",
            "per_acre": f"{neem_kg:.0f} kg",
            "total": f"{neem_kg * area_acres:.0f} kg",
            "timing": "Basal or top-dress with light watering",
            "role": "Natural nitrogen source & soil-borne pest deterrent",
        })
        if bone_meal_kg > 10:
            plan_items.append({
                "name": "Rock Phosphate / Bone Meal",
                "per_acre": f"{bone_meal_kg:.0f} kg",
                "total": f"{bone_meal_kg * area_acres:.0f} kg",
                "timing": "Apply in root zone during Basal / early Vegetative stage",
                "role": "Boosts phosphorus for strong root and flower formation",
            })
        if wood_ash_kg > 10:
            plan_items.append({
                "name": "Potash-Rich Banana Peel / Wood Ash",
                "per_acre": f"{wood_ash_kg:.0f} kg",
                "total": f"{wood_ash_kg * area_acres:.0f} kg",
                "timing": "Side-dress before Flowering/Fruiting",
                "role": "Supplies organic potassium and improves fruit quality",
            })
        primary = "Vermicompost + Neem Cake (Organic Blend)"
    else:
        dap_kg = round(pos_p * 0.9, 1)  # DAP is ~46% P2O5, 18% N
        n_from_dap = dap_kg * 0.18
        remaining_n = max(0.0, pos_n - n_from_dap * 1.6)
        urea_kg = round(remaining_n * 0.85, 1)  # Urea ~46% N
        mop_kg = round(pos_k * 0.72, 1)  # MOP ~60% K2O

        if urea_kg > 2:
            plan_items.append({
                "name": "Urea (46% N)",
                "per_acre": f"{urea_kg:.1f} kg",
                "total": f"{urea_kg * area_acres:.1f} kg",
                "timing": "Split into 2–3 doses (avoid applying during heavy rain)",
                "role": "Promotes lush leaf growth and chlorophyll synthesis",
            })
        if dap_kg > 2:
            plan_items.append({
                "name": "DAP (18-46-0)",
                "per_acre": f"{dap_kg:.1f} kg",
                "total": f"{dap_kg * area_acres:.1f} kg",
                "timing": "Place near root zone at Basal / early stage",
                "role": "Strengthens root system, flowering, and energy transfer",
            })
        if mop_kg > 2:
            plan_items.append({
                "name": "MOP / Muriate of Potash (60% K2O)",
                "per_acre": f"{mop_kg:.1f} kg",
                "total": f"{mop_kg * area_acres:.1f} kg",
                "timing": "Apply before flowering or split with basal dose",
                "role": "Improves disease resistance, drought tolerance, and yield weight",
            })
        if preference == "Balanced":
            plan_items.append({
                "name": "Organic Vermicompost Supplement",
                "per_acre": "250 kg",
                "total": f"{250 * area_acres:.0f} kg",
                "timing": "Mix into top 10 cm soil to retain chemical nutrients",
                "role": "Prevents nutrient leaching and improves soil structure",
            })
        if not plan_items:
            plan_items.append({
                "name": "Maintenance NPK 19-19-19 Foliar Spray",
                "per_acre": "2.0 kg in 200L water",
                "total": f"{2.0 * area_acres:.1f} kg",
                "timing": "Spray in early morning or late evening",
                "role": "Maintains balanced nutrition because current NPK is near optimal",
            })

        biggest = max(
            [("Urea (Nitrogen Boost)", pos_n), ("DAP (Phosphorus Boost)", pos_p), ("MOP (Potassium Boost)", pos_k)],
            key=lambda x: x[1],
        )
        primary = biggest[0] if biggest[1] > 5 else "Balanced Maintenance NPK 19-19-19"

    if ph < 5.6:
        plan_items.append({
            "name": "Agricultural Lime (Dolomite)",
            "per_acre": "200 kg",
            "total": f"{200 * area_acres:.0f} kg",
            "timing": "Apply 2 weeks before chemical fertilizers",
            "role": f"Neutralizes acidic soil (pH {ph:.1f}) so roots can absorb NPK",
        })
    elif ph > 8.0:
        plan_items.append({
            "name": "Agricultural Gypsum",
            "per_acre": "250 kg",
            "total": f"{250 * area_acres:.0f} kg",
            "timing": "Broadcast and irrigate lightly before planting",
            "role": f"Helps lower alkalinity (pH {ph:.1f}) and improves drainage",
        })

    def_notes = []
    if def_n > 8:
        def_notes.append(f"Nitrogen is low by ~{def_n:.0f} mg/kg")
    if def_p > 8:
        def_notes.append(f"Phosphorus is low by ~{def_p:.0f} mg/kg")
    if def_k > 8:
        def_notes.append(f"Potassium is low by ~{def_k:.0f} mg/kg")

    if def_notes:
        dosage_summary = (
            f"For {crop} at {growth_stage} stage ({area_acres:.1f} acres, {soil_type} soil): "
            + ", ".join(def_notes)
            + f". Recommended primary focus: {primary}."
        )
    else:
        dosage_summary = (
            f"Your {soil_type} soil NPK levels are already close to ideal for {crop} ({growth_stage}). "
            f"Follow a light maintenance feeding schedule and monitor leaf color."
        )

    return {
        "primary_fertilizer": primary,
        "dosage_summary": dosage_summary,
        "deficits": deficits,
        "plan_items": plan_items,
    }


def analyze_leaf_image(image_path: str, crop_name: str = "Tomato", symptoms_note: str = "") -> dict:
    """
    Lightweight Pillow-based leaf color/lesion heuristic screening.
    Examines green health ratio, yellowing (chlorosis), brown/dark necrosis, and
    whitish powdery regions to classify likely crop leaf conditions.
    """
    with Image.open(image_path) as img:
        rgb_img = img.convert("RGB").resize((160, 160))
        pixels = list(rgb_img.getdata())
        total = len(pixels)

        green_px = 0
        yellow_px = 0
        brown_dark_px = 0
        white_powdery_px = 0
        rust_orange_px = 0
        leaf_px = 0

        for r, g, b in pixels:
            brightness = (r + g + b) / 3.0
            # Skip extreme background pixels (very bright pure white/grey studio background)
            if brightness > 238 and abs(r - g) < 12 and abs(g - b) < 12:
                continue
            leaf_px += 1
            if g > r * 1.05 and g > b * 1.12 and g > 45:
                green_px += 1
            elif r > 140 and g > 125 and b < 95 and abs(r - g) < 55:
                yellow_px += 1
            elif r > 135 and 55 <= g <= 125 and b < 65:
                rust_orange_px += 1
            elif (r > 65 and g < r * 0.85 and b < g * 0.9 and brightness < 140) or brightness < 48:
                brown_dark_px += 1
            elif brightness > 195 and abs(r - g) < 22 and abs(g - b) < 22:
                white_powdery_px += 1

        denom = max(leaf_px, 1)
        green_ratio = green_px / denom
        yellow_ratio = yellow_px / denom
        brown_ratio = brown_dark_px / denom
        rust_ratio = rust_orange_px / denom
        white_ratio = white_powdery_px / denom

        stat = ImageStat.Stat(rgb_img)
        avg_std = sum(stat.stddev) / 3.0

    # Combine visual signals with optional user note keywords
    note = (symptoms_note or "").lower()
    if "powder" in note or "white" in note:
        white_ratio += 0.18
    if "rust" in note or "orange" in note:
        rust_ratio += 0.18
    if "blight" in note or "brown" in note or "black" in note:
        brown_ratio += 0.12
    if "yellow" in note or "curl" in note:
        yellow_ratio += 0.12

    affected_pct = round(min(95.0, max(0.0, (yellow_ratio + brown_ratio + rust_ratio + white_ratio) * 100.0)), 1)
    health_score = round(max(12.0, min(98.0, green_ratio * 115.0 + 18.0 - affected_pct * 0.55)), 1)

    if brown_ratio > 0.24 or (brown_ratio > 0.16 and yellow_ratio > 0.12):
        disease = f"{crop_name} Early / Late Blight"
        severity = "High" if brown_ratio > 0.34 else "Moderate"
        confidence = round(min(95.4, 72.0 + brown_ratio * 48.0), 1)
        treatment = (
            "Remove and destroy heavily infected lower leaves immediately. Spray Copper Oxychloride "
            "(2.5 g/L) or Mancozeb (2 g/L) at 7–10 day intervals. Avoid overhead irrigation."
        )
        organic = "Spray Baking Soda solution (1 tsp/L + few drops neem oil) or Bacillus subtilis bio-fungicide."
        prevention = "Maintain wide plant spacing for airflow, mulch soil to block spore splash, and rotate crops yearly."
    elif white_ratio > 0.20:
        disease = f"{crop_name} Powdery Mildew"
        severity = "Moderate" if white_ratio < 0.32 else "High"
        confidence = round(min(93.8, 70.0 + white_ratio * 50.0), 1)
        treatment = "Apply Wettable Sulfur (2 g/L) or Potassium Bicarbonate spray thoroughly on both leaf surfaces."
        organic = "Apply diluted milk spray (1 part milk : 9 parts water) or cold-pressed neem oil (5 ml/L)."
        prevention = "Reduce excessive nitrogen fertilization, improve sunlight penetration, and water at soil level."
    elif rust_ratio > 0.17:
        disease = f"{crop_name} Leaf Rust / Fungal Pustules"
        severity = "Moderate"
        confidence = round(min(92.5, 69.0 + rust_ratio * 52.0), 1)
        treatment = "Spray Propiconazole (1 ml/L) or Chlorothalonil (2 g/L) when early orange spots appear."
        organic = "Use Trichoderma viride foliar bio-spray and remove infected crop residue after harvest."
        prevention = "Grow rust-resistant varieties and avoid prolonged leaf wetness overnight."
    elif yellow_ratio > 0.22:
        disease = f"{crop_name} Chlorosis / Nutrient Deficiency"
        severity = "Low" if yellow_ratio < 0.34 else "Moderate"
        confidence = round(min(91.2, 68.0 + yellow_ratio * 42.0), 1)
        treatment = "Check soil pH and nitrogen/iron availability. Apply chelated micronutrient + Urea foliar feed (1%)."
        organic = "Apply compost tea, seaweed extract, and well-decomposed vermicompost around the root zone."
        prevention = "Test soil every season and avoid waterlogging that prevents root nutrient uptake."
    elif brown_ratio > 0.11 and avg_std > 42:
        disease = f"{crop_name} Leaf Spot (Bacterial / Fungal)"
        severity = "Low"
        confidence = round(min(89.5, 66.0 + brown_ratio * 65.0), 1)
        treatment = "Apply copper-based bactericide or Azoxystrobin spray in the cool evening hours."
        organic = "Neem oil (5 ml/L) + garlic extract spray weekly to halt spot expansion."
        prevention = "Sanitize pruning shears, use certified disease-free seeds, and water early in the morning."
    else:
        disease = "Healthy Leaf"
        severity = "None"
        confidence = round(min(96.8, 78.0 + green_ratio * 22.0), 1)
        health_score = max(84.0, health_score)
        affected_pct = min(affected_pct, 8.0)
        treatment = "No disease treatment required! Continue regular monitoring and balanced nutrition."
        organic = "Optional preventive neem oil spray (3 ml/L) once every 15–20 days keeps pests away."
        prevention = "Maintain optimal irrigation, balanced NPK, and periodic scouting with your AgriBot."

    return {
        "predicted_disease": disease,
        "confidence": confidence,
        "severity": severity,
        "health_score": health_score,
        "affected_area_pct": affected_pct,
        "analysis_metrics": {
            "healthy_green_pct": round(green_ratio * 100, 1),
            "chlorosis_yellow_pct": round(yellow_ratio * 100, 1),
            "necrotic_brown_pct": round(brown_ratio * 100, 1),
            "rust_orange_pct": round(rust_ratio * 100, 1),
            "powdery_white_pct": round(white_ratio * 100, 1),
            "pixels_analyzed": denom,
            "method": "Color & Lesion Heuristic Screening (Pillow)",
        },
        "treatment": treatment,
        "organic_remedy": organic,
        "prevention": prevention,
    }


def analyze_soil(
    plot_name: str,
    soil_type: str,
    ph: float,
    nitrogen: float,
    phosphorus: float,
    potassium: float,
    organic_carbon: float,
    moisture: float,
    ec_salinity: float,
) -> dict:
    """Compute overall Soil Health Score (0-100), rating breakdown, and amendments."""
    def status_of(val, opt_low, opt_high):
        if val < opt_low:
            return "Low"
        if val > opt_high:
            return "High"
        return "Optimal"

    scores = {
        "pH": _range_score(ph, 6.0, 7.5, 2.2) * 100,
        "Nitrogen": _range_score(nitrogen, 65, 130, 60) * 100,
        "Phosphorus": _range_score(phosphorus, 35, 75, 40) * 100,
        "Potassium": _range_score(potassium, 45, 110, 60) * 100,
        "Organic Carbon": _range_score(organic_carbon, 0.75, 2.5, 0.9) * 100,
        "Moisture": _range_score(moisture, 35, 65, 35) * 100,
        "Salinity (EC)": 100 if ec_salinity <= 1.2 else max(0, 100 - (ec_salinity - 1.2) * 28),
    }

    overall = round(
        0.18 * scores["pH"]
        + 0.16 * scores["Nitrogen"]
        + 0.12 * scores["Phosphorus"]
        + 0.12 * scores["Potassium"]
        + 0.18 * scores["Organic Carbon"]
        + 0.12 * scores["Moisture"]
        + 0.12 * scores["Salinity (EC)"],
        1,
    )

    if overall >= 82:
        grade = "Excellent"
    elif overall >= 68:
        grade = "Good"
    elif overall >= 50:
        grade = "Moderate"
    else:
        grade = "Needs Attention"

    breakdown = {
        "pH": {"value": ph, "status": status_of(ph, 6.0, 7.5), "score": round(scores["pH"])},
        "Nitrogen": {"value": nitrogen, "status": status_of(nitrogen, 65, 130), "score": round(scores["Nitrogen"])},
        "Phosphorus": {"value": phosphorus, "status": status_of(phosphorus, 35, 75), "score": round(scores["Phosphorus"])},
        "Potassium": {"value": potassium, "status": status_of(potassium, 45, 110), "score": round(scores["Potassium"])},
        "Organic Carbon": {"value": organic_carbon, "status": status_of(organic_carbon, 0.75, 2.5), "score": round(scores["Organic Carbon"])},
        "Moisture": {"value": moisture, "status": status_of(moisture, 35, 65), "score": round(scores["Moisture"])},
        "Salinity (EC)": {"value": ec_salinity, "status": "Optimal" if ec_salinity <= 1.2 else ("Moderate" if ec_salinity <= 2.5 else "High"), "score": round(scores["Salinity (EC)"])},
    }

    recs = []
    if ph < 6.0:
        recs.append("Soil is acidic. Apply agricultural lime (150–250 kg/acre) and avoid heavy ammonium fertilizers.")
    elif ph > 7.5:
        recs.append("Soil is alkaline. Incorporate gypsum (200 kg/acre), organic compost, or elemental sulfur.")
    if nitrogen < 65:
        recs.append("Nitrogen is deficient. Add neem-coated urea, green manure (Sunhemp/Dhaincha), or vermicompost.")
    if phosphorus < 35:
        recs.append("Phosphorus is low. Apply DAP, Single Super Phosphate, or Phosphate-Solubilizing Bacteria (PSB).")
    if potassium < 45:
        recs.append("Potassium is low. Supplement with MOP or organic potash to strengthen stems and drought resistance.")
    if organic_carbon < 0.75:
        recs.append("Organic carbon is low. Add 2–3 tons/acre of farmyard manure and practice crop residue mulching.")
    if moisture < 35:
        recs.append("Soil moisture is below target. Schedule irrigation soon and add organic mulch to reduce evaporation.")
    elif moisture > 70:
        recs.append("High moisture detected. Pause irrigation and clear drainage channels to prevent root rot.")
    if ec_salinity > 1.8:
        recs.append("Elevated salinity (EC). Flush salts with good-quality water and add gypsum to protect root growth.")
    if not recs:
        recs.append(f"{plot_name} ({soil_type} soil) is in balanced condition! Maintain organic matter with seasonal compost.")

    return {
        "health_score": overall,
        "health_grade": grade,
        "status_breakdown": breakdown,
        "recommendations": recs,
    }


def recommend_irrigation(
    crop: str,
    growth_stage: str,
    soil_type: str,
    current_moisture: float,
    temperature: float,
    humidity: float,
    expected_rain: float,
    area_acres: float,
    method: str,
) -> dict:
    """Simplified FAO-style ETc water requirement and pump scheduling calculator."""
    kc_map = {"Basal": 0.48, "Vegetative": 0.85, "Flowering": 1.12, "Fruiting": 0.98}
    kc = kc_map.get(growth_stage, 0.85)
    water_loving = {"Rice": 1.25, "Sugarcane": 1.2, "Banana": 1.22, "Millets": 0.65, "Chickpea": 0.72}
    kc *= water_loving.get(crop, 1.0)

    # Estimated daily ET0 (mm/day)
    et0 = max(2.2, (0.19 * temperature + 1.0) * (1.0 - (humidity / 170.0)))
    etc_daily = et0 * kc

    target_moisture = {"Clay": 58, "Loamy": 52, "Black": 55, "Silt": 50, "Red": 45, "Sandy": 40}.get(soil_type, 50)
    eff_map = {"Drip": 0.90, "Sprinkler": 0.76, "Furrow": 0.60, "Flood": 0.48}
    efficiency = eff_map.get(method, 0.75)
    water_saving_pct = round(max(0, (1 - 0.48 / efficiency) * -100 if efficiency > 0.48 else 0))
    # Cleaner saving vs flood:
    water_saving_pct = round(max(0, (1 - (0.48 / efficiency)) * 100))

    effective_rain = expected_rain * 0.75
    moisture_deficit = max(0.0, target_moisture - current_moisture)
    raw_need_mm = max(0.0, moisture_deficit * 0.55 + etc_daily * 1.6 - effective_rain)

    if current_moisture >= target_moisture + 8 or effective_rain >= 20 or raw_need_mm < 3.0:
        should_irrigate = False
        gross_mm = 0.0
        liters = 0.0
        duration_min = 0
        interval = 3 if effective_rain >= 15 else 2
        window = "Pause irrigation — check moisture in 48 hours"
        advice = (
            f"Hold irrigation for {crop}. Current soil moisture ({current_moisture:.0f}%) "
            f"plus expected rain ({expected_rain:.0f} mm) comfortably meets crop ETc ({etc_daily:.1f} mm/day)."
        )
    else:
        should_irrigate = True
        gross_mm = round(raw_need_mm / efficiency, 1)
        # 1 acre = 4046.86 m²; 1 mm depth = 1 L/m²
        liters = round(gross_mm * 4046.86 * area_acres)
        # Typical farm flow rate (L/min) by method
        flow_lpm = {"Drip": 280, "Sprinkler": 520, "Furrow": 780, "Flood": 950}.get(method, 400)
        duration_min = max(15, round(liters / (flow_lpm * max(1.0, area_acres * 0.65))))
        interval = 1 if (soil_type == "Sandy" and temperature > 33) else (2 if temperature > 29 else 3)
        window = "06:00 AM – 08:30 AM (or 05:30 PM – 07:00 PM)"
        advice = (
            f"Irrigate {crop} ({area_acres:.1f} acres) using {method} with {gross_mm:.1f} mm depth "
            f"(~{liters:,.0f} L total) for about {duration_min} minutes. "
            f"Using {method} saves roughly {water_saving_pct}% water compared to flood irrigation."
        )

    return {
        "should_irrigate": should_irrigate,
        "water_depth_mm": gross_mm,
        "water_liters": liters,
        "duration_minutes": duration_min,
        "next_interval_days": interval,
        "optimal_window": window,
        "water_saving_pct": water_saving_pct,
        "advice": advice,
    }


WEATHER_CODE_MAP = {
    0: ("Clear Sky", "bi-sun-fill"),
    1: ("Mainly Clear", "bi-sun"),
    2: ("Partly Cloudy", "bi-cloud-sun-fill"),
    3: ("Overcast", "bi-clouds-fill"),
    45: ("Foggy", "bi-cloud-fog2-fill"),
    51: ("Light Drizzle", "bi-cloud-drizzle-fill"),
    61: ("Light Rain", "bi-cloud-rain-fill"),
    63: ("Moderate Rain", "bi-cloud-rain-heavy-fill"),
    65: ("Heavy Rain", "bi-cloud-rain-heavy-fill"),
    80: ("Rain Showers", "bi-cloud-rain-fill"),
    95: ("Thunderstorm", "bi-cloud-lightning-rain-fill"),
}


def get_weather_data(city: str = "Hyderabad") -> dict:
    """
    Fetch live weather from Open-Meteo (no API key needed).
    If offline or unreachable, gracefully return realistic seasonal agro-weather data.
    """
    clean_city = (city or "Hyderabad").strip()
    try:
        geo_url = (
            "https://geocoding-api.open-meteo.com/v1/search?"
            + urllib.parse.urlencode({"name": clean_city, "count": 1, "language": "en", "format": "json"})
        )
        with urllib.request.urlopen(geo_url, timeout=4) as resp:
            geo = json.loads(resp.read().decode("utf-8"))
        if geo.get("results"):
            place = geo["results"][0]
            lat = place["latitude"]
            lon = place["longitude"]
            display_name = f"{place.get('name', clean_city)}"
            if place.get("admin1"):
                display_name += f", {place['admin1']}"

            fc_url = (
                "https://api.open-meteo.com/v1/forecast?"
                + urllib.parse.urlencode(
                    {
                        "latitude": lat,
                        "longitude": lon,
                        "current": "temperature_2m,relative_humidity_2m,apparent_temperature,precipitation,weather_code,wind_speed_10m,surface_pressure",
                        "daily": "weather_code,temperature_2m_max,temperature_2m_min,precipitation_sum,precipitation_probability_max",
                        "timezone": "auto",
                        "forecast_days": 7,
                    }
                )
            )
            with urllib.request.urlopen(fc_url, timeout=4) as resp:
                data = json.loads(resp.read().decode("utf-8"))
            cur = data["current"]
            cond, icon = WEATHER_CODE_MAP.get(cur.get("weather_code", 2), ("Partly Cloudy", "bi-cloud-sun-fill"))
            daily = []
            d = data["daily"]
            for i in range(len(d["time"])):
                dc, di = WEATHER_CODE_MAP.get(d["weather_code"][i], ("Partly Cloudy", "bi-cloud-sun-fill"))
                dt = datetime.strptime(d["time"][i], "%Y-%m-%d")
                daily.append(
                    {
                        "day": "Today" if i == 0 else dt.strftime("%a"),
                        "date": dt.strftime("%d %b"),
                        "max": round(d["temperature_2m_max"][i], 1),
                        "min": round(d["temperature_2m_min"][i], 1),
                        "rain_mm": round(d["precipitation_sum"][i], 1),
                        "rain_prob": int(d["precipitation_probability_max"][i] or 0),
                        "condition": dc,
                        "icon": di,
                    }
                )
            result = {
                "city": display_name,
                "temperature": round(cur["temperature_2m"], 1),
                "feels_like": round(cur.get("apparent_temperature", cur["temperature_2m"]), 1),
                "humidity": round(cur["relative_humidity_2m"]),
                "wind_speed": round(cur["wind_speed_10m"], 1),
                "rainfall": round(cur.get("precipitation", 0.0), 1),
                "pressure": round(cur.get("surface_pressure", 1012)),
                "condition": cond,
                "icon": icon,
                "daily": daily,
                "source": "Live (Open-Meteo)",
            }
            result["advisories"] = _weather_advisories(result)
            return result
    except Exception:
        pass

    # Deterministic realistic fallback keyed by city name so repeated lookups stay consistent
    seed = sum(ord(ch) for ch in clean_city.lower())
    base_temp = 24.0 + (seed % 10)
    humidity = 48 + (seed % 34)
    wind = 7.5 + (seed % 9)
    today = datetime.now()
    daily = []
    icons = [
        ("Partly Cloudy", "bi-cloud-sun-fill", 0.0, 15),
        ("Clear Sky", "bi-sun-fill", 0.0, 5),
        ("Light Rain", "bi-cloud-rain-fill", 4.5, 60),
        ("Partly Cloudy", "bi-cloud-sun-fill", 0.8, 25),
        ("Clear Sky", "bi-sun-fill", 0.0, 10),
        ("Rain Showers", "bi-cloud-rain-heavy-fill", 8.2, 72),
        ("Mainly Clear", "bi-sun", 0.0, 12),
    ]
    for i in range(7):
        idx = (seed + i) % len(icons)
        cond, ico, r_mm, r_prob = icons[idx]
        dt = today + timedelta(days=i)
        daily.append(
            {
                "day": "Today" if i == 0 else dt.strftime("%a"),
                "date": dt.strftime("%d %b"),
                "max": round(base_temp + 3.2 - (i % 3) * 0.8, 1),
                "min": round(base_temp - 5.5 + (i % 2) * 0.9, 1),
                "rain_mm": r_mm,
                "rain_prob": r_prob,
                "condition": cond,
                "icon": ico,
            }
        )
    result = {
        "city": clean_city.title(),
        "temperature": round(base_temp, 1),
        "feels_like": round(base_temp + 1.4, 1),
        "humidity": humidity,
        "wind_speed": round(wind, 1),
        "rainfall": daily[0]["rain_mm"],
        "pressure": 1011 + (seed % 8),
        "condition": daily[0]["condition"],
        "icon": daily[0]["icon"],
        "daily": daily,
        "source": "Local Agro Estimate",
    }
    result["advisories"] = _weather_advisories(result)
    return result


def _weather_advisories(w: dict) -> list[dict]:
    tips = []
    if w["wind_speed"] > 18:
        tips.append({"level": "warning", "title": "Spraying Alert", "text": "Wind speed is elevated — postpone pesticide/foliar spraying until gusts drop below 15 km/h."})
    else:
        tips.append({"level": "success", "title": "Good Spraying Window", "text": "Gentle wind conditions are suitable for early-morning foliar spraying or neem oil application."})

    rain_soon = any(d["rain_mm"] >= 4.0 for d in w["daily"][:2])
    if rain_soon:
        tips.append({"level": "info", "title": "Rain Expected Soon", "text": "Hold irrigation and fertilizer top-dressing for the next 24–48 hours to avoid nutrient runoff."})
    else:
        tips.append({"level": "primary", "title": "Dry Weather Planning", "text": "Low rainfall expected in the next 48 hours. Schedule drip irrigation in early morning hours."})

    if w["temperature"] >= 34:
        tips.append({"level": "danger", "title": "Heat Stress Watch", "text": "High daytime temperatures. Apply organic mulch around young plants and boost moisture check frequency."})
    elif w["humidity"] >= 78:
        tips.append({"level": "warning", "title": "Fungal Risk Alert", "text": "High humidity favors leaf blight and mildew. Run AgriBot scouting across dense foliage rows."})
    else:
        tips.append({"level": "success", "title": "Favorable Crop Climate", "text": "Temperature and humidity are comfortable for normal vegetative growth and field operations."})
    return tips


def compute_profit_estimate(area_acres: float, yield_per_acre_qtl: float, market_price_per_qtl: float, input_cost: float) -> dict:
    total_yield = round(area_acres * yield_per_acre_qtl, 2)
    gross = round(total_yield * market_price_per_qtl, 2)
    net = round(gross - input_cost, 2)
    roi = round((net / input_cost) * 100.0, 1) if input_cost > 0 else 0.0
    return {
        "total_yield_qtl": total_yield,
        "gross_revenue": gross,
        "net_profit": net,
        "roi_pct": roi,
    }
