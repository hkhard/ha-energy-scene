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
    PROVIDER_GEMINI: "gemini-2.5-flash-image",
    PROVIDER_OPENAI: "gpt-image-1",
}

OUTPUT_DIR = "www/energy_scene"
STATIC_URL = "/energy_scene_static"
CARD_FILE = "energy-scene-card.js"

DEFAULT_PROMPT = (
    "Create a highly detailed, cheerful, isometric 3D cartoon illustration (clay / low-poly "
    "toy style, soft lighting, slightly elevated three-quarter view) of THIS exact house, "
    "based on the attached satellite and street-level photos. Keep the real roof shape, "
    "roof colour, facade colour, windows, garage, driveway, solar panels and garden layout. "
    "Place the house in the lower-left part of a wide 16:9 landscape scene, with its "
    "surroundings simplified: trees, road and neighbouring terrain. Leave calm empty space "
    "(sky / landscape) in the upper area and the lower-right corner for info overlays. "
    "No text, no labels, no logos, no people."
)
