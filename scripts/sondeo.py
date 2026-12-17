"""Sondeo: páginas de nivel de río de la DMH."""
import urllib.request, ssl, re
ctx = ssl.create_default_context()
def bajar(u):
    for verificar in (True, False):
        try:
            c = ctx if verificar else ssl._create_unverified_context()
            r = urllib.request.urlopen(urllib.request.Request(u, headers={"User-Agent": "zumBertoni/0.1 (github.com/euroluar)"}), timeout=40, context=c)
            return r.read().decode("utf-8", "replace"), verificar
        except Exception as e:
            print("ERROR", verificar, u, e)
    return "", None
for u in ["https://www.meteorologia.gov.py/nivel-rio/indexconvencional.php",
          "https://www.meteorologia.gov.py/nivel-rio/vermas_convencional.php?code=2000086218",
          "https://www.meteorologia.gov.py/nivel-rio/indexautomatica.php"]:
    h, v = bajar(u)
    print("=====", u, "len", len(h), "ssl", v)
    i = h.find("Asunci")
    print(h[max(0, i-1500):i+2500])
    print("--- scripts/urls:", sorted(set(re.findall(r'(?:src|href|url)\s*[:=]\s*["\']([^"\']+(?:php|json|csv|js)[^"\']*)', h)))[:40])
    for m in re.finditer(r"(fetch|\$\.(?:ajax|get|post|getJSON)|XMLHttpRequest)[^;]{0,200}", h):
        print("AJAX:", m.group(0)[:200])
    for m in re.finditer(r"(data\s*:\s*\[[^\]]{0,400}|labels\s*:\s*\[[^\]]{0,300})", h):
        print("CHART:", m.group(0)[:400])
