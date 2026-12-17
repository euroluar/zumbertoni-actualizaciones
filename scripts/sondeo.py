import urllib.request, re
u="https://www.meteorologia.gov.py/nivel-rio/vermas_convencional.php?code=2000086218&desde=01-11-2026&hasta=17-12-2026"
h=urllib.request.urlopen(urllib.request.Request(u,headers={"User-Agent":"zumBertoni/0.1"}),timeout=40).read().decode("utf-8","replace")
m=re.search(r'id="nivel-rio-script-js-extra">(.*?)</script>',h,re.S); print("EXTRA:", (m.group(1)[:1500] if m else None))
i=h.find("<table"); print("TABLA:", h[i:i+2500] if i>=0 else None)
