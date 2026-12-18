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
SOURCES_DIR = "energy_scene_sources"  # private: the photos of the house are not served
STATIC_URL = "/energy_scene_static"
CARD_FILE = "energy-scene-card.js"

STYLE_PROMPT = (
    "Premium stylised 3D diorama illustration, like a high-end architectural visualisation "
    "crossed with a Pixar / Monument Valley look: soft global illumination, gentle ambient "
    "occlusion, crisp clean geometry, subtle tilt-shift depth of field, rich harmonious "
    "colours, smooth low-poly conifer trees in deep greens, green grassy hills with patches "
    "of clean snow and soft blue shadows, deep blue water, bright clear midday daylight, "
    "gentle atmospheric haze in the distance. Elevated three-quarter aerial view (about 35 "
    "degrees), wide 16:9 composition. "
    "IMPORTANT for animation: draw every wind turbine as tower + nacelle + hub only, with NO "
    "rotor blades; draw chimneys and cooling towers WITHOUT any smoke or steam. "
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
    "river. Two high-voltage power line corridors run out of the frame, one at the left edge "
    "and one at the right edge (interconnectors to neighbouring countries). Keep the "
    "upper-right and lower-right areas visually calm for info overlays. "
    + STYLE_PROMPT
)

# Image models like to add blades and smoke anyway, so strip them in a dedicated edit;
# the card animates both.
CLEAN_PROMPT = (
    "Edit this illustration: remove the rotor blades from every wind turbine so only the "
    "tower, nacelle and a small round hub remain, and remove all smoke and steam above "
    "chimneys and cooling towers (show clear sky there). Change nothing else: keep every "
    "other object, colour, light, camera and composition exactly identical. No text."
)

VARIANT_PROMPTS = {
    "dusk": (
        "Edit this illustration: change ONLY the lighting and sky to golden-hour sunset. Warm "
        "low sun, long soft shadows, pink-orange glow on snow and water, the first house "
        "windows lit warmly. Keep every object, shape, position, colour of materials, camera "
        "and composition exactly identical. No text."
    ),
    "night": (
        "Edit this illustration: change ONLY the lighting to a clear winter night. Deep blue "
        "moonlit tones, all house and garage windows glowing warm yellow, a soft porch light, "
        "small warning lights on turbines and chimneys, faint lights at the power plants, "
        "moonlight reflections on the water. Keep every object, shape, position, camera and "
        "composition exactly identical. No text."
    ),
}

DETECT_MODEL = "gemini-flash-latest"
DETECT_PROMPT = """You label an illustration for an interactive energy dashboard.
Return ONLY a JSON object with these keys. Points are [y, x] and boxes are
[ymin, xmin, ymax, xmax], all normalised to 0-1000. Use null or [] when absent.
{
 "house": centre of the main house,
 "roof_solar": centre of the solar panels on the main house roof,
 "garage_solar": centre of solar panels on a garage/carport roof,
 "grid_entry": where the overhead power cable reaches the house (else the house wall facing the nearest pylon),
 "house_feed": top of the pole or pylon that the house's power cable comes from,
 "car": centre of the car, "charger": the EV wall charger, "battery": a home battery box,
 "windows": up to 16 window centres on the house and garage,
 "turbines": [ {"hub": centre of the rotor hub / top of the nacelle, "base": bottom of the tower} for every wind turbine ],
 "chimneys": [ the TOP opening of every chimney and cooling tower ],
 "waterfalls": [ box of each waterfall / dam spillway water ],
 "water": [ polygon of 10-24 [y, x] points outlining each lake, river or sea surface ],
 "pylons": [ top of every power pylon ],
 "edge_left": where a power line leaves the image on the left edge,
 "edge_right": where a power line leaves the image on the right edge,
 "hydro": the hydro dam/plant, "nuclear": the nuclear plant, "heat_plant": the heating / CHP plant,
 "solar_farm": a solar park, "wind_farm": centre of the group of wind turbines
}"""

CONF_LOCATION = "location"
CONF_ADDRESS = "address"
CONF_HEADING = "heading"
CONF_EXTRA_PROMPT = "extra_prompt"
CONF_SWEDEN_GRID = "sweden_grid"  # old boolean, read as GRID country "SE"
CONF_GRID_COUNTRY = "grid_country"
GRID_NONE = "none"
CONF_REGENERATE = "regenerate"

# Home entities the user can map in the config flow (used by the card's automatic layout)
HOME_ENTITIES = ["solar_power", "grid_power", "battery_power", "battery_soc", "ev_power",
                 "house_power", "spot_price", "outdoor_temperature", "wind_speed"]
# served by the integration itself, so no restart is needed when /config/www did not exist yet
URL_BASE = "/energy_scene_files"
