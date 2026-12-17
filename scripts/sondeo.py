import urllib.request, re
base="https://www.meteorologia.gov.py/nivel-rio/vermas_convencional.php?code=2000086218"
for q in ["", "&desde=10-12-2026&hasta=17-12-2026", "&desde=2026-12-01&hasta=2026-12-17", "&desde=01/12/2026&hasta=17/12/2026", "&desde=01-12-2025&hasta=31-12-2025", "&desde=01-12-2026&hasta=17-12-2026&page=1"]:
    try:
        h=urllib.request.urlopen(urllib.request.Request(base+q,headers={"User-Agent":"Mozilla/5.0 zumBertoni/0.1"}),timeout=40).read().decode("utf-8","replace")
    except Exception as e:
        print(q, "ERROR", e); continue
    m=re.search(r'var php_vars = (\{.*?\});',h,re.S)
    filas=re.findall(r"<tbody>(.*?)</tbody>",h,re.S)
    tot=re.search(r"Mostrando registros[^<]*",h)
    print("Q",q,"| vars:",(m.group(1)[:300] if m else None),"| tbody:",len(filas[0].strip()) if filas else None,"|",tot.group(0).strip() if tot else None)
