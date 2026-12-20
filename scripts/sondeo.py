import urllib.request, re
h=urllib.request.urlopen(urllib.request.Request("https://www.meteorologia.gov.py/nivel-rio/indexconvencional.php",headers={"User-Agent":"zumBertoni/0.1"}),timeout=60).read().decode("utf-8","replace")
i=h.find("code="); 
for m in re.finditer(r"(?i)r(?:[ií]|&iacute;)o\s+\w+", h): print("TIT", m.start(), repr(h[m.start()-80:m.end()+20]))
print("<<<" + h[i-2500:i+2500].replace("\n"," ") + ">>>")
