import urllib.request, re
t=urllib.request.urlopen(urllib.request.Request("https://www.meteorologia.gov.py/avisos/",headers={"User-Agent":"zumBertoni/0.1"}),timeout=60).read().decode("utf-8","replace")
i=max(t.find("Fen\u00f3meno esperado"), t.find("Fen&oacute;meno"), t.lower().find("fen"+"\u00f3meno")); print("POS",i)
print("<<<"+re.sub(r"\s+"," ",t[i-3000:i+5000])+">>>")
