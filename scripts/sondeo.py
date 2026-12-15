"""Prueba con datos reales: Bertoni frente a 30 años de lluvia y tamaño de las corridas archivadas."""
import json, time
from comun import pedir_json, leer, DATOS
import os

cal = leer(os.path.join(DATOS, "bertoni.json"))
marcas = {f"{x['month']:02d}-{x['day']:02d}" for x in cal["days"] if x["state"] == "MARKED"}
for nombre, lat, lon in (("Encarnación", -27.33, -55.87), ("Asunción", -25.28, -57.63), ("Filadelfia", -22.35, -60.03)):
    a = pedir_json("https://archive-api.open-meteo.com/v1/archive", {
        "latitude": lat, "longitude": lon, "start_date": "1995-01-01", "end_date": "2026-12-05",
        "daily": "precipitation_sum", "timezone": "America/Asuncion"})
    t, v = a["daily"]["time"], a["daily"]["precipitation_sum"]
    llov, tot = {}, {}
    for f, mm in zip(t, v):
        k = f[5:]
        if mm is None or k == "02-29":
            continue
        tot[k] = tot.get(k, 0) + 1
        llov[k] = llov.get(k, 0) + (mm >= 1)
    frec = {k: llov[k] / tot[k] for k in tot}
    m = [frec[k] for k in frec if k in marcas]
    n = [frec[k] for k in frec if k not in marcas]
    mes = {i: sum(frec[k] for k in frec if int(k[:2]) == i) / sum(1 for k in frec if int(k[:2]) == i) for i in range(1, 13)}
    esp = sum(mes[int(k[:2])] for k in frec if k in marcas) / len(m)
    print(f"{nombre}: marcados {100*sum(m)/len(m):.1f}%  no marcados {100*sum(n)/len(n):.1f}%  esperable {100*esp:.1f}%")

t0 = time.time()
r = pedir_json("https://previous-runs-api.open-meteo.com/v1/forecast", {
    "latitude": -27.33, "longitude": -55.87, "hourly": "precipitation_previous_day1",
    "models": "gfs_seamless,ecmwf_ifs025,icon_seamless,gem_seamless",
    "start_date": "2025-01-01", "end_date": "2025-12-31", "timezone": "America/Asuncion"})
print("Corridas 2025:", len(r["hourly"]["time"]), "horas,", round(time.time() - t0, 1), "s,", len(json.dumps(r)) // 1024, "KB")
for k, v in r["hourly"].items():
    if k != "time":
        print("  ", k, "nulos", sum(x is None for x in v))
