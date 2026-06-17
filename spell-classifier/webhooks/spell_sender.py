import httpx
from schema.spell_classification import SpellClassification

async def send_spell(spell_classification: SpellClassification):
    url = "http://localhost:3000/api/spell"

    if len(spell_classification.signs) == 0:
        return

    async with httpx.AsyncClient() as client:
        response = await client.post(url, json=spell_classification.model_dump())
        print("Spell has been sent now!")
        print(response.json())
