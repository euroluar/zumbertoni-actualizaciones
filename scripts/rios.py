"""Nivel de los ríos (hidrómetros) desde la DMH: altura de hoy y el último año por estación.

Fuente: Dirección de Meteorología e Hidrología (DMH-DINAC), páginas públicas de nivel de río.
Escribe datos/rios.json (todas las estaciones) y datos/rios/<código>.json (historial diario).
"""
import html
import json
import re
import sys
import time
import urllib.request
from datetime import date, timedelta

from comun import ahora_local, escribir, leer

BASE = "https://www.meteorologia.gov.py/nivel-rio/"
UA = {"User-Agent": "zumBertoni/0.1 (+https://github.com/euroluar/zumbertoni-actualizaciones)"}
DIAS_HISTORIAL = 400
PRESUPUESTO_S = 12 * 60  # tiempo máximo por corrida para completar historial (lo de hoy se guarda siempre)
PRIORIDAD = ["Asunción", "Villeta", "Ita Enramada", "Concepción", "Pilar", "Alberdi", "Encarnación", "Ayolas", "Ciudad del Este", "Salto del Guairá", "Humaitá", "Vallemi", "Rosario", "Bahía Negra", "Fuerte Olimpo"]

# Ubicación aproximada de cada hidrómetro (para elegir el más cercano a un distrito).
UBICACION = {
    "Bahía Negra": (-20.229, -58.168), "Fuerte Olimpo": (-21.038, -57.871), "Isla Margarita": (-21.70, -57.88),
    "Vallemi": (-22.15, -57.95), "Concepción": (-23.402, -57.441), "Rosario": (-24.42, -57.13),
    "Puerto Antequera": (-24.085, -57.197), "Villeta": (-25.51, -57.56), "Asunción": (-25.28, -57.634),
    "Ita Enramada": (-25.36, -57.66), "Alberdi": (-26.185, -58.145), "Pilar": (-26.857, -58.304),
    "Humaitá": (-27.07, -58.502), "Salto del Guairá": (-24.064, -54.309), "Ciudad del Este": (-25.517, -54.617),
    "Cerrito": (-27.32, -57.67), "Paso de Patria": (-27.243, -58.542), "Ayolas": (-27.40, -56.90),
    "San Cosme y San Damián": (-27.32, -56.35), "Encarnación": (-27.333, -55.867), "Villa Florida": (-26.407, -57.129),
    "Pozo Hondo": (-22.36, -62.55),
}


def bajar(url, intentos=3):
    for i in range(intentos):
        try:
            with urllib.request.urlopen(urllib.request.Request(url, headers=UA), timeout=45) as r:
                return r.read().decode("utf-8", "replace")
        except Exception as e:  # noqa: BLE001
            print(f"  intento {i + 1}: {e}")
            time.sleep(5 * (i + 1))
    return None


def limpiar(t):
    return html.unescape(re.sub(r"<[^>]+>", " ", t)).replace("\xa0", " ").strip()


def numero(t):
    m = re.search(r"-?\d+(?:[.,]\d+)?", t or "")
    return float(m.group(0).replace(",", ".")) if m else None


def fecha_iso(t):
    m = re.search(r"(\d{2})-(\d{2})-(\d{4})", t or "")
    return f"{m.group(3)}-{m.group(2)}-{m.group(1)}" if m else None


def extremo(t):
    """'-1.61m --> 02-11-2024' -> (-1.61, '2024-11-02')"""
    return numero(t), fecha_iso(t)


def estaciones():
    h = bajar(BASE + "indexconvencional.php")
    if not h:
        return []
    salida = []
    # Cada río va en su propia tabla; el título del río está antes de la tabla.
    partes = re.split(r"(?i)(r[ií]o\s+(?:paraguay|paran[aá]|pilcomayo|tebicuary|negro))", h)
    rio = None
    for p in partes:
        if re.fullmatch(r"(?i)r[ií]o\s+\w+", p.strip()):
            rio = limpiar(p).title().replace("Rio", "Río").replace("Parana", "Paraná")
            continue
        for fila in re.findall(r"<tr>(.*?)</tr>", p, re.S):
            celdas = re.findall(r"<td[^>]*>(.*?)</td>", fila, re.S)
            codigo = re.search(r"code=(\d+)", fila)
            if len(celdas) < 6 or not codigo:
                continue
            nombre = limpiar(celdas[0])
            var = numero(limpiar(celdas[3]))
            if var is not None and "arrow-down" in celdas[3]:
                var = -abs(var)
            mn, mnf = extremo(limpiar(celdas[4]))
            mx, mxf = extremo(limpiar(celdas[5]))
            e = {
                "codigo": codigo.group(1), "nombre": nombre, "rio": rio,
                "fecha": fecha_iso(limpiar(celdas[1])), "nivel": numero(limpiar(celdas[2])),
                "variacion_cm": var, "min": mn, "min_fecha": mnf, "max": mx, "max_fecha": mxf,
            }
            if nombre in UBICACION:
                e["lat"], e["lon"] = UBICACION[nombre]
            salida.append(e)
    return salida


