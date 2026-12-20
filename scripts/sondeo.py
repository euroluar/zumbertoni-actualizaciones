import urllib.request, re
t=urllib.request.urlopen(urllib.request.Request("https://www.meteorologia.gov.py/avisos/",headers={"User-Agent":"zumBertoni/0.1"}),timeout=60).read().decode("utf-8","replace")
pos=[m.start() for m in re.finditer("esperado", t)]; print("POS", pos)
i=pos[-1]
print("<<<"+re.sub(r"\s+"," ",t[max(0,i-3000):i+5000])+">>>")
