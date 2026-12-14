"""Genera datos/distritos.json con los distritos de Paraguay desde OpenStreetMap (Overpass).

Busca el nivel administrativo que da entre 240 y 290 distritos, cada uno con su departamento
y un punto central. Datos © colaboradores de OpenStreetMap, licencia ODbL.
"""
import os
import sys
import urllib.parse

from comun import DATOS, ahora_local, escribir, pedir_json

OVERPASS = [
    "https://overpass-api.de/api/interpreter",
    "https://overpass.kumi.systems/api/interpreter",
]


def consulta(nivel):
    q = f"""[out:json][timeout:600];
area["ISO3166-1"="PY"][admin_level=2]->.py;
rel(area.py)[boundary=administrative][admin_level=4]->.deps;
foreach.deps->.d(
  .d out center tags;
  .d map_to_area->.da;
  rel(area.da)[boundary=administrative][admin_level={nivel}];
  out center tags;
);"""
    datos = urllib.parse.urlencode({"data": q}).encode()
    error = None
    for url in OVERPASS:
        try:
            return pedir_json(url, datos=datos)
        except Exception as e:
            error = e
    raise error


def armar(resp, nivel):
    salida, vistos, dep = [], set(), None
    deps_sin = []
    actual = []

    def cerrar():
        if dep is not None and not actual:
            deps_sin.append(dep)

    for el in resp.get("elements", []):
        t = el.get("tags", {})
        if t.get("admin_level") == "4":
            cerrar()
            dep = el
            actual = []
            continue
        if str(t.get("admin_level")) != str(nivel) or "center" not in el:
            continue
        if el["id"] in vistos:
            continue
        vistos.add(el["id"])
        actual.append(el)
        salida.append({
            "id": f"r{el['id']}",
            "nombre": t.get("name:es") or t.get("name", "?"),
            "departamento": (dep or {}).get("tags", {}).get("name:es") or (dep or {}).get("tags", {}).get("name", "?"),
            "lat": round(el["center"]["lat"], 4),
            "lon": round(el["center"]["lon"], 4),
        })
    cerrar()
    # Un departamento sin distritos adentro (p. ej. Asunción, distrito capital) cuenta como distrito.
    for d in deps_sin:
        if "center" in d:
            nombre = d["tags"].get("name:es") or d["tags"].get("name", "?")
            salida.append({"id": f"r{d['id']}", "nombre": nombre, "departamento": nombre,
                           "lat": round(d["center"]["lat"], 4), "lon": round(d["center"]["lon"], 4)})
    return salida


def main():
    mejor = None
    for nivel in (8, 6, 7):
        resp = consulta(nivel)
        lista = armar(resp, nivel)
        print(f"Nivel {nivel}: {len(lista)} distritos")
        if 240 <= len(lista) <= 290:
            mejor = (nivel, lista)
            break
    if not mejor:
        sys.exit("Ningún nivel administrativo dio entre 240 y 290 distritos; revisar a mano.")
    nivel, lista = mejor
    lista.sort(key=lambda d: (d["departamento"], d["nombre"]))
    escribir(os.path.join(DATOS, "distritos.json"), {
        "generado": ahora_local().isoformat(timespec="minutes"),
        "fuente": "© colaboradores de OpenStreetMap (ODbL)",
        "nivel_osm": nivel,
        "total": len(lista),
        "distritos": lista,
    })
    print(f"Listo: {len(lista)} distritos (nivel {nivel}).")


if __name__ == "__main__":
    main()
