import urllib.request, re
def b(u):
    try: return urllib.request.urlopen(urllib.request.Request(u,headers={"User-Agent":"zumBertoni/0.1"}),timeout=60).read().decode("utf-8","replace")
    except Exception as e: return f"ERR {e}"
h=b("https://www.meteorologia.gov.py/")
print("LINKS", sorted(set(re.findall(r'href="([^"]*(?:alert|aviso|advert)[^"]*)"', h, re.I)))[:30])
for u in ["https://www.meteorologia.gov.py/alertas/","https://www.meteorologia.gov.py/alerta/","https://www.meteorologia.gov.py/avisos/"]:
    t=b(u); print("=====",u,len(t)); 
    k=t.lower().find("alerta"); print(re.sub(r"\s+"," ",re.sub(r"<script.*?</script>|<style.*?</style>","",t[k:k+6000],flags=re.S))[:2500])
    print("API", sorted(set(re.findall(r'["\']([^"\']*(?:\.json|api[^"\']*|\.php\?[^"\']*|\.xml|cap)[^"\']*)["\']', t)))[:30])
