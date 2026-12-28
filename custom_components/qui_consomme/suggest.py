"""Finds likely sensors, so the setup screens arrive filled in."""

from __future__ import annotations

from collections.abc import Iterable
from dataclasses import dataclass
import re
import unicodedata

from .const import CONF_AC_METERS, CONF_CLIMATES, CONF_KITCHEN, CONF_OVEN, CONF_POWER, CONF_PRICE, CONF_WATER, MEASURED

# Sums, estimates and forecasts: adding them to real plugs would count the same energy twice
COMPUTED = {"powercalc", "template", "group", "min_max", "statistics", "integration", "derivative", "filter", "emhass", "solcast_solar",
            "forecast_solar", "open_meteo_solar_forecast", "qui_consomme", "utility_meter", "bayesian", "trend"}
WORDS = {
    "water_heating": "chauffe eau|ballon|cumulus|water heater|boiler|hot water|warmwasser|termo|scaldabagno",
    "laundry": "lave linge|lave vaisselle|seche linge|lavante|washing machine|washer|dishwasher|dryer|waschmaschine|trockner|spulmaschine|"
               "lavadora|lavavajillas|lavatrice|lavastoviglie|vaatwasser|wasmachine",
    "cooking": "four|plaque|micro onde|bouilloire|cafetiere|airfryer|cuisiniere|oven|hob|stove|cooktop|microwave|kettle|coffee|herd|backofen|"
               "horno|forno|cuisson",
    "cooling": "frigo|refrigerateur|congelateur|deshumidificateur|cave a vin|fridge|freezer|refrigerator|dehumidifier|kuhlschrank|"
               "gefrierschrank|nevera|frigorifero|koelkast",
    "heating": "clim|climatiseur|radiateur|chauffage|pompe a chaleur|heat pump|heater|air conditioner|heating|heizung|warmepumpe|"
               "aire acondicionado|condizionatore",
    "car": "wallbox|borne|voiture|ev charger|car charger|easee|zappi|tesla|charging",
    "lighting": "lumiere|lampe|plafond|plafonnier|ampoule|spot|led|ceiling|bulb|eclairage|light|lamp|licht|luz|luce",
    "multimedia": "tv|tele|television|televiseur|bureau|pc|ordinateur|playstation|ps5|xbox|console|desk|office|computer|monitor|media|hifi|"
                  "decodeur|fernseher",
    "standby": "vmc|box internet|livebox|freebox|routeur|router|modem|nas|serveur|server|switch reseau|ventilation|aquarium|network",
}
NOT_A_USE = (
    "solaire|solar|photovolt|pv|onduleur|inverter|batterie|battery|panneau|panel|prod|production|returned|export|injection|injecte|surplus|"
    "forecast|prevision|reactive|reactif|apparent|apparente|max|peak|pic|phase|standby|wan|access|signal|zendure|solix|"
    # solar kits and micro-inverters, whose names rarely say "solar"
    "powerdc|dc|sortie|output|entree onduleur|opendtu|beem|beembox|hoymiles|enphase|envoy|ecoflow|deye|"
    # estimates, other breakdown tools, sports watches
    "nilm|estime|estimee|estimated|ecojoko|joko|repartition|deferrable|ftp|garmin"
)
HOUSE = {
    "consommation maison|conso maison|house consumption|home consumption|house load|home load|load power|house power|home power|"
    "consommation totale|total consumption|hausverbrauch|consumo casa": 6,
    "maison|house|home|total|general|haus|casa": 3, "linky|lixee|sinsts|papp|compteur|meter|mains|p1|grid|reseau|channel": 2,
}
KITCHEN = "cuisine|kitchen|kuche|cocina|cucina|keuken"


@dataclass(frozen=True)
class Item:
    """What we know of an entity."""

    entity_id: str
    name: str
    device_class: str | None = None
    unit: str | None = None
    platform: str | None = None
    area: str | None = None
    device: str | None = None
    value: float | None = None
    source: str | None = None      # what a Powercalc sensor estimates
    group: bool = False

    @property
    def text(self) -> str:
        s = unicodedata.normalize("NFKD", f"{self.entity_id.split('.', 1)[-1]} {self.name} {self.area or ''}".casefold())
        return " " + " ".join(re.findall(r"[a-z]+\d?|\d+", "".join(c for c in s if not unicodedata.combining(c)))) + " "


