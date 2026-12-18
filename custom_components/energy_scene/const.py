"""Constants for Energy Scene."""

DOMAIN = "energy_scene"

CONF_GOOGLE_API_KEY = "google_api_key"
CONF_PROVIDER = "image_provider"
CONF_IMAGE_API_KEY = "image_api_key"
CONF_IMAGE_MODEL = "image_model"

PROVIDER_GEMINI = "gemini"
PROVIDER_OPENAI = "openai"
PROVIDER_NONE = "none"

DEFAULT_MODELS = {
    PROVIDER_GEMINI: "gemini-3-pro-image",
    PROVIDER_OPENAI: "gpt-image-1",
}

OUTPUT_DIR = "www/energy_scene"
STATIC_URL = "/energy_scene_static"
CARD_FILE = "energy-scene-card.js"

STYLE_PROMPT = (
    "Premium stylised 3D diorama illustration, like a high-end architectural visualisation "
    "crossed with a Pixar / Monument Valley look: soft global illumination, gentle ambient "
    "occlusion, crisp clean geometry, subtle tilt-shift depth of field, rich but harmonious "
    "rich harmonious colours, smooth low-poly conifer trees in deep greens, green grassy hills "
    "with patches of clean snow and soft blue shadows, deep blue water, late-afternoon light "
    "with a warm sun glow and warmly lit windows, gentle atmospheric haze in the distance. "
    "Elevated three-quarter aerial view (about 35 degrees), wide 16:9 composition. "
    "Absolutely no text, labels, logos, UI, watermarks or people."
)

DEFAULT_PROMPT = (
    "Recreate THIS exact house as the hero of the scene, based on the attached satellite "
    "and street-level photos. Keep the real roof shape and colour, facade material and "
    "colour, window layout, dormers, garage, driveway, solar panels and garden layout. "
    "Place the house large and detailed in the lower-left / centre-left of the frame on a "
    "gently raised plot, surroundings simplified to trees, road and terrain. Around it, in "
    "the background, show the wider energy system as a miniature landscape: hills with "
    "wind turbines, power line pylons with cables leading towards the house, a lake or "
    "river. Keep the upper-right and lower-right areas visually calm for info overlays. "
    + STYLE_PROMPT
)
