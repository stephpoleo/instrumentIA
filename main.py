import json
import zipfile
import pandas as pd
from pathlib import Path
from pymongo import MongoClient, InsertOne

BATCH = 1000
DATA_LOADED = True

client = MongoClient("mongodb://localhost:27017/")
db = client["instrumentos"]
col = db["mediciones"]
base_path = Path("./08")


def load_data_to_mongo(BATCH=BATCH):
    for zip_path in base_path.rglob("*.zip"):
        print(f"Procesando {zip_path.name}...")
        ops = []
        with zipfile.ZipFile(zip_path, "r") as z:
            for name in z.namelist():
                if not name.endswith(".json"):
                    continue
                with z.open(name) as f:
                    for bline in f:
                        rec = json.loads(bline.decode("utf-8"))
                        rec["_source_zip"] = zip_path.name
                        ops.append(InsertOne(rec))
                        if len(ops) >= BATCH:
                            col.bulk_write(ops, ordered=False)
                            ops = []
            if ops:
                col.bulk_write(ops, ordered=False)
        print(f"✓ Cargado: {zip_path.name}")

    print("Importación completa.")


def mongo_to_df():
    cursor = col.find(
        {},  # sin filtro = todos los documentos
        {
            "_id": 0,  # omitir el ObjectId
            "Equipment": 1,
            "TagName": 1,
            "Value": 1,
            "ValueType": 1,
            "Timestamp": 1,
        },
    )

    df = pd.DataFrame(list(cursor))
    return df


if __name__ == "__main__":
    if not DATA_LOADED:
        load_data_to_mongo(BATCH)

    df = mongo_to_df()
    print(df.sample(5, random_state=42))
