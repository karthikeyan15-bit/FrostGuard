from __future__ import annotations

from typing import Any, Optional

# Detailed curated profiles for primary field & high-risk crops (preserved & tagged with category)
CROP_PROFILES: dict[str, dict[str, Any]] = {
    "tomato": {
        "id": "tomato",
        "name": "Tomato",
        "category": "Vegetables",
        "sub_category": "Solanaceous",
        "scientific_name": "Solanum lycopersicum",
        "varieties": ["Arka Rakshak", "Pusa Ruby", "Himsona", "US-440 Hybrid"],
        "stages": {
            "Seedling": {"stress_c": 13.0, "critical_c": 8.0, "frost_c": 2.0, "sensitivity": "High"},
            "Vegetative": {"stress_c": 12.0, "critical_c": 7.0, "frost_c": 1.5, "sensitivity": "Moderate"},
            "Flowering": {"stress_c": 13.0, "critical_c": 10.0, "frost_c": 2.0, "sensitivity": "Critical"},
            "Fruiting": {"stress_c": 11.5, "critical_c": 6.5, "frost_c": 1.5, "sensitivity": "High"},
        },
        "biology": (
            "Tomato pollen viability and pollen-tube elongation drop sharply when night temperatures fall below 13°C, "
            "causing flower drop, poor fruit set, and deformed fruit during flowering and early fruiting."
        ),
        "precautions": [
            "Apply light evening drip or furrow irrigation (moist soil absorbs daytime heat and releases latent warmth overnight).",
            "Spray 0.5% Potassium Nitrate (KNO3) or 0.1% Salicylic Acid foliar mist to strengthen cell membrane cold tolerance.",
            "Install temporary windbreaks or shade-net curtains along the windward north/north-east boundary before sunset.",
            "Use organic paddy straw or plastic mulch around root zones to reduce nocturnal soil heat loss.",
        ],
        "references": [
            "ICAR-IIHR — Solanaceous Vegetable Abiotic Stress Management",
            "FAO Crop Evapotranspiration & Horticultural Chilling Guidelines",
        ],
    },
    "potato": {
        "id": "potato",
        "name": "Potato",
        "category": "Vegetables",
        "sub_category": "Tubers & Bulbs",
        "scientific_name": "Solanum tuberosum",
        "varieties": ["Kufri Jyoti", "Kufri Bahar", "Kufri Pukhraj", "Kufri Chipsona-1"],
        "stages": {
            "Sprouting": {"stress_c": 10.0, "critical_c": 5.0, "frost_c": 1.0, "sensitivity": "Moderate"},
            "Vegetative": {"stress_c": 9.0, "critical_c": 4.0, "frost_c": 0.5, "sensitivity": "High"},
            "Tuber Initiation": {"stress_c": 11.0, "critical_c": 5.5, "frost_c": 1.0, "sensitivity": "Critical"},
            "Bulking": {"stress_c": 9.5, "critical_c": 4.0, "frost_c": 0.5, "sensitivity": "High"},
        },
        "biology": (
            "Potato haulms suffer cellular dehydration and leaf scorching under radiative cooling below 4°C, halting photosynthesis and "
            "tuber bulking. Cold, humid nights also increase susceptibility to late blight."
        ),
        "precautions": [
            "Irrigate ridges lightly in late afternoon before clear, calm cold nights to raise canopy micro-climate by 1.5–2°C.",
            "Maintain adequate potash nutrition and avoid excessive urea top-dressing immediately ahead of cold waves.",
            "Where frost warnings occur in Indo-Gangetic or hill plots, run brief pre-dawn micro-sprinklers or downwind smoke barriers.",
        ],
        "references": [
            "ICAR-CPRI Shimla — Frost & Cold Wave Management in Potato",
            "IMD Agromet Advisory Bulletin — Rabi Potato Protection",
        ],
    },
    "wheat": {
        "id": "wheat",
        "name": "Wheat",
        "category": "Field Crops",
        "sub_category": "Cereals",
        "scientific_name": "Triticum aestivum",
        "varieties": ["HD-2967", "HD-3086", "PBW-826", "DBW-187"],
        "stages": {
            "Tillering": {"stress_c": 6.0, "critical_c": 2.0, "frost_c": -1.0, "sensitivity": "Low"},
            "Booting": {"stress_c": 8.0, "critical_c": 3.5, "frost_c": 0.0, "sensitivity": "High"},
            "Heading / Anthesis": {"stress_c": 10.0, "critical_c": 5.0, "frost_c": 1.0, "sensitivity": "Critical"},
            "Grain Filling": {"stress_c": 8.0, "critical_c": 3.5, "frost_c": 0.0, "sensitivity": "Moderate"},
        },
        "biology": (
            "Vegetative wheat tolerates cool North Indian winters, but booting and anthesis stages are vulnerable to sudden frost "
            "or cold snaps below 5–8°C, resulting in pollen sterility and partially empty spikes."
        ),
        "precautions": [
            "Provide light surface irrigation during booting or anthesis cold alerts to buffer air temperature around spikes.",
            "Apply 0.5% Muriate of Potash (MOP) or 0.2% Sulphur spray to improve cellular osmotic cold tolerance.",
        ],
        "references": [
            "ICAR-IIWBR Karnal — Cold & Frost Contingency Plan for Wheat",
            "Agromet Advisory Services (GKMS) — North-West Plains Wheat",
        ],
    },
    "mustard": {
        "id": "mustard",
        "name": "Mustard",
        "category": "Spices",
        "sub_category": "Seed Spices",
        "scientific_name": "Brassica juncea",
        "varieties": ["Pusa Bold", "RH-749", "NRCHB-101", "Giriraj"],
        "stages": {
            "Vegetative": {"stress_c": 7.0, "critical_c": 2.5, "frost_c": -0.5, "sensitivity": "Low"},
            "Flowering": {"stress_c": 9.0, "critical_c": 4.0, "frost_c": 0.5, "sensitivity": "High"},
            "Pod Formation": {"stress_c": 8.0, "critical_c": 3.0, "frost_c": 0.0, "sensitivity": "Critical"},
        },
        "biology": (
            "In Rajasthan, Haryana, UP, and MP, radiative frost during mustard flowering and siliqua (pod) formation freezes high-moisture "
            "developing seeds, causing blackened pods and significant oilseed yield loss."
        ),
        "precautions": [
            "Apply light irrigation as soon as night minimums are forecast near or below 4°C under clear skies.",
            "Spray 0.1% Sulphuric Acid (1 ml/L) or 0.2% Thiourea at flowering/pod stage as recommended by ICAR-DRMR.",
            "Create gentle air circulation or smoke screens along north-western field bunds between 2 AM and 6 AM on frost nights.",
        ],
        "references": ["ICAR-DRMR Bharatpur — Frost Protection Advisory for Indian Mustard"],
    },
    "chickpea": {
        "id": "chickpea",
        "name": "Chickpea",
        "category": "Field Crops",
        "sub_category": "Pulses",
        "scientific_name": "Cicer arietinum",
        "varieties": ["JG-11", "Pusa-372", "GNG-1958", "RVG-202"],
        "stages": {
            "Vegetative": {"stress_c": 8.0, "critical_c": 3.0, "frost_c": 0.0, "sensitivity": "Low"},
            "Flowering": {"stress_c": 10.5, "critical_c": 5.0, "frost_c": 1.0, "sensitivity": "Critical"},
            "Pod Filling": {"stress_c": 9.0, "critical_c": 4.0, "frost_c": 0.5, "sensitivity": "High"},
        },
        "biology": (
            "Chickpea suffers chilling-induced flower abortion and pod drop when minimum temperatures dip below 10°C during flowering "
            "in Central and Northern India."
        ),
        "precautions": [
            "Give one light supplemental irrigation at pre-flowering/podding if a cold wave is forecast.",
            "Foliar spray of 2% Urea or 0.5% KNO3 helps sustain flowering under cold stress.",
        ],
        "references": ["ICAR-IIPR Kanpur — Rabi Pulses Cold Wave Mitigation"],
    },
    "grape": {
        "id": "grape",
        "name": "Grapes",
        "category": "Fruits",
        "sub_category": "Subtropical & Arid",
        "scientific_name": "Vitis vinifera",
        "varieties": ["Thompson Seedless", "Sharad Seedless", "Sonaka", "Manik Chaman"],
        "stages": {
            "Bud Break": {"stress_c": 11.0, "critical_c": 6.0, "frost_c": 1.5, "sensitivity": "Critical"},
            "Flowering": {"stress_c": 12.5, "critical_c": 8.0, "frost_c": 2.0, "sensitivity": "Critical"},
            "Veraison": {"stress_c": 11.0, "critical_c": 7.0, "frost_c": 1.5, "sensitivity": "High"},
            "Ripening": {"stress_c": 10.0, "critical_c": 6.0, "frost_c": 1.0, "sensitivity": "Moderate"},
        },
        "biology": (
            "Across Nashik, Sangli, Vijayapura, and Chikkaballapur vineyards, sharp night drops below 11°C stall sugar accumulation, "
            "induce berry cracking under cold dew, and elevate powdery mildew pressure."
        ),
        "precautions": [
            "Close vineyard perimeter shade nets overnight and defer late-evening canopy thinning.",
            "Run drip irrigation in early evening to increase soil heat storage before clear nights.",
            "Monitor morning leaf wetness and maintain preventive powdery mildew management.",
        ],
        "references": ["ICAR-NRC for Grapes Pune — Low Temperature & Chilling Vineyard Advisory"],
    },
    "banana": {
        "id": "banana",
        "name": "Banana",
        "category": "Fruits",
        "sub_category": "Tropical",
        "scientific_name": "Musa paradisiaca",
        "varieties": ["Grand Naine (G9)", "Robusta", "Yelakki", "Nendran"],
        "stages": {
            "Vegetative": {"stress_c": 13.5, "critical_c": 9.0, "frost_c": 3.0, "sensitivity": "High"},
            "Shooting / Flowering": {"stress_c": 14.0, "critical_c": 10.0, "frost_c": 3.5, "sensitivity": "Critical"},
            "Bunch Development": {"stress_c": 13.0, "critical_c": 9.0, "frost_c": 3.0, "sensitivity": "High"},
        },
        "biology": (
            "Banana is a tropical crop highly sensitive to chilling below 13°C, causing leaf margin necrosis, choked bunch emergence, "
            "and sub-epidermal latex browning that reduces market grade."
        ),
        "precautions": [
            "Cover developing bunches with perforated polyethylene bunch sleeves immediately.",
            "Keep root zones moist via evening drip and wrap exposed border pseudo-stems with dry banana trash.",
        ],
        "references": ["ICAR-NRCB Tiruchirappalli — Chilling Injury Protection in Banana"],
    },
    "apple": {
        "id": "apple",
        "name": "Apple",
        "category": "Fruits",
        "sub_category": "Temperate",
        "scientific_name": "Malus domestica",
        "varieties": ["Royal Delicious", "Gala", "Red Fuji", "Spur Varieties"],
        "stages": {
            "Dormant": {"stress_c": -5.0, "critical_c": -10.0, "frost_c": -15.0, "sensitivity": "Low"},
            "Pink Bud": {"stress_c": 2.0, "critical_c": -1.5, "frost_c": -3.0, "sensitivity": "High"},
            "Full Bloom": {"stress_c": 3.0, "critical_c": -0.5, "frost_c": -2.0, "sensitivity": "Critical"},
            "Fruit Set": {"stress_c": 3.5, "critical_c": 0.0, "frost_c": -1.5, "sensitivity": "Critical"},
        },
        "biology": (
            "In Himachal Pradesh, Uttarakhand, and Jammu & Kashmir orchards, spring frosts during pink-bud and full bloom "
            "freeze pistils and young fruitlets, leading to complete crop failure or russeting."
        ),
        "precautions": [
            "Keep orchard floor vegetation mowed short and soil firm/moist to maximize daytime solar heat absorption.",
            "Operate orchard heaters, smudge pots, or wind machines when temperatures approach 1°C during bloom.",
            "Apply anti-stress foliar sprays (Potassium / Boron) prior to predicted spring cold fronts.",
        ],
        "references": ["ICAR-CITH Srinagar & Dr. YSPUHF Nauni — Spring Frost Management in Apple"],
    },
    "chilli": {
        "id": "chilli",
        "name": "Green Chilli",
        "category": "Vegetables",
        "sub_category": "Solanaceous",
        "scientific_name": "Capsicum annuum",
        "varieties": ["Guntur Sannam", "Byadgi Kaddi", "Teja", "Pusa Jwala"],
        "stages": {
            "Seedling": {"stress_c": 13.0, "critical_c": 8.0, "frost_c": 2.0, "sensitivity": "High"},
            "Flowering": {"stress_c": 13.5, "critical_c": 9.5, "frost_c": 2.0, "sensitivity": "Critical"},
            "Fruiting": {"stress_c": 12.0, "critical_c": 7.5, "frost_c": 1.5, "sensitivity": "High"},
        },
        "biology": (
            "Chilli flowers abort rapidly below 12–13°C as pollen loses viability, resulting in heavy blossom drop "
            "and stunted or misshapen pods."
        ),
        "precautions": [
            "Provide evening micro-irrigation and mulch raised beds with paddy straw.",
            "Spray Boron + Calcium or Potassium Nitrate before cold snaps to sustain flower retention.",
        ],
        "references": ["ICAR-IIVR / IIHR — Capsicum & Chilli Cold-Stress Advisory"],
    },
    "onion": {
        "id": "onion",
        "name": "Onion",
        "category": "Vegetables",
        "sub_category": "Tubers & Bulbs",
        "scientific_name": "Allium cepa",
        "varieties": ["Bhima Super", "N-53", "Agrifound Light Red", "Arka Kalyan"],
        "stages": {
            "Vegetative": {"stress_c": 9.0, "critical_c": 4.0, "frost_c": 0.0, "sensitivity": "Low"},
            "Bulb Initiation": {"stress_c": 10.5, "critical_c": 5.5, "frost_c": 1.0, "sensitivity": "Moderate"},
            "Bulb Maturity": {"stress_c": 11.0, "critical_c": 6.0, "frost_c": 1.0, "sensitivity": "Moderate"},
        },
        "biology": (
            "Extended cool periods below 10°C during vegetative and early bulbing stages trigger premature bolting (seed stalk emergence), "
            "reducing marketable bulb weight and storage life."
        ),
        "precautions": [
            "Maintain uniform soil moisture during cool spells and avoid sudden water stress.",
            "Remove early bolted flower stalks promptly to redirect photosynthates into the bulb.",
        ],
        "references": ["ICAR-DOGR Rajgurunagar — Bolting & Winter Onion Management"],
    },
    "mango": {
        "id": "mango",
        "name": "Mango",
        "category": "Fruits",
        "sub_category": "Tropical",
        "scientific_name": "Mangifera indica",
        "varieties": ["Alphonso", "Dasheri", "Banganapalli", "Kesar"],
        "stages": {
            "Panicle Emergence": {"stress_c": 11.5, "critical_c": 7.0, "frost_c": 2.0, "sensitivity": "High"},
            "Flowering": {"stress_c": 13.0, "critical_c": 9.0, "frost_c": 2.5, "sensitivity": "Critical"},
            "Marble Fruit": {"stress_c": 11.0, "critical_c": 6.5, "frost_c": 2.0, "sensitivity": "High"},
        },
        "biology": (
            "Cold snaps below 12°C during mango panicle emergence and flowering suppress pollinator activity, reduce hermaphrodite flower "
            "fertility, and increase panicle malformation."
        ),
        "precautions": [
            "Keep orchard basin soil lightly irrigated before cold nights to moderate orchard air temperature.",
            "Avoid unnecessary chemical sprays during cold mornings; protect nursery/young grafts with dry thatch shelters.",
        ],
        "references": ["ICAR-CISH Lucknow — Mango Winter Flowering & Cold Protection"],
    },
    "coffee": {
        "id": "coffee",
        "name": "Coffee",
        "category": "Spices & Plantation",
        "sub_category": "Plantation Crops",
        "scientific_name": "Coffea arabica",
        "varieties": ["Selection 795", "Chandragiri", "Cauvery"],
        "stages": {
            "Blossom Bud": {"stress_c": 12.0, "critical_c": 7.5, "frost_c": 2.0, "sensitivity": "High"},
            "Flowering": {"stress_c": 13.0, "critical_c": 8.5, "frost_c": 2.5, "sensitivity": "Critical"},
            "Berry Development": {"stress_c": 11.0, "critical_c": 6.5, "frost_c": 1.5, "sensitivity": "Moderate"},
        },
        "biology": (
            "In Western Ghats and Eastern Ghats coffee estates, cold valley air drainage below 8–10°C causes die-back of tender shoots "
            "and uneven blossom opening."
        ),
        "precautions": [
            "Maintain two-tier shade canopy in valley frost pockets to trap outgoing longwave radiation overnight.",
            "Avoid clearing ground cover in low-lying pockets during peak winter months.",
        ],
        "references": ["Coffee Board of India (CCRI) — Estate Cold Pocket Advisory"],
    },
}

