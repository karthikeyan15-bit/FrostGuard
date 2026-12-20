from __future__ import annotations

import asyncio
import copy
import json
import os
import re
import time
from pathlib import Path
from typing import Any

import httpx

SUPPORTED_LANGS = {"en", "hi", "kn", "ta", "te", "mr", "bn", "gu", "pa", "ml", "or", "as", "ur"}

_DATA_DIR = Path(__file__).resolve().parent.parent / "data"
_CACHE_FILE = _DATA_DIR / "tr_cache.json"

_GOOGLE_URL = "https://translate.googleapis.com/translate_a/single"
_MYMEMORY_URL = "https://api.mymemory.translated.net/get"
_GOOGLE_COOLDOWN_UNTIL = 0.0


def _load_disk_cache() -> dict[tuple[str, str], str]:
    cache: dict[tuple[str, str], str] = {}
    if not _CACHE_FILE.exists():
        return cache
    try:
        raw = json.loads(_CACHE_FILE.read_text(encoding="utf-8"))
        if isinstance(raw, dict):
            for lang, mapping in raw.items():
                if isinstance(mapping, dict):
                    for k, v in mapping.items():
                        if isinstance(v, str) and v.strip():
                            cache[(lang, k)] = v
    except Exception:
        pass
    return cache


def _save_disk_cache(cache: dict[tuple[str, str], str]) -> None:
    try:
        _DATA_DIR.mkdir(parents=True, exist_ok=True)
        nested: dict[str, dict[str, str]] = {}
        for (lang, src), tr in cache.items():
            nested.setdefault(lang, {})[src] = tr
        _CACHE_FILE.write_text(
            json.dumps(nested, ensure_ascii=False, indent=2), encoding="utf-8"
        )
    except Exception:
        pass


_STRING_CACHE: dict[tuple[str, str], str] = _load_disk_cache()


def _make_client() -> httpx.AsyncClient:
    headers = {"User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36"}
    try:
        transport = httpx.AsyncHTTPTransport(local_address="0.0.0.0")
        return httpx.AsyncClient(timeout=20.0, transport=transport, headers=headers)
    except Exception:
        return httpx.AsyncClient(timeout=20.0, headers=headers)


async def _mymemory_translate_one(
    client: httpx.AsyncClient,
    sem: asyncio.Semaphore,
    text: str,
    target_lang: str,
) -> tuple[str, bool]:
    """Translates a single string using MyMemory, splitting long text cleanly <= 420 chars."""
    clean = text.strip()
    if len(clean) <= 420:
        segments = [clean]
    else:
        parts = re.split(r"(?<=[.!?])\s+", clean)
        segments = []
        buf = ""
        for p in parts:
            if buf and len(buf) + len(p) + 1 > 400:
                segments.append(buf)
                buf = p
            else:
                buf = f"{buf} {p}".strip() if buf else p
        if buf:
            segments.append(buf)

    translated_segments: list[str] = []
    all_ok = True
    for seg in segments:
        seg_tr = seg
        seg_ok = False
        for attempt in range(2):
            try:
                async with sem:
                    r = await client.get(
                        _MYMEMORY_URL,
                        params={
                            "q": seg,
                            "langpair": f"en|{target_lang}",
                            "de": "frostguard@agri.in",
                        },
                    )
                if r.status_code == 200:
                    d = r.json()
                    status = d.get("responseStatus", 200)
                    cand = (d.get("responseData", {}) or {}).get("translatedText", "")
                    if (
                        str(status) == "200"
                        and isinstance(cand, str)
                        and cand.strip()
                        and "MYMEMORY WARNING" not in cand.upper()
                        and "QUERY LENGTH LIMIT" not in cand.upper()
                    ):
                        seg_tr = cand.strip()
                        seg_ok = True
                        break
            except Exception:
                if attempt == 0:
                    await asyncio.sleep(0.25)
        if not seg_ok:
            all_ok = False
        translated_segments.append(seg_tr)

    return (" ".join(translated_segments).strip(), all_ok)


async def _google_chunk_translate(
    client: httpx.AsyncClient,
    sem: asyncio.Semaphore,
    chunk: list[str],
    target_lang: str,
) -> list[tuple[str, bool]] | None:
    global _GOOGLE_COOLDOWN_UNTIL
    if time.time() < _GOOGLE_COOLDOWN_UNTIL:
        return None

    joined = "\n".join(s.replace("\n", " ").strip() for s in chunk)
    try:
        async with sem:
            resp = await client.post(
                _GOOGLE_URL,
                params={"client": "gtx", "sl": "en", "tl": target_lang, "dt": "t"},
                data={"q": joined},
            )
        if resp.status_code == 429:
            _GOOGLE_COOLDOWN_UNTIL = time.time() + 180.0
            return None
        if resp.status_code == 200:
            data = resp.json()
            translated_full = "".join(seg[0] for seg in data[0] if seg and seg[0])
            parts = translated_full.split("\n")
            if len(parts) == len(chunk):
                return [(p.strip(), True) for p in parts]
    except Exception:
        pass
    return None


async def _fetch_chunk_translation(
    client: httpx.AsyncClient,
    sem: asyncio.Semaphore,
    chunk: list[str],
    target_lang: str,
) -> list[tuple[str, bool]]:
    # 1. Try fast Google batch when not rate-limited
    g_res = await _google_chunk_translate(client, sem, chunk, target_lang)
    if g_res is not None:
        return g_res

    # 2. Reliable MyMemory fallback per item concurrently (immune to Google 429)
    return list(
        await asyncio.gather(*[_mymemory_translate_one(client, sem, t, target_lang) for t in chunk])
    )


