"""Prueba de los datos históricos de Open-Meteo (solo imprime, no guarda nada)."""
from comun import pedir_json

a = pedir_json("https://archive-api.open-meteo.com/v1/archive", {
    "latitude": -27.33, "longitude": -55.87, "start_date": "1995-01-01", "end_date": "2026-12-05",
    "daily": "precipitation_sum", "timezone": "America/Asuncion"})
x = a["daily"]
print("ERA5", len(x["time"]), x["time"][0], x["time"][-1], "nulos", sum(v is None for v in x["precipitation_sum"]))

for desde, hasta in (("2024-01-01", "2024-01-31"), ("2025-06-01", "2025-06-30")):
    r = pedir_json("https://previous-runs-api.open-meteo.com/v1/forecast", {
        "latitude": -27.33, "longitude": -55.87,
        "hourly": "precipitation_previous_day1",
        "models": "gfs_seamless,ecmwf_ifs025,icon_seamless,gem_seamless",
        "start_date": desde, "end_date": hasta, "timezone": "America/Asuncion"})
    h = r["hourly"]
    print("Corridas", desde, h["time"][0], len(h["time"]))
    for k, v in h.items():
        if k != "time":
            print("  ", k, "nulos", sum(x is None for x in v), "de", len(v), "suma", round(sum(x or 0 for x in v), 1))
