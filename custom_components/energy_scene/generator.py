"""Fetch Google Maps imagery of the house and turn it into a cartoon scene."""
from __future__ import annotations

import base64
import json
import logging
import math

import aiohttp

from .const import (
    CLEAN_PROMPT, DEFAULT_MODELS, DEFAULT_PROMPT, DETECT_MODEL, DETECT_PROMPT, PROVIDER_GEMINI, PROVIDER_OPENAI,
    VARIANT_PROMPTS,
)

_LOGGER = logging.getLogger(__name__)
GMAPS = "https://maps.googleapis.com/maps/api"


class SceneError(Exception):
    """Generation failed."""


async def _get_json(s: aiohttp.ClientSession, url: str, params: dict) -> dict:
    async with s.get(url, params=params) as r:
        r.raise_for_status()
        return await r.json()


async def _get_bytes(s: aiohttp.ClientSession, url: str, params: dict) -> bytes:
    async with s.get(url, params=params) as r:
        if r.status != 200:
            raise SceneError(f"{url} -> HTTP {r.status}: {(await r.text())[:200]}")
        return await r.read()


async def geocode(s, key: str, address: str) -> tuple[float, float]:
    data = await _get_json(s, f"{GMAPS}/geocode/json", {"address": address, "key": key})
    if data.get("status") != "OK":
        raise SceneError(f"Geocoding failed: {data.get('status')} {data.get('error_message', '')}")
    loc = data["results"][0]["geometry"]["location"]
    return loc["lat"], loc["lng"]


def _bearing(lat1, lon1, lat2, lon2) -> float:
    p1, p2 = math.radians(lat1), math.radians(lat2)
    dl = math.radians(lon2 - lon1)
    y = math.sin(dl) * math.cos(p2)
    x = math.cos(p1) * math.sin(p2) - math.sin(p1) * math.cos(p2) * math.cos(dl)
    return (math.degrees(math.atan2(y, x)) + 360) % 360


async def fetch_house_images(s, key: str, lat: float, lon: float, heading: float | None) -> dict[str, bytes]:
    """Return {name: jpeg/png bytes} for satellite (2 zooms) and street view if available."""
    images: dict[str, bytes] = {}
    for zoom in (20, 18):
        images[f"satellite_z{zoom}.png"] = await _get_bytes(s, f"{GMAPS}/staticmap", {
            "center": f"{lat},{lon}", "zoom": zoom, "size": "640x640", "scale": 2,
            "maptype": "satellite", "key": key,
        })
    meta = await _get_json(s, f"{GMAPS}/streetview/metadata", {
        "location": f"{lat},{lon}", "radius": 80, "source": "outdoor", "key": key,
    })
    if meta.get("status") == "OK":
        pano = meta["location"]
        if heading is None:  # point the camera from the panorama towards the house
            heading = _bearing(pano["lat"], pano["lng"], lat, lon)
        images["streetview.jpg"] = await _get_bytes(s, f"{GMAPS}/streetview", {
            "pano": meta["pano_id"], "size": "640x640", "fov": 80, "heading": round(heading),
            "pitch": 5, "key": key,
        })
    else:
        _LOGGER.warning("No Street View near %s,%s (%s)", lat, lon, meta.get("status"))
    return images


def build_prompt(extra: str | None, has_street: bool) -> str:
    p = DEFAULT_PROMPT
    p += (" Image 1 is a close satellite view, image 2 a wider satellite view"
          + (", image 3 a street-level photo of the facade." if has_street else "."))
    if extra:
        p += " Additional instructions: " + extra
    return p


def _gemini_error(status: int, data) -> str:
    """Turn common Gemini API failures into something the user can act on."""
    err = (data or {}).get("error", {}) if isinstance(data, dict) else {}
    msg = err.get("message", str(data)[:200])
    if status == 403:
        return ("Gemini refused the API key (403). The Google Maps key worked for the photos, but it "
                "cannot call Gemini. Either enable the 'Generative Language API' for that Google Cloud "
                "project and allow it in the key's API restrictions, or create a key at "
                "https://aistudio.google.com/apikey and enter it as 'Image generator API key'. "
                f"Google said: {msg}")
    if status == 429:
        return ("Gemini quota exceeded (429). Image models need billing enabled on the Gemini API "
                f"project (no free tier for image output). Google said: {msg}")
    if status == 400 and "API key not valid" in msg:
        return f"The Gemini API key is not valid. Google said: {msg}"
    return f"Gemini HTTP {status}: {msg}"


async def generate_gemini(s, key, model, prompt, images: dict[str, bytes]) -> bytes:
    parts = [{"text": prompt}] + [
        {"inline_data": {"mime_type": "image/jpeg" if n.endswith("jpg") else "image/png",
                         "data": base64.b64encode(b).decode()}}
        for n, b in images.items()
    ]
    body = {"contents": [{"parts": parts}],
            "generationConfig": {"responseModalities": ["IMAGE"],
                                 "imageConfig": {"aspectRatio": "16:9"}}}
    if "gemini-3" in model:
        body["generationConfig"]["imageConfig"]["imageSize"] = "2K"
    url = f"https://generativelanguage.googleapis.com/v1beta/models/{model}:generateContent"
    async with s.post(url, params={"key": key}, json=body,
                      timeout=aiohttp.ClientTimeout(total=300)) as r:
        data = await r.json()
        if r.status != 200:
            raise SceneError(_gemini_error(r.status, data))
    for cand in data.get("candidates", []):
        for part in cand.get("content", {}).get("parts", []):
            inline = part.get("inlineData") or part.get("inline_data")
            if inline:
                return base64.b64decode(inline["data"])
    raise SceneError(f"Gemini returned no image: {str(data)[:300]}")


