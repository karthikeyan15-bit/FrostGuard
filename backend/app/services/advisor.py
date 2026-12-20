from __future__ import annotations

import json
from typing import Any

from groq import AsyncGroq

from ..config import get_settings
from .translator import translate_text

try:
    from strands import Agent, tool  # type: ignore
    from strands.models.openai import OpenAIModel  # type: ignore

    STRANDS_AVAILABLE = True
except Exception:
    STRANDS_AVAILABLE = False

    def tool(fn):  # type: ignore
        return fn


def _build_deterministic_advice(
    question: str,
    location_name: str,
    climate: dict[str, Any],
    crop_profile: dict[str, Any],
    soil: dict[str, Any],
    ml_result: dict[str, Any],
    rules_risk: dict[str, Any],
) -> dict[str, Any]:
    curr = climate["current"]
    tom = climate["tomorrow_forecast"]
    tmin = rules_risk["forecast_tmin_c"]
    stress_c = crop_profile["thresholds"]["stress_c"]
    crop_name = crop_profile["name"]
    stage = crop_profile["selected_stage"]
    level = rules_risk["overall_risk_level"]
    soil_m = float(soil["soil_moisture_m3"])
    wind_ms = float(curr.get("wind_speed_ms", 0.0))
    cloud = float(curr.get("cloud_cover_pct", 0.0))
    q_low = question.lower()
    remedies = (rules_risk.get("remedy_plan") or {}).get("remedies", [])
    top_rem = remedies[0] if remedies else None

    # Out-of-scope / unmeasured queries -> never invent prices, NPK lab numbers, or pesticides
    if any(w in q_low for w in ["price", "mandi", "rate", "loan", "subsidy", "insecticide", "pesticide", "npk lab", "market"]):
        answer = (
            f"I only have verified live weather, soil temperature/moisture, and cold-stress data for **{location_name}** (`{curr['temperature_c']}°C` now, `{tmin}°C` tonight low).\n\n"
            f"I do not have market prices, subsidies, lab soil NPK reports, or pesticide recommendations — please verify those directly with your local Krishi Vigyan Kendra (KVK) or state agriculture officer so you get exact local figures."
        )
    elif any(w in q_low for w in ["irrigat", "water", "drip", "furrow", "sprinkler"]):
        if tmin > stress_c + 1.5 and level == "LOW":
            answer = (
                f"**No extra evening watering needed for cold protection tonight.**\n\n"
                f"- **Measured Forecast:** Night low at **{location_name}** is `{tmin}°C`, which stays safely above the **{crop_name} ({stage})** safe limit (`{stress_c}°C`).\n"
                f"- **Soil Check:** Current topsoil moisture is `{soil_m:.2f}` ({soil['moisture_status']}). Continue normal watering based on crop need."
            )
        elif soil_m >= 0.28:
            answer = (
                f"**Skip watering tonight — your soil is already wet.**\n\n"
                f"- **Measured Soil Moisture:** `{soil_m:.2f}` ({soil['moisture_status']}) with humidity `{curr['humidity_pct']}%`.\n"
                f"- **Practical Step:** Keep drains clear so cold water does not sit near roots. Rely on dry mulch or Potash leaf spray (`75 g` in `15 L` tank) instead."
            )
        else:
            answer = (
                f"**Yes — give light evening watering between 4:00 and 5:30 PM.**\n\n"
                f"- **Why:** Night low is forecast at `{tmin}°C` (vs `{stress_c}°C` limit for {crop_name} {stage}), and soil is `{soil['moisture_status']}` (`{soil_m:.2f}`).\n"
                f"- **How much:** Run drip or shallow furrow water for **15–20 minutes** only to dampen the top soil (do not waterlog). Moist soil traps daytime heat and keeps plant air 1–2°C warmer."
            )
    elif any(w in q_low for w in ["spray", "potash", "fertiliz", "dose", "acre", "tank"]):
        answer = (
            f"**Simple Practical Tank Dose for {crop_name} ({stage}) at {location_name}:**\n\n"
            + (
                f"- **Tonight's Weather Check:** Safe limit `{stress_c}°C` vs forecast low `{tmin}°C` ({level} risk).\n"
                f"- **How to Mix (Per 15 L Backpack Sprayer):** Dissolve **75 g Water-Soluble Potash (`0:0:50`)** in **15 litres** of clean water (~**1 kg in 200 L water per acre** = 13 tanks).\n"
                f"- **Best Time:** Spray a light mist between **3:00 – 5:00 PM** so leaves dry before dark. *(Only use chemicals/rates verified on the pack or advised by your local KVK officer.)*"
                if level != "LOW"
                else f"- **Tonight's Weather Check:** Night low (`{tmin}°C`) is safely above `{stress_c}°C`. No emergency cold-stress spray is needed tonight — stick to your regular fertilizer schedule."
            )
        )
    elif any(w in q_low for w in ["mulch", "cover", "wind", "smoke", "straw", "net", "curtain"]):
        answer = (
            f"**Practical Field Cover Plan for {location_name}:**\n\n"
            f"- **Measured Night Conditions:** Sky cloud cover `{cloud:.0f}%`, wind speed `{curr['wind_speed_kmh']} km/h`, forecast low `{tmin}°C`.\n"
            f"- **What to Do Before 6:00 PM:** Spread **2 inches (5 cm) of dry straw or dry grass** around the root base to hold soil heat, and put shade net / plastic / gunny cloth on the cold north wind side.\n"
            + (
                "- **Early Morning (2–6 AM):** Since frost conditions may form (`<= 4°C`), keep safe dry-leaf smudge mounds ready on the upwind edge."
                if tmin <= 4.0
                else f"- **No Smoke Needed:** Forecast low (`{tmin}°C`) is above freezing, so simple straw mulch and side cover are enough."
            )
        )
    elif any(w in q_low for w in ["temp", "frost", "cold", "why", "vulnerab", "risk", "tonight", "likely"]):
        frost_likely = "Yes, frost watch is active" if tmin <= 4.0 or rules_risk["frost_rules_status"] != "MINIMAL" else "No freezing frost expected"
        answer = (
            f"**Tonight's Practical Weather & Crop Risk Summary — {location_name}:**\n\n"
            f"- **Forecast Temperature:** Now `{curr['temperature_c']}°C` → Tonight low `{tmin}°C` (Tomorrow `{tom['tmin_c']}°C – {tom['tmax_c']}°C`).\n"
            f"- **Frost Check:** **{frost_likely}** (Wind `{wind_ms:.1f} m/s`, Clouds `{cloud:.0f}%`, Dew Point `{curr['dew_point_c']}°C`).\n"
            f"- **Crop Sensitivity ({crop_name} • {stage}):** Cold stress starts at `{stress_c}°C` (`{level}` risk).\n"
            + (f"- **First Practical Step:** **{top_rem['title']}** ({top_rem['timing']}) — {top_rem['action']}" if top_rem else "")
        )
    else:
        answer = (
            f"**Practical Action Plan for {crop_name} ({stage}) at {location_name}:**\n\n"
            f"- **1. Measured Field Weather:** Current `{curr['temperature_c']}°C`, tonight low **`{tmin}°C`** vs safe limit `{stress_c}°C` (**{level}** risk), soil `{soil['moisture_status']}` (`{soil['soil_temp_0cm_c']}°C` at surface).\n"
            + (
                f"- **2. Priority Action Now ({top_rem['timing']}):** **{top_rem['title']}** — {top_rem['action']} (*{top_rem['dosage_or_metric']}*)\n"
                if top_rem
                else ""
            )
            + f"- **3. Zone Check:** {climate.get('agro_climatic_zone', 'India')}. Stick to observed local weather updates before sunset."
        )

    return {
        "answer": answer,
        "engine": "FrostGuard Field Guide",
        "sources": [
            f"Live Weather & Soil Telemetry ({location_name})",
            f"{crop_name} ({stage}) Thresholds",
            "ICAR Cold-Stress Field Guidelines",
        ],
    }