async def translate_texts(texts: list[str], target_lang: str) -> list[str]:
    """Batch-translates a list of English strings into target_lang with persistent caching."""
    if not texts or target_lang == "en" or target_lang not in SUPPORTED_LANGS:
        return list(texts)

    results: list[str | None] = [None] * len(texts)
    missing_indices: list[int] = []
    missing_strings: list[str] = []

    for idx, txt in enumerate(texts):
        clean = (txt or "").strip()
        if not clean:
            results[idx] = txt
            continue
        cached = _STRING_CACHE.get((target_lang, clean))
        if cached is not None:
            results[idx] = cached
        else:
            missing_indices.append(idx)
            missing_strings.append(clean)

    if missing_strings:
        chunks: list[list[str]] = []
        current_chunk: list[str] = []
        current_len = 0
        for s in missing_strings:
            if current_chunk and (current_len + len(s) > 1400 or len(current_chunk) >= 14):
                chunks.append(current_chunk)
                current_chunk = [s]
                current_len = len(s)
            else:
                current_chunk.append(s)
                current_len += len(s) + 1
        if current_chunk:
            chunks.append(current_chunk)

        sem = asyncio.Semaphore(5)
        async with _make_client() as client:
            chunk_results = await asyncio.gather(
                *[_fetch_chunk_translation(client, sem, ch, target_lang) for ch in chunks]
            )

        flat_translated = [item for sublist in chunk_results for item in sublist]
        cache_dirty = False
        for orig_idx, src_text, (tr_text, ok) in zip(missing_indices, missing_strings, flat_translated):
            if ok:
                _STRING_CACHE[(target_lang, src_text)] = tr_text
                cache_dirty = True
            results[orig_idx] = tr_text

        if cache_dirty:
            _save_disk_cache(_STRING_CACHE)

    return [r if r is not None else texts[i] for i, r in enumerate(results)]


async def translate_text(text: str, target_lang: str) -> str:
    if not text or target_lang == "en" or target_lang not in SUPPORTED_LANGS:
        return text
    lines = text.split("\n")
    non_empty_idx = [i for i, ln in enumerate(lines) if ln.strip()]
    if not non_empty_idx:
        return text
    translated_lines = await translate_texts([lines[i] for i in non_empty_idx], target_lang)
    out_lines = list(lines)
    for idx, tr in zip(non_empty_idx, translated_lines):
        out_lines[idx] = tr
    return "\n".join(out_lines)


async def translate_assessment_bundle(bundle: dict[str, Any], target_lang: str) -> dict[str, Any]:
    if target_lang == "en" or target_lang not in SUPPORTED_LANGS:
        return bundle

    out = copy.deepcopy(bundle)
    slots: list[tuple[Any, Any]] = []

    def collect(container: Any, key: Any) -> None:
        val = container[key]
        if isinstance(val, str) and val.strip():
            slots.append((container, key))

    climate = out.get("climate", {})
    collect(climate, "agro_climatic_zone")
    if "current" in climate:
        collect(climate["current"], "condition")

    crop = out.get("crop", {})
    collect(crop, "name")
    collect(crop, "selected_stage")
    collect(crop, "biology")
    for i in range(len(crop.get("precautions", []))):
        collect(crop["precautions"], i)

    soil = out.get("soil", {})
    collect(soil, "texture")
    collect(soil, "moisture_status")
    collect(soil, "radiative_cooling_modifier")

    risk = out.get("risk_assessment", {})
    for i in range(len(risk.get("reasons", []))):
        collect(risk["reasons"], i)
    for i in range(len(risk.get("precautions", []))):
        collect(risk["precautions"], i)
    if isinstance(risk.get("frost_rules_status"), str):
        risk["frost_rules_status"] = risk["frost_rules_status"].replace("_", " ").title()
    collect(risk, "frost_rules_status")

    ml_pred = out.get("ml_prediction", {})
    for drv in ml_pred.get("top_drivers", []):
        if isinstance(drv, dict) and "label" in drv:
            collect(drv, "label")

    rplan = risk.get("remedy_plan", {})
    if rplan:
        collect(rplan, "anticipated_problem")
        collect(rplan, "estimated_protection_buffer")
        for rem in rplan.get("remedies", []):
            for k in ["priority", "timing", "title", "action", "dosage_or_metric", "why_it_works", "expected_gain"]:
                if k in rem:
                    collect(rem, k)

    texts = [c[k] for c, k in slots]
    translated = await translate_texts(texts, target_lang)
    for (c, k), tr in zip(slots, translated):
        c[k] = tr

    return out


async def translate_alerts_list(alerts: list[dict[str, Any]], target_lang: str) -> list[dict[str, Any]]:
    if not alerts or target_lang == "en" or target_lang not in SUPPORTED_LANGS:
        return alerts
    out = copy.deepcopy(alerts)
    slots: list[tuple[dict[str, Any], str]] = []
    for al in out:
        if al.get("title"):
            slots.append((al, "title"))
        if al.get("message"):
            slots.append((al, "message"))
    translated = await translate_texts([c[k] for c, k in slots], target_lang)
    for (c, k), tr in zip(slots, translated):
        c[k] = tr
    return out
