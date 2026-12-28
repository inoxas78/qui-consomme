"""Constants for Qui Consomme."""

DOMAIN = "qui_consomme"
STEP = 10  # seconds between two analyses

CATEGORIES = [
    "heating", "water_heating", "cooking", "laundry", "cooling",
    "multimedia", "lighting", "standby", "car", "other",
]
# categories that can be fed by measuring sensors (smart plugs, sub-meters...)
MEASURED = ["water_heating", "heating", "laundry", "cooking", "cooling", "multimedia", "lighting", "car", "standby"]

CONF_POWER = "house_power"
CONF_AC_METERS = "ac_energy_meters"
CONF_CLIMATES = "climates"
CONF_KITCHEN = "kitchen_presence"
CONF_WATER = "cold_water_flow"
CONF_OVEN = "oven_temperature"
CONF_BATTERY = "battery_power"
CONF_IMPORT = "grid_import_energy"
CONF_PRICE = "price"
CONF_FIXED_PRICE = "fixed_price"
CONF_NOTIFY = "notify"
CONF_PERSON = "person"
CONF_FROM = "ask_from"
CONF_TO = "ask_to"
CONF_MAX = "ask_max"
CONF_CUSTOM = "custom_appliances"
CONF_NEW = "new_sensors"
NEW_ASK, NEW_AUTO, NEW_OFF = "ask", "auto", "off"

UNKNOWN = "unknown"
# key: (category, icon)
APPLIANCES = {
    "hob": ("cooking", "flame"),
    "oven": ("cooking", "oven"),
    "microwave": ("cooking", "microwave"),
    "kettle": ("cooking", "cup.and.saucer"),
    "raclette": ("cooking", "frying.pan"),
    "small_kitchen": ("cooking", "fork.knife"),
    "dishwasher": ("laundry", "dishwasher"),
    "washing_machine": ("laundry", "washer"),
    "dryer": ("laundry", "dryer"),
    "climate": ("heating", "air.conditioner.horizontal"),
    "space_heater": ("heating", "heater.vertical"),
    "hair_dryer": ("other", "wind"),
    "vacuum": ("other", "fan"),
    "tool": ("other", "hammer"),
    "water_heater": ("water_heating", "drop"),
    "car": ("car", "car"),
    "other": ("other", "ellipsis"),
}
NOT_KNOWN = {"several": None, UNKNOWN: None}
