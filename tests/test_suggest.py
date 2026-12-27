"""The setup must propose the right sensors, and never count one twice."""

from custom_components.qui_consomme.suggest import Item, suggest


def p(entity, name, platform="meross", value=10.0, device=None, area=None, cls="power", unit="W"):
    return Item(entity, name, cls, unit, platform, area, device or entity, value)


HOME = [
    p("sensor.conso_maison", "Consommation maison", "template", 1500.0),
    p("sensor.shelly_channel_2_power", "Shelly réseau", "shelly", 1200.0),
    p("sensor.solar_power", "Puissance solaire", "enphase", 300.0),
    p("sensor.battery_power", "Batterie puissance", "zendure", 0.0),
    p("sensor.plug_1_power", "Lave-linge Puissance"),
    p("sensor.plug_2_power", "Chauffe-eau"),
    p("sensor.plug_3_power", "Prise 3", area="Bureau"),
    p("sensor.plug_4_power", "Prise mystère"),
    p("sensor.fridge_power", "Fridge"),
    p("sensor.all_light_power", "All light power", "powercalc"),
    p("sensor.washer_forecast", "Washer forecast", "emhass"),
    p("sensor.wallbox_power", "Wallbox charging power"),
    p("sensor.flow_cold", "Débitmètre eau froide", "esphome", 0.0, cls=None, unit="L/min"),
    p("sensor.flow_hot", "Débitmètre eau chaude", "esphome", 0.0, cls=None, unit="L/min"),
    p("sensor.oven_temp", "Four température", "smartthings", 30.0, cls="temperature", unit="°C"),
    p("sensor.oven_target", "Four température cible", "smartthings", 200.0, cls="temperature", unit="°C"),
    Item("binary_sensor.motion_1", "Capteur mouvement", "motion", None, "zha", "Cuisine", "m1"),
    Item("climate.living", "Clim salon", None, None, "esphome", "Salon", "c1"),
    Item("climate.valve", "Radiateur chambre", None, None, "tado", "Chambre", "c2"),
]


def test_a_french_home():
    s = suggest(HOME)
    assert s["house_power"] == "sensor.conso_maison"
    assert s["laundry"] == ["sensor.plug_1_power"] and s["water_heating"] == ["sensor.plug_2_power"]
    assert s["multimedia"] == ["sensor.plug_3_power"] and s["cooling"] == ["sensor.fridge_power"] and s["car"] == ["sensor.wallbox_power"]
    assert s["left"] == ["sensor.plug_4_power"]
    assert s["cold_water_flow"] == "sensor.flow_cold" and s["oven_temperature"] == "sensor.oven_temp"
    assert s["kitchen_presence"] == "binary_sensor.motion_1" and s["climates"] == ["climate.living"]


def test_solar_battery_and_estimates_are_never_uses():
    used = [e for k, v in suggest(HOME).items() if isinstance(v, list) for e in v]
    assert len(used) == len(set(used))
    assert not {"sensor.solar_power", "sensor.battery_power", "sensor.all_light_power", "sensor.washer_forecast"} & set(used)


def test_one_device_is_proposed_once_and_empty_home_is_fine():
    two = [p("sensor.tv_a", "TV power", device="d"), p("sensor.tv_b", "TV power 2", device="d")]
    assert suggest(two)["multimedia"] == ["sensor.tv_a"]
    assert suggest([]) == {}


def test_a_price_is_proposed_only_when_there_is_no_doubt():
    a, b = (p(f"sensor.price_{n}", "Price", value=0.2, cls=None, unit="EUR/kWh") for n in "ab")
    assert suggest([a])["price"] == "sensor.price_a"
    assert "price" not in suggest([a, b])


def test_lookalikes_from_a_real_home():
    home = [
        p("sensor.ia_conso_maison", "IA conso maison", value=3684.0), p("sensor.consommation_maison", "Consommation Maison", value=3941.0),
        p("sensor.nilm_lave_linge_power", "NILM Lave Linge Power"), p("sensor.beem4_puissance", "beem4 Puissance"),
        p("sensor.ns1_puissance_de_sortie", "NS1 Puissance de sortie"), p("sensor.channel_1", "Channel 1", value=-32.0),
        p("sensor.ftp", "Garmin Connect FTP Running"),
    ]
    assert suggest(home) == {"house_power": "sensor.consommation_maison"}
