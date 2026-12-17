"""Sondeo: API del historial de nivel de río de la DMH."""
import urllib.request, re, json
def bajar(u, data=None):
    try:
        r = urllib.request.urlopen(urllib.request.Request(u, data=data, headers={"User-Agent": "zumBertoni/0.1 (github.com/euroluar)"}), timeout=40)
        return r.read().decode("utf-8", "replace")
    except Exception as e:
        return f"ERROR {e}"
js = bajar("https://www.meteorologia.gov.py/wp-content/themes/dmh/assets/plugins/productos/nivel-rio-ver-mas-api.js?ver=1.1")
print("===== JS ver-mas", len(js)); print(js[:6000])
h = bajar("https://www.meteorologia.gov.py/nivel-rio/vermas_convencional.php?code=2000086218")
for m in re.finditer(r"<(input|select|form|script)[^>]*>", h):
    t = m.group(0)
    if "wp-" in t or "gtag" in t or "cdn" in t: continue
    print("TAG:", t[:300])
for m in re.finditer(r"<script>(.{0,1500}?)</script>", h, re.S):
    if "code" in m.group(1) or "api" in m.group(1).lower(): print("SCRIPT:", m.group(1)[:1500])
