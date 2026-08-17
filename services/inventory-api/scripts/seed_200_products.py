"""
Script para agregar 200 productos de prueba a inventory-api (BeatStore).
Version standalone: solo depende de pymongo, no del paquete app/ completo,
para evitar tener que compilar fastapi/pydantic localmente.

Uso (desde services/inventory-api, con las variables de entorno de
producción ya exportadas en la sesión de PowerShell):

    python scripts/seed_200_products.py

Es idempotente: si un SKU ya existe, no lo vuelve a insertar.
"""
from datetime import datetime, timezone
import os
import random
import sys

from pymongo import MongoClient

random.seed(42)  # reproducible: siempre genera los mismos 200 productos

MONGODB_URI = os.environ.get("MONGODB_URI")
MONGODB_DATABASE = os.environ.get("MONGODB_DATABASE")

if not MONGODB_URI or not MONGODB_DATABASE:
    print("ERROR: faltan las variables de entorno MONGODB_URI y/o MONGODB_DATABASE.")
    print("Revisa que las hayas exportado en esta misma sesión de PowerShell.")
    sys.exit(1)

client = MongoClient(MONGODB_URI)
db = client[MONGODB_DATABASE]

STALE_CATEGORY_NAME = "PruebaFinal002"
FALLBACK_CATEGORY_NAME = "Accesorios"

CATEGORIES = [
    {"name": "Guitarras", "description": "Guitarras acústicas y eléctricas"},
    {"name": "Baterías", "description": "Baterías acústicas y electrónicas"},
    {"name": "Teclados", "description": "Pianos, teclados y sintetizadores"},
    {"name": "Accesorios", "description": "Cuerdas, baquetas, estuches, cables"},
    {"name": "Audio", "description": "Micrófonos, bocinas y consolas"},
]
BRANDS = ["Yamaha", "Fender", "Gibson", "Pearl", "Shure"]

CATALOG_TEMPLATES = {
    "Guitarras": [
        ("Guitarra eléctrica Stratocaster", 850000, True),
        ("Guitarra eléctrica Telecaster", 790000, True),
        ("Guitarra eléctrica Les Paul", 1250000, True),
        ("Guitarra acústica dreadnought", 459900, True),
        ("Guitarra clásica de estudio", 320000, True),
        ("Guitarra bajo eléctrico 4 cuerdas", 690000, True),
        ("Guitarra bajo eléctrico 5 cuerdas", 890000, True),
        ("Guitarra electroacústica", 610000, True),
        ("Guitarra de 12 cuerdas", 720000, True),
        ("Guitarra para zurdos", 680000, True),
    ],
    "Baterías": [
        ("Batería acústica Export 5 piezas", 1299900, True),
        ("Batería acústica Standard 5 piezas", 990000, True),
        ("Batería electrónica compacta", 1150000, True),
        ("Batería electrónica profesional", 1890000, True),
        ("Set de platillos 3 piezas", 450000, False),
        ("Caja (snare) de estudio", 280000, False),
        ("Bombo de pedal doble", 320000, False),
        ("Batería infantil / iniciación", 590000, True),
    ],
    "Teclados": [
        ("Piano digital 88 teclas contrapesadas", 1450000, True),
        ("Teclado arreglador 61 teclas", 890000, True),
        ("Sintetizador analógico", 1690000, True),
        ("Teclado portátil de iniciación", 350000, True),
        ("Piano de escenario (stage piano)", 2150000, True),
        ("Controlador MIDI 49 teclas", 480000, False),
        ("Órgano electrónico", 990000, True),
    ],
    "Accesorios": [
        ("Set de cuerdas para guitarra eléctrica", 19900, False),
        ("Set de cuerdas para guitarra acústica", 21900, False),
        ("Set de cuerdas para bajo", 34900, False),
        ("Baquetas de madera par", 15900, False),
        ("Estuche rígido para guitarra", 89900, False),
        ("Funda acolchada para guitarra", 45900, False),
        ("Correa para guitarra ajustable", 25900, False),
        ("Cable instrumento 6 metros", 22900, False),
        ("Afinador digital de pinza", 18900, False),
        ("Capo transportador", 12900, False),
        ("Púas de guitarra (paquete 12)", 5900, False),
        ("Atril para partituras", 29900, False),
        ("Soporte de piso para guitarra", 34900, False),
        ("Banco ajustable para teclado", 42900, False),
        ("Metrónomo digital", 19900, False),
        ("Kit de limpieza para instrumentos", 24900, False),
    ],
    "Audio": [
        ("Micrófono dinámico vocal", 189900, False),
        ("Micrófono de condensador para estudio", 289900, False),
        ("Bocina activa 12 pulgadas", 549900, False),
        ("Bocina activa 15 pulgadas", 649900, False),
        ("Consola de mezclas 8 canales", 459900, False),
        ("Consola de mezclas 16 canales", 890000, False),
        ("Interfaz de audio 2 entradas", 249900, False),
        ("Audífonos de monitoreo de estudio", 129900, False),
        ("Micrófono inalámbrico de mano", 349900, False),
        ("Soporte de micrófono con jirafa", 29900, False),
        ("Subwoofer activo para escenario", 799900, False),
        ("Amplificador de guitarra 20W", 249900, False),
        ("Amplificador de bajo 40W", 349900, False),
    ],
}

