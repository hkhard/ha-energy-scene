"""Scene pipeline: house photos -> day/dusk/night illustrations + detected features -> scene.json.

Pure asyncio + aiohttp (no Home Assistant imports) so it can also run from scripts/.
"""
from __future__ import annotations

import asyncio
import json
import logging
import os
import secrets
import time
from dataclasses import dataclass, field

from . import generator
from .const import PROVIDER_GEMINI

_LOGGER = logging.getLogger(__name__)
MANIFEST = "scene.json"


@dataclass
class SceneResult:
    images: dict[str, bytes]                 # day / dusk / night
    features: dict = field(default_factory=dict)
    photos: dict[str, bytes] = field(default_factory=dict)
    location: dict = field(default_factory=dict)
    warnings: list[str] = field(default_factory=list)


async def run_pipeline(session, *, provider: str, image_key: str, model: str | None = None,
                       google_key: str | None = None, latitude: float | None = None,
                       longitude: float | None = None, address: str | None = None,
                       heading: float | None = None, extra_prompt: str | None = None,
                       prompt: str | None = None, photos: dict[str, bytes] | None = None,
                       detect_key: str | None = None, variants=("dusk", "night")) -> SceneResult:
    """Fetch photos (unless given), draw the scene, relight it and locate features."""
    location = {}
    if photos is None:
        if not google_key:
            raise generator.SceneError("A Google Maps API key is needed to fetch photos of the house")
        if address:
            latitude, longitude = await generator.geocode(session, google_key, address)
        photos = await generator.fetch_house_images(session, google_key, latitude, longitude, heading)
        location = {"latitude": latitude, "longitude": longitude, "address": address}

    text = prompt or generator.build_prompt(extra_prompt, "streetview.jpg" in photos)
    if prompt and extra_prompt:
        text += " Additional instructions: " + extra_prompt
    day = await generator.generate(session, provider, image_key, model, text, photos)
    result = SceneResult(images={"day": day}, photos=photos, location=location)
    static_parts = False
    try:
        day = await generator.clean_for_animation(session, provider, image_key, model, day)
        result.images["day"] = day
    except generator.SceneError as err:
        result.warnings.append(f"cleanup: {err}")
        static_parts = True  # blades/smoke are baked in, the card must not draw them twice

    async def variant(kind):
        try:
            return kind, await generator.generate_variant(session, provider, image_key, model, day, kind)
        except generator.SceneError as err:
            result.warnings.append(f"{kind}: {err}")
            return kind, None

    async def detect():
        key = detect_key or (image_key if provider == PROVIDER_GEMINI else None)
        if not key:
            result.warnings.append("feature detection needs a Gemini key")
            return {}
        try:
            return await generator.detect_features(session, key, day)
        except generator.SceneError as err:
            result.warnings.append(f"detect: {err}")
            return {}

    *done, features = await asyncio.gather(*(variant(k) for k in variants), detect())
    result.images.update({k: v for k, v in done if v})
    result.features = features
    if static_parts and features:
        features["static_parts"] = True
    for w in result.warnings:
        _LOGGER.warning("Energy scene: %s", w)
    return result


def save_candidate(out_dir: str, url_base: str, result: SceneResult, src_dir: str | None = None) -> dict:
    """Write images to disk under a unique stem and return the (not yet active) manifest.

    out_dir is served without authentication, so the source photos of the house go to the
    private src_dir (skipped when None) and the coordinates are not put in the manifest.
    """
    os.makedirs(out_dir, exist_ok=True)
    stem = f"scene-{int(time.time())}{secrets.token_hex(2)}"  # unique per draft
    images = {}
    for kind, data in result.images.items():
        name = f"{stem}-{kind}.{generator.image_ext(data)}"
        with open(os.path.join(out_dir, name), "wb") as f:
            f.write(data)
        images[kind] = f"{url_base}/{name}"
    if src_dir:
        os.makedirs(src_dir, exist_ok=True)
        for name, data in result.photos.items():
            with open(os.path.join(src_dir, f"{stem}-src-{name}"), "wb") as f:
                f.write(data)
    return {"version": 1, "generated": int(time.time()), "stem": stem, "images": images,
            "features": result.features, "warnings": result.warnings}


def read_manifest(out_dir: str) -> dict | None:
    try:
        with open(os.path.join(out_dir, MANIFEST), encoding="utf-8") as f:
            return json.load(f)
    except (OSError, ValueError):
        return None


def write_manifest(out_dir: str, manifest: dict, cleanup: bool = True, src_dir: str | None = None) -> None:
    """Activate a manifest. Old generated files not referenced any more are removed."""
    os.makedirs(out_dir, exist_ok=True)
    manifest.pop("location", None)  # versions <= 0.3.1 published the house coordinates here
    tmp = os.path.join(out_dir, MANIFEST + ".tmp")
    with open(tmp, "w", encoding="utf-8") as f:
        json.dump(manifest, f, ensure_ascii=False, indent=1)
    os.replace(tmp, os.path.join(out_dir, MANIFEST))
    for name in os.listdir(out_dir):  # source photos never belong in the public folder
        if name.startswith("scene-") and "-src-" in name:
            if src_dir:
                os.makedirs(src_dir, exist_ok=True)
                os.replace(os.path.join(out_dir, name), os.path.join(src_dir, name))
            else:
                os.remove(os.path.join(out_dir, name))
    if cleanup and manifest.get("stem"):
        for d in filter(None, (out_dir, src_dir)):
            if not os.path.isdir(d):
                continue
            for name in os.listdir(d):
                if name.startswith("scene-") and not name.startswith(manifest["stem"] + "-"):
                    os.remove(os.path.join(d, name))


def discard_candidate(out_dir: str, manifest: dict | None, src_dir: str | None = None) -> None:
    if not manifest or not manifest.get("stem"):
        return
    for d in filter(None, (out_dir, src_dir)):
        if not os.path.isdir(d):
            continue
        for name in os.listdir(d):
            if name.startswith(manifest["stem"] + "-"):
                os.remove(os.path.join(d, name))
