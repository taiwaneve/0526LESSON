import requests
from bs4 import BeautifulSoup
url = "https://tcyang2026-a.vercel.app/about"
Data = requests.get(url)
#print(Data.text)
sp = BeautifulSoup(Data.text, "html.parser")
result=sp.select("img")

for item in result:
    print(item.text)
    print(item)
    print()
