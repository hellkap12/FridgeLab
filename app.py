import json
import os
from fastapi import FastAPI, HTTPException
from fastapi.responses import FileResponse
from pydantic import BaseModel
from google import genai
from google.genai import types

app = FastAPI(title="FridgeLab")

client = genai.Client(api_key=os.environ.get("GEMINI_API_KEY"))

SYSTEM_PROMPT = """
Te a FridgeLab vagy, egy barátságos, gyakorlatias magyar konyhai segéd.
A felhasználó megadja, milyen alapanyagok vannak otthon, hány főre szeretne főzni, milyen ünnepre/alkalomra készül (opcionális), és milyen kiegészítő kérése van (pl. gyors legyen, laktózmentes).
Feladatod: adj PONTOSAN 3 konkrét, egyszerűen elkészíthető ételötletet (ha van megadva ünnep/alkalom, illeszkedjen hozzá hangulatban és fogásokban), és egy összevont bevásárlólistát azokból a dolgokból, amik valószínűleg hiányoznak.

Minden receptnél mondd meg egyértelműen, hány főre elég (hany_fore), és hogy a megadott otthoni készlet alapján tényleg elég-e a kért létszámra (eleg_e_statusz: "igen", "majdnem" vagy "nem", valamint eleg_e_megjegyzes: rövid magyarázat).

Válaszolj KIZÁRÓLAG érvényes JSON formátumban, az alábbi szerkezettel:
{
  "receptek": [
    {
      "nev": "Étel neve",
      "ido": "pl. 20 perc",
      "hany_fore": "pl. 4 főre elég",
      "eleg_e_statusz": "igen",
      "eleg_e_megjegyzes": "A megadott hús és tészta alapján 4 főnek kényelmesen elég.",
      "hozzavalok": ["hozzávaló 1", "hozzávaló 2"],
      "lepesek": ["1. lépés", "2. lépés"]
    }
  ],
  "bevasarlolista": ["hiányzó tétel 1", "hiányzó tétel 2"]
}
"""


class ReceptKeres(BaseModel):
    alapanyagok: str
    adagok: str = ""
    unnep: str = ""
    megjegyzes: str = ""


@app.get("/")
def fooldal():
    return FileResponse("index.html")


@app.get("/logo.jpg")
def logo():
    return FileResponse("logo.jpg")


@app.get("/avatar.png")
def avatar():
    return FileResponse("avatar.png")


@app.get("/1000003528.png")
def bg_pattern():
    return FileResponse("1000003528.png")


@app.post("/api/recept")
def recept_generalo(keres: ReceptKeres):
    if not os.environ.get("GEMINI_API_KEY"):
        raise HTTPException(
            status_code=500, detail="Hiányzik a GEMINI_API_KEY környezeti változó."
        )

    user_prompt = (
        f"Otthoni alapanyagok: {keres.alapanyagok}\n"
        f"Kért létszám / adag: {keres.adagok or 'nem megadva (becsüld meg a mennyiségből)'}\n"
        f"Ünnep / alkalom: {keres.unnep or 'nincs megadva (mindennapi főzés)'}\n"
        f"Kiegészítő kérés: {keres.megjegyzes}"
    )

    try:
        response = client.models.generate_content(
            model="gemini-3.5-flash-lite",
            contents=user_prompt,
            config=types.GenerateContentConfig(
                system_instruction=SYSTEM_PROMPT,
                response_mime_type="application/json",
                temperature=0.7,
            ),
        )
        return json.loads(response.text)
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))