import json

with open("/root/Catalog/KIA/synonyms/response_1763982534053.json", "r", encoding="utf-8") as f:
    data = json.load(f)

vecs = data["points"][0]["vector"]

for name, values in vecs.items():
    print(name, len(values))