# Family thermal & agronomic templates for the complete Indian Horticulture Knowledge Base
_FAMILY_TEMPLATES: dict[str, dict[str, Any]] = {
    "tropical_warm": {
        "stages": {
            "Seedling / Nursery": {"stress_c": 13.5, "critical_c": 9.0, "frost_c": 3.0, "sensitivity": "High"},
            "Vegetative": {"stress_c": 12.5, "critical_c": 8.0, "frost_c": 2.5, "sensitivity": "High"},
            "Flowering": {"stress_c": 14.0, "critical_c": 10.0, "frost_c": 3.0, "sensitivity": "Critical"},
            "Fruiting / Harvest": {"stress_c": 12.5, "critical_c": 8.0, "frost_c": 2.0, "sensitivity": "High"},
        },
        "biology": "Tropical and warm-season crops experience chilling membrane injury, slowed root water uptake, and poor pollination when night temperatures fall below 12–14°C.",
        "precautions": [
            "Apply light evening drip irrigation to retain daytime warmth in the root zone.",
            "Mulch beds or tree basins with organic straw to reduce nocturnal radiative heat loss.",
            "Use temporary windbreaks or agro-shade nets on windward boundaries during cold spells.",
        ],
        "references": ["ICAR Horticultural Division — Tropical Crop Cold Stress Advisory", "NHB India Guidelines"],
    },
    "solanaceous_cucurbit": {
        "stages": {
            "Nursery / Seedling": {"stress_c": 13.0, "critical_c": 8.5, "frost_c": 2.0, "sensitivity": "High"},
            "Vegetative": {"stress_c": 11.5, "critical_c": 7.0, "frost_c": 1.5, "sensitivity": "Moderate"},
            "Flowering": {"stress_c": 13.0, "critical_c": 9.5, "frost_c": 2.0, "sensitivity": "Critical"},
            "Fruiting": {"stress_c": 11.5, "critical_c": 7.0, "frost_c": 1.5, "sensitivity": "High"},
        },
        "biology": "Warm-season vegetables and cucurbits suffer pollen sterility, flower drop, and chilling-induced vine wilting when minimum temperatures dip below 12–13°C.",
        "precautions": [
            "Provide light evening irrigation and apply organic straw or plastic mulch along beds.",
            "Use low-tunnel polycovers or row covers over young vines/seedlings on clear, calm nights.",
            "Foliar spray of 0.5% Potassium Nitrate (KNO3) improves osmotic cold tolerance.",
        ],
        "references": ["ICAR-IIVR Varanasi — Vegetable Frost & Cold Wave Mitigation"],
    },
    "cool_cole_root": {
        "stages": {
            "Seedling": {"stress_c": 7.0, "critical_c": 3.0, "frost_c": 0.0, "sensitivity": "Moderate"},
            "Vegetative": {"stress_c": 5.0, "critical_c": 1.5, "frost_c": -1.0, "sensitivity": "Low"},
            "Curd / Root Bulking": {"stress_c": 6.5, "critical_c": 2.0, "frost_c": -0.5, "sensitivity": "Moderate"},
            "Maturity": {"stress_c": 5.5, "critical_c": 1.5, "frost_c": -1.0, "sensitivity": "Low"},
        },
        "biology": "Cole, root, and cool-season leafy crops tolerate cool weather well, though sub-4°C radiative frosts can cause curd browning, buttoning, or leaf-tip scorching.",
        "precautions": [
            "Give light afternoon irrigation ahead of clear frost nights to keep soil heat active.",
            "Maintain balanced boron and potassium nutrition to prevent curd/root splitting under cold snaps.",
        ],
        "references": ["ICAR-IARI New Delhi — Winter Vegetable Production & Frost Guide"],
    },
    "subtropical_citrus": {
        "stages": {
            "Vegetative Flush": {"stress_c": 10.5, "critical_c": 5.5, "frost_c": 1.0, "sensitivity": "Moderate"},
            "Flowering": {"stress_c": 12.0, "critical_c": 7.5, "frost_c": 1.5, "sensitivity": "Critical"},
            "Fruit Set": {"stress_c": 11.0, "critical_c": 6.5, "frost_c": 1.0, "sensitivity": "High"},
            "Maturity": {"stress_c": 9.0, "critical_c": 4.5, "frost_c": 0.5, "sensitivity": "Moderate"},
        },
        "biology": "Subtropical fruit and citrus orchards suffer blossom drop, fruit splitting, and tender shoot die-back when night minimums drop sharply below 6–10°C.",
        "precautions": [
            "Irrigate orchard basins lightly before forecasted cold waves and wrap young trunks with gunny/straw.",
            "Avoid pruning tender shoots during peak winter cold alerts.",
        ],
        "references": ["ICAR-CCRI Nagpur & CIAH Bikaner — Subtropical & Citrus Cold Advisory"],
    },
    "temperate_orchard": {
        "stages": {
            "Dormant": {"stress_c": -4.0, "critical_c": -9.0, "frost_c": -14.0, "sensitivity": "Low"},
            "Bud Swell / Pink Bud": {"stress_c": 2.5, "critical_c": -1.0, "frost_c": -2.5, "sensitivity": "High"},
            "Full Bloom": {"stress_c": 3.5, "critical_c": 0.0, "frost_c": -1.5, "sensitivity": "Critical"},
            "Fruit Set": {"stress_c": 4.0, "critical_c": 0.5, "frost_c": -1.0, "sensitivity": "Critical"},
        },
        "biology": "Temperate fruits require winter chilling in dormancy, but spring frosts during bud-swell and bloom freeze reproductive tissues and cause severe fruit drop.",
        "precautions": [
            "Keep orchard floor grass short and soil moist so daytime solar warmth radiates overnight.",
            "Deploy orchard heaters, wind machines, or anti-frost micro-sprinklers if bloom temperatures near 0°C.",
        ],
        "references": ["ICAR-CITH Srinagar — Temperate Fruit Spring Frost Contingency"],
    },
    "spice_seed": {
        "stages": {
            "Vegetative": {"stress_c": 8.0, "critical_c": 3.5, "frost_c": 0.0, "sensitivity": "Moderate"},
            "Flowering": {"stress_c": 10.5, "critical_c": 5.5, "frost_c": 1.0, "sensitivity": "Critical"},
            "Seed Setting": {"stress_c": 9.5, "critical_c": 4.5, "frost_c": 0.5, "sensitivity": "Critical"},
        },
        "biology": "Seed spices (cumin, coriander, fennel, fenugreek, ajwain) in arid/semi-arid belts are highly vulnerable to frost and cold winds during flowering and umbel seed setting.",
        "precautions": [
            "Irrigate lightly in late afternoon before clear, calm cold nights.",
            "Spray 0.1% Sulphuric Acid or 0.2% Thiourea at flowering/seed-set on ICAR-NRCSS frost alert.",
            "Create windbreak barriers along the north-west field edge.",
        ],
        "references": ["ICAR-NRCSS Ajmer — Frost Protection in Seed Spices"],
    },
    "spice_rhizome_tropical": {
        "stages": {
            "Sprouting": {"stress_c": 13.0, "critical_c": 8.5, "frost_c": 2.5, "sensitivity": "High"},
            "Vegetative / Tillering": {"stress_c": 12.0, "critical_c": 7.5, "frost_c": 2.0, "sensitivity": "Moderate"},
            "Flowering / Pod / Rhizome": {"stress_c": 13.0, "critical_c": 8.5, "frost_c": 2.0, "sensitivity": "High"},
        },
        "biology": "Rhizome and tropical forest-fringe spices depend on warm, humid microclimates; sudden chill below 10–12°C slows rhizome/pod filling and scorches foliage.",
        "precautions": [
            "Maintain thick leaf-litter mulch and overhead shade trees in agroforestry/forest-fringe plots.",
            "Ensure gentle evening moisture without waterlogging.",
        ],
        "references": ["ICAR-IISR Kozhikode — Spice Crop Climate Resilience Guidelines"],
    },
    "floriculture": {
        "stages": {
            "Vegetative": {"stress_c": 11.0, "critical_c": 6.0, "frost_c": 1.5, "sensitivity": "Moderate"},
            "Bud Initiation": {"stress_c": 12.5, "critical_c": 8.0, "frost_c": 2.0, "sensitivity": "High"},
            "Full Bloom / Harvest": {"stress_c": 12.0, "critical_c": 7.5, "frost_c": 1.5, "sensitivity": "Critical"},
        },
        "biology": "Cold nights below 10–12°C delay flower bud opening, cause petal bluing/necrosis, and shorten vase life in both open-field loose flowers and polyhouse cut flowers.",
        "precautions": [
            "Roll down polyhouse side curtains before 4:30 PM to trap daytime solar heat inside.",
            "In open flower beds, apply light evening drip and mist 0.3% Potassium Sulphate ahead of cold nights.",
        ],
        "references": ["ICAR-DFR Pune — Floriculture Protected & Open-Field Cold Advisory"],
    },
}

