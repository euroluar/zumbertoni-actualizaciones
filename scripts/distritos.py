"""Genera datos/distritos.json con los distritos de Paraguay desde OpenStreetMap (Overpass).

Busca el nivel administrativo que da entre 240 y 290 distritos, cada uno con su departamento
y un punto central. Datos © colaboradores de OpenStreetMap, licencia ODbL.
"""
import os
import sys
import time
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


WIKIDATA = """SELECT ?d ?nombre ?nombreEn ?depNombre ?coord ?claseNombre WHERE {
  {
    ?clase rdfs:label "municipio de Paraguay"@es .
    ?d wdt:P31 ?clase .
  } UNION {
    ?dep wdt:P131 wd:Q733 .
    ?d wdt:P131 ?dep ; wdt:P31 ?clase .
    ?clase rdfs:label ?cn . FILTER(LANG(?cn) = "es" && REGEX(?cn, "^(ciudad|municipio|distrito|capital)", "i"))
  }
  FILTER NOT EXISTS { ?d wdt:P576 ?fin }
  OPTIONAL { ?d wdt:P625 ?coord }
  OPTIONAL { ?clase rdfs:label ?claseNombre . FILTER(LANG(?claseNombre) = "es") }
  OPTIONAL { ?d rdfs:label ?nombre . FILTER(LANG(?nombre) = "es") }
  OPTIONAL { ?d rdfs:label ?nombreEn . FILTER(LANG(?nombreEn) = "en") }
  OPTIONAL { ?d wdt:P131 ?dep2 . ?dep2 wdt:P131 wd:Q733 . ?dep2 rdfs:label ?depNombre . FILTER(LANG(?depNombre) = "es") }
}"""


def sin_tildes(t):
    import unicodedata
    return "".join(c for c in unicodedata.normalize("NFD", t.lower()) if unicodedata.category(c) != "Mn").strip()


def desde_wikidata():
    """Distritos = instancias de "municipio de Paraguay" en Wikidata."""
    r = pedir_json("https://query.wikidata.org/sparql", {"query": WIKIDATA, "format": "json"})
    filas, clases = {}, set()
    for b in r["results"]["bindings"]:
        qid = b["d"]["value"].rsplit("/", 1)[-1]
        f = filas.setdefault(qid, {"id": qid})
        f.setdefault("nombre", (b.get("nombre") or b.get("nombreEn") or {}).get("value"))
        if "claseNombre" in b:
            clases.add(b["claseNombre"]["value"])
        if "coord" in b and "lat" not in f:
            lon, lat = b["coord"]["value"].replace("Point(", "").rstrip(")").split()
            f["lat"], f["lon"] = round(float(lat), 4), round(float(lon), 4)
        if "depNombre" in b and "departamento" not in f:
            dep = b["depNombre"]["value"]
            for pre in ("Departamento de ", "Departamento del ", "Departamento "):
                dep = dep.replace(pre, "")
            f["departamento"] = dep
    todas = list(filas.values())
    faltan = [f for f in todas if not f.get("nombre") or "lat" not in f]
    print(f"Wikidata: {len(todas)} municipios; sin nombre o sin coordenadas: {len(faltan)}",
          [f.get("nombre") or f["id"] for f in faltan][:20])
    print("Sin departamento:", [f.get("nombre") for f in todas if "departamento" not in f][:30])
    # Duplicados tipo "Caapucú District" junto a "Caapucú": se quedan los de nombre limpio.
    nombres = {f.get("nombre") for f in todas}
    todas = [f for f in todas if f.get("nombre") and not (f["nombre"].endswith(" District") and f["nombre"][:-9] in nombres)]
    # Completar coordenadas y departamento que falten con Nominatim (OpenStreetMap), 1 pedido por segundo.
    for f in todas:
        try:
            if "lat" not in f:
                r = pedir_json("https://nominatim.openstreetmap.org/search",
                               {"q": f"{f['nombre']}, Paraguay", "format": "jsonv2", "limit": 1, "countrycodes": "py"})
                time.sleep(1.1)
                if r:
                    f["lat"], f["lon"] = round(float(r[0]["lat"]), 4), round(float(r[0]["lon"]), 4)
                    f["coord_fuente"] = "nominatim"
            if "lat" in f and "departamento" not in f:
                r = pedir_json("https://nominatim.openstreetmap.org/reverse",
                               {"lat": f["lat"], "lon": f["lon"], "format": "jsonv2", "zoom": 5, "accept-language": "es"})
                time.sleep(1.1)
                dep = (r.get("address") or {}).get("state")
                if dep:
                    for pre in ("Departamento de ", "Departamento del ", "Departamento "):
                        dep = dep.replace(pre, "")
                    f["departamento"] = dep
        except Exception as e:
            print("Nominatim", f.get("nombre"), e)
    print("Siguen sin coordenadas:", [f["nombre"] for f in todas if "lat" not in f])
    # Limpiar nombres ("Tobatí District" -> "Tobatí") y quitar repetidos del mismo departamento.
    for f in todas:
        if f["nombre"].endswith(" District"):
            f["nombre"] = f["nombre"][:-9]
        if f["nombre"].startswith("Distrito de "):
            f["nombre"] = f["nombre"][12:]
    salida, vistos = [], set()
    for f in sorted(todas, key=lambda f: f.get("coord_fuente") == "nominatim"):
        if "lat" not in f:
            continue
        f.setdefault("departamento", "?")
        clave = (sin_tildes(f["nombre"]), f["departamento"])
        if clave in vistos:
            continue
        vistos.add(clave)
        salida.append(f)
    print("Clases usadas:", sorted({c for c in clases}))
    if not any(d["nombre"] == "Asunción" for d in salida):
        salida.append({"id": "Q2933", "nombre": "Asunción", "departamento": "Asunción", "lat": -25.2821, "lon": -57.635})
    return salida


def ajustar(lista):
    """Aplica scripts/ajustes_distritos.json: renombrar, mover de departamento, excluir y agregar."""
    import json
    with open(os.path.join(os.path.dirname(__file__), "ajustes_distritos.json"), encoding="utf-8") as f:
        aj = json.load(f)
    salida = []
    for d in lista:
        d["nombre"] = aj["renombrar"].get(d["nombre"], d["nombre"])
        d["departamento"] = aj["mover"].get(d["nombre"], d["departamento"])
        if d["nombre"] not in aj["excluir"]:
            salida.append(d)
    ya = {(sin_tildes(d["nombre"]), d["departamento"]) for d in salida}
    for a in aj["agregar"]:
        if (sin_tildes(a["nombre"]), a["departamento"]) in ya:
            continue
        try:
            r = pedir_json("https://nominatim.openstreetmap.org/search",
                           {"q": f"{a['nombre']}, {a['departamento']}, Paraguay", "format": "jsonv2", "limit": 1, "countrycodes": "py"})
            time.sleep(1.1)
            if r:
                salida.append({"id": "n-" + sin_tildes(a["nombre"]).replace(" ", "-"), "nombre": a["nombre"],
                               "departamento": a["departamento"], "lat": round(float(r[0]["lat"]), 4),
                               "lon": round(float(r[0]["lon"]), 4), "coord_fuente": "nominatim"})
            else:
                print("No encontrado:", a)
        except Exception as e:
            print("Nominatim", a, e)
    return salida


def main():
    mejor = None
    try:
        lista = desde_wikidata()
        if 240 <= len(lista) <= 300:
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
    lista = ajustar(lista)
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
