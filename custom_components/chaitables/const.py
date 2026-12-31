"""Constants for Chai Tables Zmanim."""

DOMAIN = "chaitables"
SERVICE_GET_TIMES = "get_times"
SERVICE_CLEAR_CACHE = "clear_cache"

CONF_MODE = "mode"
CONF_COUNTRY = "country"
CONF_METRO_AREA = "metro_area"
CONF_CITY_GROUP = "city_group"
CONF_NEIGHBORHOOD_ID = "neighborhood_id"
CONF_SEARCH_RADIUS = "search_radius"
CONF_LATITUDE = "latitude"
CONF_LONGITUDE = "longitude"
CONF_ELEVATION = "elevation"
CONF_TIMEZONE_OFFSET = "timezone_offset"
CONF_ROUND_SECOND = "round_second"
CONF_ADD_CUSHION = "add_cushion"
CONF_DST = "dst"
CONF_TABLE_TYPE = "table_type"

MODE_METRO = "metro"
MODE_COORDS = "coords"

DEFAULT_MODE = MODE_METRO
DEFAULT_COUNTRY = "Israel"
DEFAULT_METRO_AREA = "jerusalem"
DEFAULT_CITY_GROUP = "1"
DEFAULT_NEIGHBORHOOD_ID = "0"
DEFAULT_SEARCH_RADIUS = ""
DEFAULT_ROUND_SECOND = "1"
DEFAULT_ADD_CUSHION = "0"
DEFAULT_DST = True
DEFAULT_TABLE_TYPE = "BY"

COUNTRIES = [
    "Israel",
    "Eretz Yisroel",
    "USA",
    "Canada",
    "England",
    "Argentina",
    "Australia",
    "Austria",
    "Belgium",
    "Brazil",
    "Bulgaria",
    "Chile",
    "China",
    "Colombia",
    "Czech-Republic",
    "Denmark",
    "France",
    "Germany",
    "Greece",
    "Hungary",
    "Italy",
    "Mexico",
    "Netherlands",
    "Panama",
    "Poland",
    "Romania",
    "Russia",
    "South-Africa",
    "Spain",
    "Switzerland",
    "Turkey",
    "Ukraine",
    "Uruguay",
    "Venezuela",
]

ZMAN_TYPES_METRO = {
    "visible_sunrise": ("0", "Visible Sunrise", "mdi:weather-sunset-up"),
    "visible_sunset": ("1", "Visible Sunset", "mdi:weather-sunset-down"),
    "mishor_sunrise": ("2", "Mishor Sunrise", "mdi:weather-sunny"),
    "astronomical_sunrise": ("3", "Astronomical Sunrise", "mdi:weather-sunset-up"),
    "mishor_sunset": ("4", "Mishor Sunset", "mdi:weather-night"),
    "astronomical_sunset": ("5", "Astronomical Sunset", "mdi:weather-sunset"),
}

ZMAN_TYPES_COORDS = {
    "mishor_sunrise": ("2", "Mishor Sunrise", "mdi:weather-sunny"),
    "astronomical_sunrise": ("3", "Astronomical Sunrise", "mdi:weather-sunset-up"),
    "mishor_sunset": ("4", "Mishor Sunset", "mdi:weather-night"),
    "astronomical_sunset": ("5", "Astronomical Sunset", "mdi:weather-sunset"),
}

STORAGE_VERSION = 1
STORAGE_KEY_PREFIX = "chaitables_cache_v3"
