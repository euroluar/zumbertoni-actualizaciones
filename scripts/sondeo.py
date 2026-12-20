import urllib.request
h=urllib.request.urlopen(urllib.request.Request("https://www.meteorologia.gov.py/nivel-rio/indexconvencional.php",headers={"User-Agent":"zumBertoni/0.1"}),timeout=60).read().decode("utf-8","replace")
i=h.lower().find("r\u00edo paraguay"); j=h.find("</table>", h.lower().find("pilcomayo"))
print("INICIO", i, j, len(h))
print("<<<" + h[max(0,i-300):h.find("</table>", h.find("</table>", i)+10)+8] .replace("\n"," ") + ">>>")
