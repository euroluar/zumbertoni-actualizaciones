"""Guarda el pronóstico de lluvia de 7 días para cada distrito.

Fuentes: Open-Meteo (GFS, ECMWF IFS, ICON, GEM; CC BY 4.0) y MET Norway Locationforecast (CC BY 4.0).
Escribe datos/pronostico/<id>.json (último) y archivo/pronosticos/<fecha local>.json con lo que
cada fuente anuncia para el día siguiente: la última corrida del día es la "víspera" que juzga el marcador.
"""
import os
import random
import time
from datetime import datetime, timedelta

from comun import (ARCHIVO, DATOS, MODELOS, ZONA, ahora_local, distritos, escribir, leer, pedir_json)

DIAS = 7


def open_meteo(d):
    r = pedir_json("https://api.open-meteo.com/v1/forecast", {
        "latitude": d["lat"], "longitude": d["lon"],
        "daily": "precipitation_sum,precipitation_probability_max",
        "models": ",".join(MODELOS.values()),
        "timezone": "America/Asuncion", "forecast_days": DIAS,
    })
    dia = r["daily"]
    fechas = dia["time"]
    out = {}
    for corto, modelo in MODELOS.items():
        mm = dia.get(f"precipitation_sum_{modelo}")
        prob = dia.get(f"precipitation_probability_max_{modelo}")
        if mm is None and len(MODELOS) == 1:
            mm = dia.get("precipitation_sum")
        out[corto] = {"mm": mm or [None] * len(fechas), "prob": prob or [None] * len(fechas)}
    return fechas, out


def met_norway(d, fechas):
    r = pedir_json("https://api.met.no/weatherapi/locationforecast/2.0/compact",
                   {"lat": f"{d['lat']:.4f}", "lon": f"{d['lon']:.4f}"})
    suma = {f: 0.0 for f in fechas}
    visto = {f: False for f in fechas}
    cubiertas = set()
    for paso in r["properties"]["timeseries"]:
        t = datetime.fromisoformat(paso["time"].replace("Z", "+00:00")).astimezone(ZONA)
        datos = paso.get("data", {})
        if "next_1_hours" in datos:
            mm, horas = datos["next_1_hours"]["details"].get("precipitation_amount"), 1
        elif "next_6_hours" in datos:
            mm, horas = datos["next_6_hours"]["details"].get("precipitation_amount"), 6
        else:
            continue
        if mm is None:
            continue
        # Reparte el período entre los días locales que toca, sin contar dos veces la misma hora.
        for h in range(horas):
            hora = t + timedelta(hours=h)
            if hora in cubiertas:
                continue
            cubiertas.add(hora)
            f = hora.date().isoformat()
            if f in suma:
                suma[f] += mm / horas
                visto[f] = True
    hoy = fechas[0]
    mm = []
    for f in fechas:
        # El primer día queda incompleto (MET Norway empieza en la hora actual): se marca así.
        mm.append(round(suma[f], 1) if visto[f] else None)
    return {"mm": mm, "prob": [None] * len(fechas), "parcial_desde_hoy": hoy}


def main():
    emitido = ahora_local()
    manana = (emitido + timedelta(days=1)).date().isoformat()
    lista = distritos()
    archivo = {"emitido": emitido.isoformat(timespec="minutes"), "para": manana, "distritos": {}}
    errores = 0
    for i, d in enumerate(lista):
        fuentes, fechas = {}, None
        try:
            fechas, fuentes = open_meteo(d)
        except Exception as e:
            errores += 1
            print("Open-Meteo", d["nombre"], e)
        if fechas is None:
            fechas = [(emitido + timedelta(days=k)).date().isoformat() for k in range(DIAS)]
        try:
            fuentes["metno"] = met_norway(d, fechas)
        except Exception as e:
            errores += 1
            print("MET Norway", d["nombre"], e)
        anterior = leer(os.path.join(DATOS, "pronostico", f"{d['id']}.json"), {})
        escribir(os.path.join(DATOS, "pronostico", f"{d['id']}.json"), {
            "id": d["id"], "emitido": emitido.isoformat(timespec="minutes"),
            "fechas": fechas, "fuentes": fuentes or anterior.get("fuentes", {}),
        })
        if manana in fechas:
            k = fechas.index(manana)
            archivo["distritos"][d["id"]] = {f: v["mm"][k] for f, v in fuentes.items()}
        time.sleep(0.15 + random.random() * 0.2)  # tráfico repartido, como pide MET Norway
        if i % 50 == 0:
            print(f"{i}/{len(lista)}")
    escribir(os.path.join(ARCHIVO, "pronosticos", f"{emitido.date().isoformat()}.json"), archivo)
    escribir(os.path.join(DATOS, "estado.json"), {
        "ultimo_pronostico": emitido.isoformat(timespec="minutes"),
        "distritos": len(lista), "errores": errores,
    })
    print(f"Listo: {len(lista)} distritos, {errores} errores.")
    if errores > len(lista):
        raise SystemExit("Demasiados errores")


if __name__ == "__main__":
    main()