def has(text: str, words: str) -> bool:
    return any(re.search(rf" {re.escape(w)}s?\d? ", text) for w in words.split("|"))


def house_score(i: Item) -> int:
    if i.device_class != "power" or has(i.text, NOT_A_USE) or i.value is None or i.value < 0:
        return 0
    if any(has(i.text, w) for c, w in WORDS.items()):
        return 0
    return sum(n for w, n in HOUSE.items() if has(i.text, w))


def sort_new(items: Iterable[Item]) -> dict[str, tuple[str | None, bool]]:
    """Meters set up lately: {entity: (use, sure)}. Sums, solar panels and batteries are left out."""
    out: dict = {}
    seen: set = set()
    for i in sorted(items, key=lambda i: (i.platform == "powercalc", i.entity_id)):      # measures first
        t, estimate = i.text, i.platform == "powercalc"
        # an estimate is fine for one appliance; a sum would count its members twice
        if i.group or (i.platform in COMPUTED and not (estimate and i.source)) or (i.value or 0) < 0:
            continue
        if has(t, NOT_A_USE) or house_score(i) or (estimate and i.device in seen):
            continue
        if i.device:
            seen.add(i.device)
        kind = {"light": "lighting", "media_player": "multimedia", "climate": "heating"}.get((i.source or "").split(".", 1)[0]) if estimate else None
        use = kind or next((c for c, w in WORDS.items() if has(t, w)), None)
        out[i.entity_id] = (use, use is not None)
    return out


def suggest(items: Iterable[Item]) -> dict:
    """Values to propose, plus `left`: real power sensors nobody could sort."""
    items = list(items)
    out: dict = {c: [] for c in MEASURED} | {CONF_AC_METERS: [], CONF_CLIMATES: [], "left": []}
    # same score: the plainest name wins ("House consumption" over "AI house consumption")
    best = max(items, key=lambda i: (house_score(i), -len(set(i.text.split()))), default=None)
    if best and house_score(best):
        out[CONF_POWER] = best.entity_id
    prices = [i.entity_id for i in items if (i.unit or "").lower().endswith("/kwh") and i.value is not None]
    if len(prices) == 1:  # several tariffs: only the user knows which one applies
        out[CONF_PRICE] = prices[0]
    seen: set = set()
    for i in items:
        t, domain = i.text, i.entity_id.split(".", 1)[0]
        if domain == "climate":
            # radiator valves burn gas or are measured elsewhere: only keep what can cool or says it is an A/C
            if has(t, WORDS["heating"]) and i.platform not in ("tado", "netatmo", "homematicip_local"):
                out[CONF_CLIMATES].append(i.entity_id)
        elif domain == "binary_sensor":
            if i.device_class in ("motion", "occupancy", "presence") and has(t, KITCHEN):
                out.setdefault(CONF_KITCHEN, i.entity_id)
        elif i.platform in COMPUTED:
            continue
        elif i.device_class == "power" and i.entity_id != out.get(CONF_POWER):
            if has(t, NOT_A_USE) or house_score(i) or (i.value or 0) < 0 or (i.device, "power") in seen:
                continue
            for c, w in WORDS.items():
                if has(t, w):
                    out[c].append(i.entity_id)
                    break
            else:
                out["left"].append(i.entity_id)
            if i.device:
                seen.add((i.device, "power"))
        elif i.device_class == "volume_flow_rate" or (i.unit or "").lower() in ("l/min", "l/h", "m³/h"):
            if has(t, "eau|water|wasser|agua|acqua") and not has(t, "chaude|hot|warm|caliente|calda|warmwasser"):
                out.setdefault(CONF_WATER, i.entity_id)
        elif i.device_class == "temperature" and has(t, "four|oven|backofen|horno|forno") and not has(t, "target|cible|consigne|probe|sonde"):
            out.setdefault(CONF_OVEN, i.entity_id)
    return {k: v for k, v in out.items() if v}
