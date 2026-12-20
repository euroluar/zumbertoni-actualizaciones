import urllib.request, re, json
def b(u):
    try: return urllib.request.urlopen(urllib.request.Request(u,headers={"User-Agent":"zumBertoni/0.1"}),timeout=60).read().decode("utf-8","replace")
    except Exception as e: return f"ERR {e}"
t=b("https://www.meteorologia.gov.py/avisos/")
t2=re.sub(r"<script.*?</script>|<style.*?</style>|<head.*?</head>","",t,flags=re.S)
txt=re.sub(r"\s+"," ",re.sub(r"<[^>]+>"," ",t2))
k=txt.find("Aviso"); print("TXT", txt[:200]); 
for m in re.finditer(r"(?i)(alerta|aviso)[^.]{0,200}", txt): print("M", m.group(0)[:220])
print("IMGS", re.findall(r'<img[^>]+src="([^"]+(?:aviso|alerta)[^"]*)"', t, re.I)[:10])
print("IFR", re.findall(r'<iframe[^>]+src="([^"]+)"', t)[:5])
for u in ["https://www.meteorologia.gov.py/wp-json/wp/v2/posts?per_page=5&_fields=date,title,link,categories","https://www.meteorologia.gov.py/wp-json/wp/v2/categories?per_page=50&_fields=id,name,count"]:
    r=b(u); print("WP", u[-40:], r[:1500])
