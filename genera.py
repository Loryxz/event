"""
Cifra le foto e genera un QR per ogni persona.

Setup:   pip install cryptography pillow qrcode[pil]
Uso:     metti le foto in foto/ (es. foto/nonna.jpg), modifica PEOPLE e BASE, poi: python genera.py

Nel repo vanno SOLO: index.html e la cartella data/.
NON caricare: foto/, qr/, segreti.json (contengono foto in chiaro e chiavi).
"""
import base64, io, json, os, secrets
from cryptography.hazmat.primitives.ciphers.aead import AESGCM
from PIL import Image
import qrcode

BASE = "https://TUOUSER.github.io/natale/"   # URL finale del sito

GAP = 180   # larghezza del varco tra i tubi, uguale per tutti (150 = difficile, 240 = facilissimo)

# nome del file in foto/ (senza estensione) -> nome mostrato nel sito
PEOPLE = {
    "diego":  {"name": "Diego",  "gap": GAP},
    "giulia": {"name": "Giulia", "gap": GAP},
    "mamma":  {"name": "Mamma",  "gap": GAP},
    "papa":   {"name": "Papà",   "gap": GAP},
}

os.makedirs("data", exist_ok=True)
os.makedirs("qr", exist_ok=True)
secrets_file = "segreti.json"
store = json.load(open(secrets_file)) if os.path.exists(secrets_file) else {}

for slug, info in PEOPLE.items():
    if slug not in store:
        store[slug] = {"id": secrets.token_hex(5),
                       "key": base64.urlsafe_b64encode(secrets.token_bytes(16)).decode()}
    sid, key = store[slug]["id"], store[slug]["key"]

    path = next((f"foto/{slug}{e}" for e in (".jpg", ".jpeg", ".png", ".webp") if os.path.exists(f"foto/{slug}{e}")), None)
    if not path:
        print("Foto mancante per", slug); continue

    img = Image.open(path).convert("RGB")
    img.thumbnail((900, 900))                      # ridimensiona
    buf = io.BytesIO(); img.save(buf, "JPEG", quality=80)   # ri-salvando si perdono EXIF e GPS
    photo = "data:image/jpeg;base64," + base64.b64encode(buf.getvalue()).decode()

    payload = json.dumps({"name": info["name"], "gap": info["gap"], "photo": photo}).encode()
    iv = os.urandom(12)
    blob = iv + AESGCM(base64.urlsafe_b64decode(key)).encrypt(iv, payload, None)
    open(f"data/{sid}.bin", "wb").write(blob)

    url = f"{BASE}?p={sid}#{key}"
    qrcode.make(url, error_correction=qrcode.constants.ERROR_CORRECT_H, box_size=12, border=4).save(f"qr/{slug}.png")
    print(slug, "->", url)

json.dump(store, open(secrets_file, "w"), indent=2)
