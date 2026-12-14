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


WIKIDATA = """SELECT ?d ?clase ?claseNombre ?nombre ?depNombre ?coord WHERE {
  ?dep wdt:P131 wd:Q733 .
  ?d wdt:P131 ?dep ; wdt:P31 ?clase ; wdt:P625 ?coord .
  FILTER NOT EXISTS { ?d wdt:P576 ?fin }
  OPTIONAL { ?clase rdfs:label ?claseNombre . FILTER(LANG(?claseNombre) = "es") }
  OPTIONAL { ?d rdfs:label ?nombre . FILTER(LANG(?nombre) = "es") }
  OPTIONAL { ?dep rdfs:label ?depNombre . FILTER(LANG(?depNombre) = "es") }
}"""


def desde_wikidata():
    """Distritos = elementos dentro de un departamento de Paraguay (Q733) cuya clase tiene entre 230 y 290 miembros."""
    r = pedir_json("https://query.wikidata.org/sparql", {"query": WIKIDATA, "format": "json"})
    por_clase = {}
    for b in r["results"]["bindings"]:
        c = b["clase"]["value"]
        por_clase.setdefault(c, {"nombre": b.get("claseNombre", {}).get("value", c), "filas": []})["filas"].append(b)
    for c, v in sorted(por_clase.items(), key=lambda x: -len({b["d"]["value"] for b in x[1]["filas"]}))[:6]:
        print("Clase", v["nombre"], len({b["d"]["value"] for b in v["filas"]}))
    candidatas = [v for v in por_clase.values() if 230 <= len({b["d"]["value"] for b in v["filas"]}) <= 290]
    candidatas.sort(key=lambda v: ("distr" not in v["nombre"].lower(), -len(v["filas"])))
    if not candidatas:
        return []
    vistos, salida = set(), []
    for b in candidatas[0]["filas"]:
        qid = b["d"]["value"].rsplit("/", 1)[-1]
        if qid in vistos or "nombre" not in b:
            continue
        vistos.add(qid)
        lon, lat = b["coord"]["value"].replace("Point(", "").rstrip(")").split()
        dep = b.get("depNombre", {}).get("value", "?")
        for pre in ("Departamento de ", "Departamento del ", "Departamento "):
            dep = dep.replace(pre, "")
        salida.append({"id": qid, "nombre": b["nombre"]["value"], "departamento": dep,
                       "lat": round(float(lat), 4), "lon": round(float(lon), 4)})
    if not any(d["nombre"] == "Asunción" for d in salida):
        salida.append({"id": "Q2933", "nombre": "Asunción", "departamento": "Asunción", "lat": -25.2821, "lon": -57.635})
    return salida


def main():
    mejor = None
    try:
        lista = desde_wikidata()
        sin_dep = sum(1 for d in lista if d["departamento"] == "?")
        print(f"Wikidata: {len(lista)} distritos, {sin_dep} sin departamento")
        if 240 <= len(lista) <= 290:
            mejor = ("wikidata", lista)
    except Exception as e:
        print("Wikidata falló:", e)
    for nivel in (() if mejor else (8, 6, 7)):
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
        "fuente": "Wikidata (CC0)" if nivel == "wikidata" else "© colaboradores de OpenStreetMap (ODbL)",
        "nivel_osm": nivel,
        "total": len(lista),
        "distritos": lista,
    })
    print(f"Listo: {len(lista)} distritos (nivel {nivel}).")


if __name__ == "__main__":
    main()