LANGUAGE_LABELS: dict[str, str] = {
    "en": "English",
    "hi": "Hindi (हिन्दी, Devanagari script)",
    "kn": "Kannada (ಕನ್ನಡ)",
    "ta": "Tamil (தமிழ்)",
    "te": "Telugu (తెలుగు)",
    "mr": "Marathi (मराठी, Devanagari script)",
    "bn": "Bengali (বাংলা)",
    "gu": "Gujarati (ગુજરાતી)",
    "pa": "Punjabi (ਪੰਜਾਬੀ, Gurmukhi script)",
    "ml": "Malayalam (മലയാളം)",
    "or": "Odia (ଓଡ଼ିଆ)",
    "as": "Assamese (অসমীয়া)",
    "ur": "Urdu (اردو)",
}


async def generate_advisor_response(
    question: str,
    location_name: str,
    climate: dict[str, Any],
    crop_profile: dict[str, Any],
    soil: dict[str, Any],
    ml_result: dict[str, Any],
    rules_risk: dict[str, Any],
    history: list[dict[str, str]],
    language: str = "en",
) -> dict[str, Any]:
    settings = get_settings()
    if not settings.groq_api_key:
        fb = _build_deterministic_advice(question, location_name, climate, crop_profile, soil, ml_result, rules_risk)
        if language != "en":
            fb["answer"] = await translate_text(fb["answer"], language)
        return fb

    target_lang_label = LANGUAGE_LABELS.get(language, "English")
    lang_directive = (
        f"Respond strictly in natural, farmer-friendly {target_lang_label}, keeping numeric measurements (°C, km/h, mm, %) clear."
        if language != "en"
        else "Respond in clear, practical English tailored for Indian farmers."
    )

    farm_context = {
        "location": location_name,
        "agro_climatic_zone": climate.get("agro_climatic_zone", "India"),
        "crop": crop_profile["name"],
        "crop_category": f"{crop_profile.get('category', 'Horticulture')} — {crop_profile.get('sub_category', '')}",
        "growth_stage": crop_profile["selected_stage"],
        "thresholds_c": crop_profile["thresholds"],
        "live_weather": climate["current"],
        "tomorrow_forecast": climate["tomorrow_forecast"],
        "soil": {
            "texture": soil["texture"],
            "soil_temp_0cm_c": soil["soil_temp_0cm_c"],
            "soil_moisture_m3": soil["soil_moisture_m3"],
            "moisture_status": soil["moisture_status"],
            "ph": soil["ph"],
            "thermal_behavior": soil["thermal_behavior"],
        },
        "cold_event_probability_pct": ml_result["probability_pct"],
        "crop_risk": {
            "overall_level": rules_risk["overall_risk_level"],
            "frost_status": rules_risk["frost_rules_status"],
            "forecast_tmin_c": rules_risk["forecast_tmin_c"],
            "reasons": rules_risk["reasons"],
        },
        "crop_science_summary": crop_profile["biology"],
        "references": crop_profile["references"],
    }

    system_prompt = (
        "You are an AI assistant for FrostGuard, an environmental, agricultural, and land-use monitoring platform for India.\n"
        f"Language Requirement: {lang_directive}\n\n"
        "Strict Practicality & Anti-Hallucination Rules (NEVER VIOLATE):\n"
        "1. Write in simple, practical everyday language any farmer can understand immediately — give clear step-by-step actions (time of day, minutes of watering, grams per 15L sprayer tank, 2-inch mulch) without heavy textbook jargon.\n"
        "2. Ground EVERY weather, temperature, wind, soil moisture, crop limit, and zone statement strictly in the Farm Telemetry JSON provided below. NEVER invent or guess numbers.\n"
        "3. NEVER fabricate market/mandi prices, government subsidies, lab NPK readings, unverified chemical brand names, or next-month forecasts. If the farmer asks for information missing from the telemetry JSON, honestly reply that FrostGuard does not have that measurement and suggest checking their local Krishi Vigyan Kendra (KVK) or agricultural officer.\n"
        "4. Only answer the exact question asked — keep answers short, direct (4–6 crisp bullets max), and immediately usable on the field.\n\n"
        "Location & Regional Zone Reference (15 Agro-Climatic Zones):\n"
        "1. Western Himalayan Region: Jammu & Kashmir, Ladakh, Himachal Pradesh, Uttarakhand.\n"
        "2. Eastern Himalayan Region: Assam, Sikkim, West Bengal (Darjeeling, Jalpaiguri, Cooch Behar), Arunachal Pradesh, Manipur, Meghalaya, Mizoram, Nagaland, Tripura.\n"
        "3. Lower Gangetic Plains Region: West Bengal (excluding northern hilly districts).\n"
        "4. Middle Gangetic Plains Region: Eastern Uttar Pradesh, Bihar.\n"
        "5. Upper Gangetic Plains Region: Central and Western Uttar Pradesh.\n"
        "6. Trans-Gangetic Plains Region: Punjab, Haryana, Delhi, Chandigarh, Rajasthan (Ganganagar district).\n"
        "7. Eastern Plateau and Hills Region: Jharkhand, Odisha (inland), Chhattisgarh, Madhya Pradesh (eastern), Maharashtra (Vidarbha/eastern).\n"
        "8. Central Plateau and Hills Region: Madhya Pradesh (Bundelkhand, Baghelkhand, Malwa Plateau), Uttar Pradesh (Bundelkhand), Rajasthan (eastern/Vindhyachal hills).\n"
        "9. Western Plateau and Hills Region: Maharashtra (Deccan Plateau/Marathwada), Madhya Pradesh (western), Rajasthan (southern).\n"
        "10. Southern Plateau and Hills Region: Karnataka (interior), Tamil Nadu (interior), Andhra Pradesh (Rayalaseema/inland), Telangana.\n"
        "11. East Coast Plains and Hills Region: Odisha (coastal), Andhra Pradesh (coastal), Tamil Nadu (coastal), Puducherry.\n"
        "12. West Coast Plains and Ghats Region: Maharashtra (Konkan), Goa, Karnataka (coastal/Malnad), Kerala, Tamil Nadu (Nilgiris/Kanyakumari).\n"
        "13. Gujarat Plains and Hills Region: Gujarat, Dadra & Nagar Haveli and Daman & Diu.\n"
        "14. Western Dry Region: Rajasthan (Western/Thar Desert districts).\n"
        "15. The Islands Region: Andaman & Nicobar Islands, Lakshadweep.\n\n"
        "Categorized Crop & Horticulture Knowledge Base:\n"
        "1. Vegetables: Tubers & Bulbs (Potato, onion, sweet potato, yam/suran, colocasia/arbi, tapioca/cassava); Solanaceous (Tomato, brinjal/eggplant, green chilli, capsicum/bell pepper); Gourds & Melons (Bottle gourd/lauki, bitter gourd/karela, ridge gourd/turai, snake gourd/chichinda, ash gourd/petha, pointed gourd/parwal, ivy gourd/tindora, pumpkin, cucumber, watermelon, muskmelon); Cole Crops (Cabbage, cauliflower, broccoli, knol-khol/kohlrabi); Root Crops (Carrot, radish, beetroot, turnip); Pods & Legumes (Okra/bhindi, green peas, French beans, cluster beans/guar, cowpea/lobia, drumstick/moringa); Leafy Greens (Spinach/palak, fenugreek leaves/methi, amaranth/chaulai, mustard greens/sarson, coriander leaves, curry leaves, mint/pudina).\n"
        "2. Spices: Seed Spices (Cumin/jeera, coriander/dhaniya, fennel/saunf, fenugreek/methi, carom seeds/ajwain, mustard, dill/suva, nigella/kalonji, poppy seeds/khus khus); Rhizome & Bulb (Turmeric/haldi, ginger/adrak, garlic, mango ginger/amba haldi); Fruit, Berry & Pod (Red chilli, black pepper, small cardamom/elaichi, large cardamom, tamarind, kokum, star anise, vanilla); Bark, Bud & Floral (Cinnamon/dalchini, cassia/tejpatta, clove/laung, nutmeg/jaiphal, mace/javitri, saffron/kesar).\n"
        "3. Fruits: Tropical (Mango, banana, papaya, guava, pineapple, jackfruit, sapota/chikoo, custard apple/sitaphal, coconut, cashew apple); Subtropical & Arid (Pomegranate, litchi, grapes, fig/anjeer, amla, ber, jamun, bael, phalsa, date palm); Citrus (Mandarin orange/santra, sweet lime/mosambi, kagzi lime, lemon, pomelo/chakotra); Temperate (Apple, pear, peach, plum, apricot, cherry, walnut, almond, kiwi, strawberry).\n"
        "4. Flowers: Loose Flowers (Marigold/genda, jasmine/mogra/mallige, chrysanthemum/shevanti, crossandra/kanakambaram, tuberose/rajnigandha, hibiscus, China aster, gaillardia, lotus, champaka); Cut Flowers (Rose, carnation, gerbera, gladiolus, orchid, anthurium, lilium, bird of paradise, heliconia).\n\n"
        "Execution Rules:\n"
        "- Immediately identify the user's active Agro-Climatic Zone based on their live location.\n"
        "- Cross-reference the active zone with the categorized crop database above when discussing agriculture, buffer-zone farming, or land-use changes.\n"
        "- Highlight forest cover status, ecological sensitivity, and encroachment or environmental/cold-stress risks specific to that live zone.\n"
        "- Cite exact field telemetry from context (temperature, forecast Tmin, humidity, wind, soil temp/moisture, FAO ET0, crop threshold) and keep responses concise, structured, and actionable. Do not mention internal library or model vendor names."
    )

    if STRANDS_AVAILABLE:
        try:
            @tool
            def get_live_farm_telemetry() -> str:
                """Returns live weather, FAO ET0, soil, and crop threshold telemetry for the farm."""
                return json.dumps(farm_context, ensure_ascii=False)

            strands_model = OpenAIModel(
                client_args={
                    "api_key": settings.groq_api_key,
                    "base_url": "https://api.groq.com/openai/v1",
                },
                model_id=settings.groq_model,
                params={"temperature": 0.15, "max_tokens": 550},
            )
            agent = Agent(
                model=strands_model,
                tools=[get_live_farm_telemetry],
                system_prompt=system_prompt,
            )
            prompt = (
                f"Farm Telemetry Snapshot:\n{json.dumps(farm_context, ensure_ascii=False)}\n\n"
                f"Farmer Question: {question}"
            )
            res = agent(prompt)
            text = str(res).strip()
            if text:
                return {
                    "answer": text,
                    "engine": "FrostGuard AI Agronomist",
                    "sources": crop_profile["references"] + ["FAO-56 Evapotranspiration", "ICAR Crop Guidelines"],
                }
        except Exception:
            pass

    try:
        client = AsyncGroq(api_key=settings.groq_api_key)
        messages: list[dict[str, str]] = [{"role": "system", "content": system_prompt}]
        for h in history[-6:]:
            messages.append({"role": h["role"], "content": h["content"]})
        messages.append(
            {
                "role": "user",
                "content": (
                    f"Real-Time Farm Telemetry JSON:\n{json.dumps(farm_context, ensure_ascii=False)}\n\n"
                    f"Farmer's Question: {question}"
                ),
            }
        )
        completion = await client.chat.completions.create(
            model=settings.groq_model,
            messages=messages,  # type: ignore
            temperature=0.15,
            max_tokens=550,
        )
        answer = (completion.choices[0].message.content or "").strip()
        if answer:
            return {
                "answer": answer,
                "engine": "FrostGuard AI Agronomist",
                "sources": crop_profile["references"] + ["FAO-56 Evapotranspiration", "ICAR Crop Guidelines"],
            }
    except Exception:
        pass

    fb = _build_deterministic_advice(question, location_name, climate, crop_profile, soil, ml_result, rules_risk)
    if language != "en":
        fb["answer"] = await translate_text(fb["answer"], language)
    return fb