# Complete Categorized Horticulture & Crop Knowledge Base
_CATALOG_ENTRIES: list[tuple[str, str, str, str, str]] = [
    # 1. Vegetables — Tubers & Bulbs
    ("sweet_potato", "Sweet Potato", "Vegetables", "Tubers & Bulbs", "tropical_warm"),
    ("yam", "Yam (Suran)", "Vegetables", "Tubers & Bulbs", "tropical_warm"),
    ("colocasia", "Colocasia (Arbi)", "Vegetables", "Tubers & Bulbs", "tropical_warm"),
    ("tapioca", "Tapioca (Cassava)", "Vegetables", "Tubers & Bulbs", "tropical_warm"),
    # 1. Vegetables — Solanaceous
    ("brinjal", "Brinjal (Eggplant)", "Vegetables", "Solanaceous", "solanaceous_cucurbit"),
    ("capsicum", "Capsicum (Bell Pepper)", "Vegetables", "Solanaceous", "solanaceous_cucurbit"),
    # 1. Vegetables — Gourds & Melons
    ("bottle_gourd", "Bottle Gourd (Lauki)", "Vegetables", "Gourds & Melons", "solanaceous_cucurbit"),
    ("bitter_gourd", "Bitter Gourd (Karela)", "Vegetables", "Gourds & Melons", "solanaceous_cucurbit"),
    ("ridge_gourd", "Ridge Gourd (Turai)", "Vegetables", "Gourds & Melons", "solanaceous_cucurbit"),
    ("snake_gourd", "Snake Gourd (Chichinda)", "Vegetables", "Gourds & Melons", "solanaceous_cucurbit"),
    ("ash_gourd", "Ash Gourd (Petha)", "Vegetables", "Gourds & Melons", "solanaceous_cucurbit"),
    ("pointed_gourd", "Pointed Gourd (Parwal)", "Vegetables", "Gourds & Melons", "solanaceous_cucurbit"),
    ("ivy_gourd", "Ivy Gourd (Tindora)", "Vegetables", "Gourds & Melons", "solanaceous_cucurbit"),
    ("pumpkin", "Pumpkin", "Vegetables", "Gourds & Melons", "solanaceous_cucurbit"),
    ("cucumber", "Cucumber", "Vegetables", "Gourds & Melons", "solanaceous_cucurbit"),
    ("watermelon", "Watermelon", "Vegetables", "Gourds & Melons", "solanaceous_cucurbit"),
    ("muskmelon", "Muskmelon", "Vegetables", "Gourds & Melons", "solanaceous_cucurbit"),
    # 1. Vegetables — Cole Crops
    ("cabbage", "Cabbage", "Vegetables", "Cole Crops", "cool_cole_root"),
    ("cauliflower", "Cauliflower", "Vegetables", "Cole Crops", "cool_cole_root"),
    ("broccoli", "Broccoli", "Vegetables", "Cole Crops", "cool_cole_root"),
    ("knol_khol", "Knol-Khol (Kohlrabi)", "Vegetables", "Cole Crops", "cool_cole_root"),
    # 1. Vegetables — Root Crops
    ("carrot", "Carrot", "Vegetables", "Root Crops", "cool_cole_root"),
    ("radish", "Radish", "Vegetables", "Root Crops", "cool_cole_root"),
    ("beetroot", "Beetroot", "Vegetables", "Root Crops", "cool_cole_root"),
    ("turnip", "Turnip", "Vegetables", "Root Crops", "cool_cole_root"),
    # 1. Vegetables — Pods & Legumes
    ("okra", "Okra (Bhindi)", "Vegetables", "Pods & Legumes", "tropical_warm"),
    ("green_peas", "Green Peas", "Vegetables", "Pods & Legumes", "cool_cole_root"),
    ("french_beans", "French Beans", "Vegetables", "Pods & Legumes", "solanaceous_cucurbit"),
    ("cluster_beans", "Cluster Beans (Guar)", "Vegetables", "Pods & Legumes", "tropical_warm"),
    ("cowpea", "Cowpea (Lobia)", "Vegetables", "Pods & Legumes", "tropical_warm"),
    ("drumstick", "Drumstick (Moringa)", "Vegetables", "Pods & Legumes", "tropical_warm"),
    # 1. Vegetables — Leafy Greens
    ("spinach", "Spinach (Palak)", "Vegetables", "Leafy Greens", "cool_cole_root"),
    ("fenugreek_leaves", "Fenugreek Leaves (Methi)", "Vegetables", "Leafy Greens", "cool_cole_root"),
    ("amaranth", "Amaranth (Chaulai)", "Vegetables", "Leafy Greens", "tropical_warm"),
    ("mustard_greens", "Mustard Greens (Sarson)", "Vegetables", "Leafy Greens", "cool_cole_root"),
    ("coriander_leaves", "Coriander Leaves", "Vegetables", "Leafy Greens", "cool_cole_root"),
    ("curry_leaves", "Curry Leaves", "Vegetables", "Leafy Greens", "tropical_warm"),
    ("mint", "Mint (Pudina)", "Vegetables", "Leafy Greens", "cool_cole_root"),
    # 2. Spices — Seed Spices
    ("cumin", "Cumin (Jeera)", "Spices", "Seed Spices", "spice_seed"),
    ("coriander_seed", "Coriander (Dhaniya)", "Spices", "Seed Spices", "spice_seed"),
    ("fennel", "Fennel (Saunf)", "Spices", "Seed Spices", "spice_seed"),
    ("fenugreek_seed", "Fenugreek (Methi)", "Spices", "Seed Spices", "spice_seed"),
    ("carom_seeds", "Carom Seeds (Ajwain)", "Spices", "Seed Spices", "spice_seed"),
    ("dill", "Dill (Suva)", "Spices", "Seed Spices", "spice_seed"),
    ("nigella", "Nigella (Kalonji)", "Spices", "Seed Spices", "spice_seed"),
    ("poppy_seeds", "Poppy Seeds (Khus Khus)", "Spices", "Seed Spices", "spice_seed"),
    # 2. Spices — Rhizome & Bulb
    ("turmeric", "Turmeric (Haldi)", "Spices", "Rhizome & Bulb", "spice_rhizome_tropical"),
    ("ginger", "Ginger (Adrak)", "Spices", "Rhizome & Bulb", "spice_rhizome_tropical"),
    ("garlic", "Garlic", "Spices", "Rhizome & Bulb", "cool_cole_root"),
    ("mango_ginger", "Mango Ginger (Amba Haldi)", "Spices", "Rhizome & Bulb", "spice_rhizome_tropical"),
    # 2. Spices — Fruit, Berry & Pod
    ("red_chilli", "Red Chilli", "Spices", "Fruit, Berry & Pod", "solanaceous_cucurbit"),
    ("black_pepper", "Black Pepper", "Spices", "Fruit, Berry & Pod", "spice_rhizome_tropical"),
    ("small_cardamom", "Small Cardamom (Elaichi)", "Spices", "Fruit, Berry & Pod", "spice_rhizome_tropical"),
    ("large_cardamom", "Large Cardamom", "Spices", "Fruit, Berry & Pod", "cool_cole_root"),
    ("tamarind", "Tamarind", "Spices", "Fruit, Berry & Pod", "tropical_warm"),
    ("kokum", "Kokum", "Spices", "Fruit, Berry & Pod", "tropical_warm"),
    ("star_anise", "Star Anise", "Spices", "Fruit, Berry & Pod", "cool_cole_root"),
    ("vanilla", "Vanilla", "Spices", "Fruit, Berry & Pod", "spice_rhizome_tropical"),
    # 2. Spices — Bark, Bud & Floral
    ("cinnamon", "Cinnamon (Dalchini)", "Spices", "Bark, Bud & Floral", "spice_rhizome_tropical"),
    ("cassia", "Cassia (Tejpatta)", "Spices", "Bark, Bud & Floral", "spice_rhizome_tropical"),
    ("clove", "Clove (Laung)", "Spices", "Bark, Bud & Floral", "spice_rhizome_tropical"),
    ("nutmeg", "Nutmeg (Jaiphal)", "Spices", "Bark, Bud & Floral", "spice_rhizome_tropical"),
    ("mace", "Mace (Javitri)", "Spices", "Bark, Bud & Floral", "spice_rhizome_tropical"),
    ("saffron", "Saffron (Kesar)", "Spices", "Bark, Bud & Floral", "temperate_orchard"),
    # 3. Fruits — Tropical
    ("papaya", "Papaya", "Fruits", "Tropical", "tropical_warm"),
    ("guava", "Guava", "Fruits", "Tropical", "subtropical_citrus"),
    ("pineapple", "Pineapple", "Fruits", "Tropical", "tropical_warm"),
    ("jackfruit", "Jackfruit", "Fruits", "Tropical", "tropical_warm"),
    ("sapota", "Sapota (Chikoo)", "Fruits", "Tropical", "tropical_warm"),
    ("custard_apple", "Custard Apple (Sitaphal)", "Fruits", "Tropical", "subtropical_citrus"),
    ("coconut", "Coconut", "Fruits", "Tropical", "tropical_warm"),
    ("cashew_apple", "Cashew Apple", "Fruits", "Tropical", "tropical_warm"),
    # 3. Fruits — Subtropical & Arid
    ("pomegranate", "Pomegranate", "Fruits", "Subtropical & Arid", "subtropical_citrus"),
    ("litchi", "Litchi", "Fruits", "Subtropical & Arid", "subtropical_citrus"),
    ("fig", "Fig (Anjeer)", "Fruits", "Subtropical & Arid", "subtropical_citrus"),
    ("amla", "Amla (Indian Gooseberry)", "Fruits", "Subtropical & Arid", "subtropical_citrus"),
    ("ber", "Ber (Indian Jujube)", "Fruits", "Subtropical & Arid", "subtropical_citrus"),
    ("jamun", "Jamun (Java Plum)", "Fruits", "Subtropical & Arid", "subtropical_citrus"),
    ("bael", "Bael (Wood Apple)", "Fruits", "Subtropical & Arid", "subtropical_citrus"),
    ("phalsa", "Phalsa", "Fruits", "Subtropical & Arid", "subtropical_citrus"),
    ("date_palm", "Date Palm", "Fruits", "Subtropical & Arid", "subtropical_citrus"),
    # 3. Fruits — Citrus
    ("mandarin_orange", "Mandarin Orange (Santra)", "Fruits", "Citrus", "subtropical_citrus"),
    ("sweet_lime", "Sweet Lime (Mosambi)", "Fruits", "Citrus", "subtropical_citrus"),
    ("kagzi_lime", "Kagzi Lime", "Fruits", "Citrus", "subtropical_citrus"),
    ("lemon", "Lemon", "Fruits", "Citrus", "subtropical_citrus"),
    ("pomelo", "Pomelo (Chakotra)", "Fruits", "Citrus", "subtropical_citrus"),
    # 3. Fruits — Temperate
    ("pear", "Pear", "Fruits", "Temperate", "temperate_orchard"),
    ("peach", "Peach", "Fruits", "Temperate", "temperate_orchard"),
    ("plum", "Plum", "Fruits", "Temperate", "temperate_orchard"),
    ("apricot", "Apricot", "Fruits", "Temperate", "temperate_orchard"),
    ("cherry", "Cherry", "Fruits", "Temperate", "temperate_orchard"),
    ("walnut", "Walnut", "Fruits", "Temperate", "temperate_orchard"),
    ("almond", "Almond", "Fruits", "Temperate", "temperate_orchard"),
    ("kiwi", "Kiwi", "Fruits", "Temperate", "temperate_orchard"),
    ("strawberry", "Strawberry", "Fruits", "Temperate", "temperate_orchard"),
    # 4. Flowers — Loose Flowers
    ("marigold", "Marigold (Genda)", "Flowers", "Loose Flowers", "floriculture"),
    ("jasmine", "Jasmine (Mogra / Mallige)", "Flowers", "Loose Flowers", "floriculture"),
    ("chrysanthemum", "Chrysanthemum (Shevanti)", "Flowers", "Loose Flowers", "floriculture"),
    ("crossandra", "Crossandra (Kanakambaram)", "Flowers", "Loose Flowers", "floriculture"),
    ("tuberose", "Tuberose (Rajnigandha)", "Flowers", "Loose Flowers", "floriculture"),
    ("hibiscus", "Hibiscus", "Flowers", "Loose Flowers", "floriculture"),
    ("china_aster", "China Aster", "Flowers", "Loose Flowers", "floriculture"),
    ("gaillardia", "Gaillardia", "Flowers", "Loose Flowers", "floriculture"),
    ("lotus", "Lotus", "Flowers", "Loose Flowers", "floriculture"),
    ("champaka", "Champaka", "Flowers", "Loose Flowers", "floriculture"),
    # 4. Flowers — Cut Flowers
    ("rose", "Rose", "Flowers", "Cut Flowers", "floriculture"),
    ("carnation", "Carnation", "Flowers", "Cut Flowers", "floriculture"),
    ("gerbera", "Gerbera", "Flowers", "Cut Flowers", "floriculture"),
    ("gladiolus", "Gladiolus", "Flowers", "Cut Flowers", "floriculture"),
    ("orchid", "Orchid", "Flowers", "Cut Flowers", "floriculture"),
    ("anthurium", "Anthurium", "Flowers", "Cut Flowers", "floriculture"),
    ("lilium", "Lilium", "Flowers", "Cut Flowers", "floriculture"),
    ("bird_of_paradise", "Bird of Paradise", "Flowers", "Cut Flowers", "floriculture"),
    ("heliconia", "Heliconia", "Flowers", "Cut Flowers", "floriculture"),
]