async def generate_openai(s, key, model, prompt, images: dict[str, bytes]) -> bytes:
    form = aiohttp.FormData()
    form.add_field("model", model)
    form.add_field("prompt", prompt)
    form.add_field("size", "1536x1024")
    form.add_field("quality", "high")
    for n, b in images.items():
        form.add_field("image[]", b, filename=n,
                       content_type="image/jpeg" if n.endswith("jpg") else "image/png")
    async with s.post("https://api.openai.com/v1/images/edits", data=form,
                      headers={"Authorization": f"Bearer {key}"},
                      timeout=aiohttp.ClientTimeout(total=300)) as r:
        data = await r.json()
        if r.status != 200:
            raise SceneError(f"OpenAI HTTP {r.status}: {str(data)[:300]}")
    return base64.b64decode(data["data"][0]["b64_json"])


def image_ext(data: bytes) -> str:
    """File extension from magic bytes (models may return JPEG or PNG)."""
    if data[:3] == b"\xff\xd8\xff":
        return "jpg"
    if data[:4] == b"RIFF" and data[8:12] == b"WEBP":
        return "webp"
    return "png"


async def generate(s, provider, key, model, prompt, images) -> bytes:
    model = model or DEFAULT_MODELS[provider]
    if provider == PROVIDER_GEMINI:
        return await generate_gemini(s, key, model, prompt, images)
    if provider == PROVIDER_OPENAI:
        return await generate_openai(s, key, model, prompt, images)
    raise SceneError(f"Unknown provider {provider}")


async def clean_for_animation(s, provider, key, model, day: bytes) -> bytes:
    """Remove turbine blades and smoke so the card can animate them."""
    return await generate(s, provider, key, model, CLEAN_PROMPT, {f"day.{image_ext(day)}": day})


async def generate_variant(s, provider, key, model, day: bytes, kind: str) -> bytes:
    """Relight the day image (dusk / night) while keeping the composition."""
    name = f"day.{image_ext(day)}"
    return await generate(s, provider, key, model, VARIANT_PROMPTS[kind], {name: day})


def _pt(p):
    """[y, x] in 0-1000 -> [x%, y%]."""
    if not isinstance(p, (list, tuple)) or len(p) != 2:
        return None
    try:
        return [round(float(p[1]) / 10, 2), round(float(p[0]) / 10, 2)]
    except (TypeError, ValueError):
        return None


def _box(b):
    """[ymin, xmin, ymax, xmax] in 0-1000 -> [x1, y1, x2, y2] in %."""
    if not isinstance(b, (list, tuple)) or len(b) != 4:
        return None
    try:
        y1, x1, y2, x2 = (float(v) / 10 for v in b)
    except (TypeError, ValueError):
        return None
    return [round(min(x1, x2), 2), round(min(y1, y2), 2), round(max(x1, x2), 2), round(max(y1, y2), 2)]


def normalise_features(raw: dict) -> dict:
    """Convert Gemini's [y, x] / 0-1000 output to the card's [x%, y%] format."""
    out: dict = {}
    for k in ("house", "roof_solar", "garage_solar", "grid_entry", "house_feed", "car", "charger", "battery",
              "edge_left", "edge_right", "hydro", "nuclear", "heat_plant", "solar_farm", "wind_farm"):
        if (p := _pt(raw.get(k))) is not None:
            out[k] = p
    out["windows"] = [p for p in map(_pt, raw.get("windows") or []) if p]
    out["chimneys"] = [p for p in map(_pt, raw.get("chimneys") or []) if p]
    out["pylons"] = [p for p in map(_pt, raw.get("pylons") or []) if p]
    out["waterfalls"] = [b for b in map(_box, raw.get("waterfalls") or []) if b]
    out["water"] = [poly for poly in ([p for p in map(_pt, w or []) if p] for w in raw.get("water") or [])
                    if len(poly) >= 3]
    turbines = []
    for t in raw.get("turbines") or []:
        if not isinstance(t, dict):
            continue
        hub, base = _pt(t.get("hub")), _pt(t.get("base"))
        if not hub:
            continue
        h = (base[1] - hub[1]) if base and base[1] > hub[1] else 15.0
        # blades of a modern turbine are ~0.4-0.45 x the tower height
        turbines.append({"hub": hub, "r": round(h * 0.38, 2)})
    out["turbines"] = turbines
    return out


async def detect_features(s, key: str, image: bytes, model: str = DETECT_MODEL) -> dict:
    body = {
        "contents": [{"parts": [
            {"inline_data": {"mime_type": f"image/{'jpeg' if image_ext(image) == 'jpg' else image_ext(image)}",
                             "data": base64.b64encode(image).decode()}},
            {"text": DETECT_PROMPT},
        ]}],
        "generationConfig": {"responseMimeType": "application/json", "temperature": 0.2},
    }
    url = f"https://generativelanguage.googleapis.com/v1beta/models/{model}:generateContent"
    async with s.post(url, params={"key": key}, json=body,
                      timeout=aiohttp.ClientTimeout(total=180)) as r:
        data = await r.json()
        if r.status != 200:
            raise SceneError(_gemini_error(r.status, data))
    try:
        text = "".join(p.get("text", "") for p in data["candidates"][0]["content"]["parts"])
        text = text.strip().removeprefix("```json").removesuffix("```").strip()
        return normalise_features(json.loads(text))
    except (KeyError, IndexError, ValueError) as err:
        raise SceneError(f"Could not parse feature detection: {err}") from err