def leer_pagina(h):
    """Días (fecha, nivel) de una página de historial: del gráfico o, si no, de la tabla."""
    dias = []
    m = re.search(r"var\s+php_vars\s*=\s*(\{.*?\});", h, re.S)
    if m:
        try:
            v = json.loads(m.group(1))
            for c, x in zip(v.get("categories") or [], v.get("data") or []):
                f = fecha_iso(str(c))
                if f and x is not None:
                    try:
                        dias.append((f, round(float(x), 2)))
                    except (TypeError, ValueError):
                        pass
        except json.JSONDecodeError:
            pass
    if not dias:
        cuerpo = re.search(r"<tbody>(.*?)</tbody>", h, re.S)
        for fila in re.findall(r"<tr>(.*?)</tr>", cuerpo.group(1) if cuerpo else "", re.S):
            celdas = [limpiar(c) for c in re.findall(r"<td[^>]*>(.*?)</td>", fila, re.S)]
            if len(celdas) >= 2 and fecha_iso(celdas[0]) and numero(celdas[1]) is not None:
                dias.append((fecha_iso(celdas[0]), numero(celdas[1])))
    return dias


def pagina(codigo, n):
    h = bajar(f"{BASE}vermas_convencional.php?code={codigo}" + (f"&page={n}" if n > 1 else ""))
    return leer_pagina(h) if h else None


def main():
    lista = estaciones()
    print(f"Estaciones: {len(lista)}")
    if not lista:
        print("No se pudo leer la tabla de la DMH; se conserva lo anterior.")
        sys.exit(0)
    for e in lista:
        print(f"  {e['rio']:<14} {e['nombre']:<24} {e['fecha']} {e['nivel']} m ({e['variacion_cm']} cm)")
    escribir("datos/rios.json", {
        "actualizado": ahora_local().isoformat(timespec="minutes"),
        "fuente": "Dirección de Meteorología e Hidrología (DMH-DINAC)",
        "estaciones": lista,
    })
    # Primero el día de hoy en todas; después se completa el último año por tandas (cada página son 15 días
    # y la DMH tarda unos segundos en responder), empezando por las estaciones más consultadas.
    inicio = time.time()
    corte = (date.today() - timedelta(days=DIAS_HISTORIAL)).isoformat()
    orden = sorted(lista, key=lambda e: (e["nombre"] not in PRIORIDAD, PRIORIDAD.index(e["nombre"]) if e["nombre"] in PRIORIDAD else 0))
    for e in orden:
        ruta = f"datos/rios/{e['codigo']}.json"
        previo = leer(ruta, {}) or {}
        dias = dict(previo.get("dias", []))
        nuevos = pagina(e["codigo"], 1) or []
        dias.update(nuevos)
        if e.get("fecha") and e.get("nivel") is not None:
            dias[e["fecha"]] = e["nivel"]
        paginas = 1
        n = max(2, len(dias) // 15)
        while min(dias, default="9999") > corte and not previo.get("completo") and time.time() - inicio < PRESUPUESTO_S:
            mas = pagina(e["codigo"], n)
            paginas += 1
            if not mas:
                previo["completo"] = True  # no hay más registros
                break
            dias.update(mas)
            n += 1
        dias = sorted((f, v) for f, v in dias.items() if f >= corte)
        completo = bool(previo.get("completo")) or (dias and dias[0][0] <= (date.today() - timedelta(days=DIAS_HISTORIAL - 20)).isoformat())
        print(f"  historial {e['nombre']}: {len(dias)} días desde {dias[0][0] if dias else '-'} ({paginas} páginas){' completo' if completo else ''}")
        escribir(ruta, {"codigo": e["codigo"], "nombre": e["nombre"], "rio": e["rio"], "completo": completo, "dias": [list(x) for x in dias]})


if __name__ == "__main__":
    main()
