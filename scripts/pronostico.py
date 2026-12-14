"""Guarda el pronóstico de lluvia de 7 días para cada distrito.

Fuentes: Open-Meteo (GFS, ECMWF IFS, ICON, GEM; CC BY 4.0) y MET Norway Locationforecast (CC BY 4.0).
Escribe datos/pronostico/<id>.json (último) y archivo/pronosticos/<fecha local>.json con lo que
cada fuente anuncia para el día siguiente: la última corrida del día es la "víspera" que juzga el marcador.
"""
import os
import random
import time
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime, timedelta

from comun import (ARCHIVO, DATOS, MODELOS, ZONA, ahora_local, distritos, escribir, leer, pedir_json)

DIAS = 7


def serie_open_meteo(dia):
    fechas = dia["time"]
    out = {}
    for corto, modelo in MODELOS.items():
        mm = dia.get(f"precipitation_sum_{modelo}")
        prob = dia.get(f"precipitation_probability_max_{modelo}")
        out[corto] = {"mm": mm or [None] * len(fechas), "prob": prob or [None] * len(fechas)}
    return fechas, out


def open_meteo_lote(lote):
    """Un pedido para varios distritos. Si Open-Meteo dice 429 (límite), espera y reintenta."""
    params = {
        "latitude": ",".join(str(d["lat"]) for d in lote), "longitude": ",".join(str(d["lon"]) for d in lote),
        "daily": "precipitation_sum,precipitation_probability_max",
        "models": ",".join(MODELOS.values()), "timezone": "America/Asuncion", "forecast_days": DIAS,
    }
    for espera in (0, 30, 90, 180):
        time.sleep(espera)
        try:
            r = pedir_json("https://api.open-meteo.com/v1/forecast", params, intentos=1)
            r = r if isinstance(r, list) else [r]
            return {d["id"]: serie_open_meteo(x["daily"]) for d, x in zip(lote, r)}
        except Exception as e:
            print("Open-Meteo lote", lote[0]["nombre"], "…", e, flush=True)
    return {}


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


def conservar(d, fechas):
    """Si Open-Meteo falló, reusa la corrida anterior de cada modelo, alineada por fecha."""
    ant = leer(os.path.join(DATOS, "pronostico", f"{d['id']}.json"), {})
    out = {}
    for corto in MODELOS:
        serie = ant.get("fuentes", {}).get(corto)
        if not serie:
            continue
        mapa_mm = dict(zip(ant.get("fechas", []), serie.get("mm", [])))
        mapa_p = dict(zip(ant.get("fechas", []), serie.get("prob", [])))
        out[corto] = {"mm": [mapa_mm.get(f) for f in fechas], "prob": [mapa_p.get(f) for f in fechas],
                      "anterior": ant.get("emitido")}
    return out


def main():
    emitido = ahora_local()
    manana = (emitido + timedelta(days=1)).date().isoformat()
    lista = distritos()
    archivo = {"emitido": emitido.isoformat(timespec="minutes"), "para": manana, "distritos": {}}
    errores = 0
    inicio = time.time()

    om, fallas = {}, 0
    for i in range(0, len(lista), 25):
        if fallas >= 2:  # Open-Meteo sigue rechazando: no gastar el tiempo de la tarea
            break
        parte = open_meteo_lote(lista[i:i + 25])
        fallas = 0 if parte else fallas + 1
        om.update(parte)
        time.sleep(2)
    print(f"Open-Meteo: {len(om)}/{len(lista)} distritos", flush=True)

    def uno(d):
        """MET Norway para un distrito; Open-Meteo ya viene del lote."""
        err = 0
        if d["id"] in om:
            fechas, fuentes = om[d["id"]]
            fuentes = dict(fuentes)
        else:
            err += 1
            fechas = [(emitido + timedelta(days=k)).date().isoformat() for k in range(DIAS)]
            fuentes = conservar(d, fechas)
        time.sleep(0.1 + random.random() * 0.3)  # tráfico repartido, como pide MET Norway
        try:
            fuentes["metno"] = met_norway(d, fechas)
        except Exception as e:
            err += 1
            print("MET Norway", d["nombre"], e)
        return d, fechas, fuentes, err

    # Pocos pedidos en paralelo: rápido, pero lejos de los límites (MET Norway: menos de 20 por segundo).
    with ThreadPoolExecutor(max_workers=6) as pool:
        for i, (d, fechas, fuentes, err) in enumerate(pool.map(uno, lista)):
            errores += err
            anterior = leer(os.path.join(DATOS, "pronostico", f"{d['id']}.json"), {})
            escribir(os.path.join(DATOS, "pronostico", f"{d['id']}.json"), {
                "id": d["id"], "emitido": emitido.isoformat(timespec="minutes"),
                "fechas": fechas, "fuentes": fuentes or anterior.get("fuentes", {}),
            })
            if manana in fechas:
                k = fechas.index(manana)
                archivo["distritos"][d["id"]] = {f: v["mm"][k] for f, v in fuentes.items()}
            if i % 25 == 0:
                print(f"{i}/{len(lista)} distritos, {errores} errores, {int(time.time() - inicio)} s", flush=True)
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
