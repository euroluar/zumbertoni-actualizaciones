import urllib.request, re
t=urllib.request.urlopen(urllib.request.Request("https://www.meteorologia.gov.py/avisos/",headers={"User-Agent":"zumBertoni/0.1"}),timeout=60).read().decode("utf-8","replace")
i=t.find("Aviso Meteorologico"); 
print("<<<"+re.sub(r"\s+"," ",t[i-1500:i+6000])+">>>")
