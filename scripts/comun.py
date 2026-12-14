"""Funciones compartidas por las tareas de datos de zumBertoni (solo biblioteca estándar)."""
import json
import os
import random
import time
import urllib.parse
import urllib.request
from datetime import datetime, timezone
from zoneinfo import ZoneInfo

RAIZ = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DATOS = os.path.join(RAIZ, "datos")
ARCHIVO = os.path.join(RAIZ, "archivo")
ZONA = ZoneInfo("America/Asuncion")
AGENTE = "zumBertoni/0.1 (+https://github.com/euroluar/zumbertoni-actualizaciones)"

# Modelos de Open-Meteo: clave corta en la app -> identificador del modelo.
MODELOS = {
    "gfs": "gfs_seamless",
    "ecmwf": "ecmwf_ifs025",
    "icon": "icon_seamless",
    "gem": "gem_seamless",
}
FUENTES = list(MODELOS) + ["metno"]
UMBRAL_MM = 1.0


def ahora_local():
    return datetime.now(timezone.utc).astimezone(ZONA)


def pedir_json(url, params=None, intentos=3, datos=None):
    if params:
        url = url + "?" + urllib.parse.urlencode(params)
    ultimo = None
    for i in range(intentos):
        try:
            req = urllib.request.Request(url, data=datos, headers={"User-Agent": AGENTE, "Accept-Encoding": "identity"})
            with urllib.request.urlopen(req, timeout=90) as r:
                return json.loads(r.read().decode("utf-8"))
        except Exception as e:  # red inestable o límite: esperar y reintentar
            ultimo = e
            time.sleep(2 + i * 4 + random.random())
    raise RuntimeError(f"Sin respuesta de {url[:80]}: {ultimo}")


def leer(ruta, defecto=None):
    try:
        with open(ruta, encoding="utf-8") as f:
            return json.load(f)
    except FileNotFoundError:
        return defecto


def escribir(ruta, obj):
    os.makedirs(os.path.dirname(ruta), exist_ok=True)
    tmp = ruta + ".tmp"
    with open(tmp, "w", encoding="utf-8") as f:
        json.dump(obj, f, ensure_ascii=False, separators=(",", ":"))
    os.replace(tmp, ruta)


def distritos():
    d = leer(os.path.join(DATOS, "distritos.json"))
    if not d:
        raise SystemExit("Falta datos/distritos.json: correr primero la tarea Distritos.")
    return d["distritos"]


def bertoni_marcado(mes, dia):
    cal = leer(os.path.join(DATOS, "bertoni.json"))
    for x in cal["days"]:
        if x["month"] == mes and x["day"] == dia:
            return x["state"] == "MARKED"
    return None  # 29 de febrero: sin dato