CATEGORY_ABBR = {
    "Guitarras": "GTR",
    "Baterías": "BAT",
    "Teclados": "TEC",
    "Accesorios": "ACC",
    "Audio": "AUD",
}
BRAND_ABBR = {
    "Yamaha": "YAM",
    "Fender": "FEN",
    "Gibson": "GIB",
    "Pearl": "PRL",
    "Shure": "SHU",
}

TARGET_COUNT = 200


def ensure_categories(now):
    category_ids = {}
    for cat in CATEGORIES:
        existing = db.categories.find_one({"name": cat["name"]})
        if existing:
            category_ids[cat["name"]] = existing["_id"]
            continue
        result = db.categories.insert_one({**cat, "createdAt": now, "updatedAt": now})
        category_ids[cat["name"]] = result.inserted_id
    return category_ids


def ensure_brands(now):
    brand_ids = {}
    for name in BRANDS:
        existing = db.brands.find_one({"name": name})
        if existing:
            brand_ids[name] = existing["_id"]
            continue
        result = db.brands.insert_one({"name": name, "createdAt": now, "updatedAt": now})
        brand_ids[name] = result.inserted_id
    return brand_ids


def remove_stale_category(category_ids, now):
    stale = db.categories.find_one({"name": STALE_CATEGORY_NAME})
    if not stale:
        print(f"La categoría '{STALE_CATEGORY_NAME}' no existe, nada que quitar.")
        return

    fallback_id = category_ids[FALLBACK_CATEGORY_NAME]
    moved = db.products.update_many(
        {"categoryId": str(stale["_id"])},
        {"$set": {"categoryId": str(fallback_id), "updatedAt": now}},
    )
    if moved.modified_count:
        print(f"Se reasignaron {moved.modified_count} producto(s) de "
              f"'{STALE_CATEGORY_NAME}' a '{FALLBACK_CATEGORY_NAME}'.")

    db.categories.delete_one({"_id": stale["_id"]})
    print(f"Categoría '{STALE_CATEGORY_NAME}' eliminada.")


def build_products(category_ids, brand_ids, now):
    products = []
    used_skus = set()
    counters = {}

    def next_sku(cat_abbr, brand_abbr):
        key = (cat_abbr, brand_abbr)
        counters[key] = counters.get(key, 0) + 1
        return f"{cat_abbr}-{brand_abbr}-{counters[key]:04d}"

    def next_barcode(index):
        return f"750{str(1000000 + index).zfill(10)}"

    index = 0
    category_names = list(CATALOG_TEMPLATES.keys())
    while len(products) < TARGET_COUNT:
        for cat_name in category_names:
            if len(products) >= TARGET_COUNT:
                break
            templates = CATALOG_TEMPLATES[cat_name]
            model, base_price, rentable = random.choice(templates)

            if cat_name == "Accesorios" and random.random() < 0.3:
                brand_name = None
            else:
                brand_name = random.choice(BRANDS)

            cat_abbr = CATEGORY_ABBR[cat_name]
            brand_abbr = BRAND_ABBR.get(brand_name, "GEN")
            sku = next_sku(cat_abbr, brand_abbr)
            if sku in used_skus:
                continue
            used_skus.add(sku)

            price_variation = random.randint(-8, 15) * 1000
            price = max(base_price + price_variation, 1000)
            stock_qty = random.randint(2, 40)
            min_stock = max(1, stock_qty // 8)

            name = f"{model} {brand_name}" if brand_name else model

            products.append({
                "name": name,
                "sku": sku,
                "barcode": next_barcode(index),
                "categoryId": str(category_ids[cat_name]),
                "brandId": str(brand_ids[brand_name]) if brand_name else None,
                "priceInCents": price,
                "isRentable": rentable,
                "rentalPriceInCents": round(price * 0.03 / 100) * 100 if rentable else None,
                "stock": {"quantity": stock_qty, "reserved": 0, "minStock": min_stock},
                "description": None,
                "supplierId": None,
                "attributes": {},
                "images": [],
                "isActive": True,
                "createdAt": now,
                "updatedAt": now,
            })
            index += 1

    return products[:TARGET_COUNT]


def run():
    now = datetime.now(timezone.utc)

    category_ids = ensure_categories(now)
    brand_ids = ensure_brands(now)
    remove_stale_category(category_ids, now)

    products = build_products(category_ids, brand_ids, now)

    inserted, skipped = 0, 0
    for product in products:
        if db.products.find_one({"sku": product["sku"]}):
            skipped += 1
            continue
        db.products.insert_one(product)
        inserted += 1

    print(f"Listo: {inserted} productos nuevos insertados, {skipped} ya existían (omitidos).")
    print(f"Total de productos generados por el script: {len(products)}")


if __name__ == "__main__":
    run()
