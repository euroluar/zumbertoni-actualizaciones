"""Marcador diario: compara lo que cada fuente anunció la víspera con la lluvia que cayó.

Lluvia real = archivo histórico de Open-Meteo (reanálisis ERA5; estimación, no pluviómetro),
que llega con unos días de atraso. Un día "llovió" si cae 1 mm o más (hora de Asunción).
Bertoni dice "lloverá" si el día está marcado. Consenso: la mitad o más de las fuentes.
"""
import os
from datetime import date, timedelta

from comun import (ARCHIVO, DATOS, FUENTES, UMBRAL_MM, ahora_local, bertoni_marcado, distritos,
                   escribir, leer, pedir_json)

ATRASO_DIAS = 7      # margen para que el reanálisis esté disponible
MAX_DIAS_POR_CORRIDA = 14
TODAS = FUENTES + ["bertoni", "consenso"]


def vacio():
    return {f: {"tp": 0, "tn": 0, "fp": 0, "fn": 0} for f in TODAS}


def sumar(tabla, fuente, dijo, llovio):
    if dijo is None or llovio is None:
        return
    clave = ("tp" if llovio else "fp") if dijo else ("fn" if llovio else "tn")
    tabla[fuente][clave] += 1


def main():
    estado = leer(os.path.join(DATOS, "marcador", "estado.json"), {})
    limite = ahora_local().date() - timedelta(days=ATRASO_DIAS)
    if "ultimo_dia" in estado:
        desde = date.fromisoformat(estado["ultimo_dia"]) + timedelta(days=1)
    else:
        # Primer día con pronóstico guardado la víspera.
        archivos = sorted(os.listdir(os.path.join(ARCHIVO, "pronosticos"))) if os.path.isdir(os.path.join(ARCHIVO, "pronosticos")) else []
        if not archivos:
            print("Todavía no hay pronósticos archivados.")
            return
        desde = date.fromisoformat(archivos[0][:10]) + timedelta(days=1)
    hasta = min(limite, desde + timedelta(days=MAX_DIAS_POR_CORRIDA - 1))
    if desde > hasta:
        print(f"Nada para evaluar todavía (próximo día evaluable: {desde}, disponible desde {desde + timedelta(days=ATRASO_DIAS)}).")
        return
    dias = []
    d = desde
    while d <= hasta:
        dias.append(d)
        d += timedelta(days=1)

    lista = distritos()
    pais = leer(os.path.join(DATOS, "marcador", "_pais.json"), {"fuentes": vacio(), "dias": 0})
    deps = leer(os.path.join(DATOS, "marcador", "_departamentos.json"), {})
    vispera = {dia: leer(os.path.join(ARCHIVO, "pronosticos", f"{(dia - timedelta(days=1)).isoformat()}.json")) for dia in dias}

    for dist in lista:
        try:
            r = pedir_json("https://archive-api.open-meteo.com/v1/archive", {
                "latitude": dist["lat"], "longitude": dist["lon"],
                "start_date": desde.isoformat(), "end_date": hasta.isoformat(),
                "daily": "precipitation_sum", "timezone": "America/Asuncion",
            })
            real = dict(zip(r["daily"]["time"], r["daily"]["precipitation_sum"]))
        except Exception as e:
            print("Archivo", dist["nombre"], e)
            continue
        ruta = os.path.join(DATOS, "marcador", f"{dist['id']}.json")
        m = leer(ruta, {"id": dist["id"], "fuentes": vacio(), "dias": 0})
        dep = deps.setdefault(dist["departamento"], {"fuentes": vacio(), "dias": 0})
        for dia in dias:
            arch = vispera[dia]
            obs = real.get(dia.isoformat())
            if not arch or dist["id"] not in arch["distritos"] or obs is None:
                continue
            llovio = obs >= UMBRAL_MM
            dichos = {}
            for f, mm in arch["distritos"][dist["id"]].items():
                if f in FUENTES and mm is not None:
                    dichos[f] = mm >= UMBRAL_MM
            dichos["bertoni"] = bertoni_marcado(dia.month, dia.day)
            validos = [v for v in dichos.values() if v is not None]
            dichos["consenso"] = (sum(validos) * 2 >= len(validos)) if validos else None
            for tabla in (m["fuentes"], dep["fuentes"], pais["fuentes"]):
                for f, v in dichos.items():
                    sumar(tabla, f, v, llovio)
            m["dias"] += 1
            dep["dias"] += 1
            pais["dias"] += 1
        m["hasta"] = hasta.isoformat()
        escribir(ruta, m)

    pais["hasta"] = hasta.isoformat()
    escribir(os.path.join(DATOS, "marcador", "_pais.json"), pais)
    escribir(os.path.join(DATOS, "marcador", "_departamentos.json"), deps)
    escribir(os.path.join(DATOS, "marcador", "estado.json"), {"ultimo_dia": hasta.isoformat()})
    print(f"Evaluados {len(dias)} días ({desde} a {hasta}).")


if __name__ == "__main__":
    main()
