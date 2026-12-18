"""Fetch Google Maps imagery of the house and turn it into a cartoon scene."""
from __future__ import annotations

import base64
import logging
import math

import aiohttp

from .const import DEFAULT_MODELS, DEFAULT_PROMPT, PROVIDER_GEMINI, PROVIDER_OPENAI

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
            raise SceneError(f"Gemini HTTP {r.status}: {str(data)[:300]}")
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