for cid, cname, cat, subcat, tpl_key in _CATALOG_ENTRIES:
    if cid not in CROP_PROFILES:
        tpl = _FAMILY_TEMPLATES[tpl_key]
        CROP_PROFILES[cid] = {
            "id": cid,
            "name": cname,
            "category": cat,
            "sub_category": subcat,
            "scientific_name": f"{cat} • {subcat}",
            "varieties": ["Standard / Local Cultivar", "Improved High-Yield Variety"],
            "stages": tpl["stages"],
            "biology": tpl["biology"],
            "precautions": tpl["precautions"],
            "references": tpl["references"],
        }


def list_crops() -> list[dict[str, Any]]:
    return [
        {
            "id": c["id"],
            "name": c["name"],
            "category": c.get("category", "Field Crops"),
            "sub_category": c.get("sub_category", "General"),
            "scientific_name": c["scientific_name"],
            "varieties": c["varieties"],
            "stages": list(c["stages"].keys()),
        }
        for c in CROP_PROFILES.values()
    ]


def get_crop_profile(crop_id: str, growth_stage: Optional[str] = None) -> dict[str, Any]:
    cid = (crop_id or "tomato").lower().strip()
    crop = CROP_PROFILES.get(cid, CROP_PROFILES["tomato"])
    stages = crop["stages"]
    stage_name = growth_stage if growth_stage in stages else list(stages.keys())[0]
    thresholds = stages[stage_name]
    return {
        "id": crop["id"],
        "name": crop["name"],
        "category": crop.get("category", "Field Crops"),
        "sub_category": crop.get("sub_category", "General"),
        "scientific_name": crop["scientific_name"],
        "varieties": crop["varieties"],
        "selected_stage": stage_name,
        "available_stages": list(stages.keys()),
        "thresholds": thresholds,
        "biology": crop["biology"],
        "precautions": crop["precautions"],
        "references": crop["references"],
    }
