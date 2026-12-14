
from fastapi import FastAPI, HTTPException
from fastapi.responses import FileResponse, HTMLResponse
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel
from pathlib import Path
import sqlite3, uuid, json, base64, io, qrcode, os
from datetime import datetime, timedelta

ROOT = Path(__file__).resolve().parent
DB = ROOT / "demo.db"
app = FastAPI(title="FFS Farmer + Retailer Demo")
app.mount("/static", StaticFiles(directory=ROOT / "static"), name="static")

def db():
    con = sqlite3.connect(DB)
    con.row_factory = sqlite3.Row
    return con

def init_db():
    with db() as con:
        con.execute("""CREATE TABLE IF NOT EXISTS qr_requests(
            token TEXT PRIMARY KEY, farmer TEXT, village TEXT, land TEXT, crop TEXT,
            items TEXT, status TEXT, created TEXT)""")
        con.execute("""CREATE TABLE IF NOT EXISTS bills(
            id INTEGER PRIMARY KEY AUTOINCREMENT, token TEXT, farmer TEXT,
            items TEXT, total REAL, created TEXT)""")
init_db()

class QRRequest(BaseModel):
    farmer: str
    village: str
    land: str
    crop: str
    items: list[dict]

class Verify(BaseModel):
    token: str

class Bill(BaseModel):
    token: str
    items: list[dict]

@app.get("/")
def home():
    return FileResponse(ROOT / "static" / "index.html")

@app.get("/farmer")
def farmer():
    return FileResponse(ROOT / "static" / "farmer.html")

@app.get("/seller")
def seller():
    return FileResponse(ROOT / "static" / "seller.html")

@app.get("/api/products")
def products():
    return [
      {"id":"urea","name":"Urea","bag":"45 kg","demo_price":266.50},
      {"id":"dap","name":"DAP","bag":"50 kg","demo_price":1350.00},
      {"id":"npk","name":"NPK 10:26:26","bag":"50 kg","demo_price":1470.00},
      {"id":"mop","name":"MOP","bag":"50 kg","demo_price":1700.00},
      {"id":"ssp","name":"SSP","bag":"50 kg","demo_price":500.00}
    ]

@app.post("/api/farmer/qr")
def create_qr(req: QRRequest):
    if not req.farmer.strip() or not req.crop.strip() or not req.items:
        raise HTTPException(400, "Farmer, crop and at least one fertilizer are required.")
    token = uuid.uuid4().hex
    created = datetime.utcnow().isoformat()
    with db() as con:
        con.execute("INSERT INTO qr_requests VALUES(?,?,?,?,?,?,?,?)",
          (token, req.farmer, req.village, req.land, req.crop,
           json.dumps(req.items), "PENDING", created))
    qr = qrcode.QRCode(box_size=8, border=2)
    qr.add_data(token)
    qr.make(fit=True)
    image = qr.make_image(fill_color="black", back_color="white")
    buf = io.BytesIO()
    image.save(buf, format="PNG")
    data = base64.b64encode(buf.getvalue()).decode()
    return {"token": token, "qr_data": "data:image/png;base64," + data,
            "status":"PENDING", "message":"Demo QR generated. Not an official FFS QR."}

@app.get("/api/seller/request/{token}")
def get_request(token: str):
    with db() as con:
        row = con.execute("SELECT * FROM qr_requests WHERE token=?", (token,)).fetchone()
    if not row:
        raise HTTPException(404, "QR request not found.")
    return dict(row)

@app.post("/api/seller/verify")
def verify(req: Verify):
    with db() as con:
        row = con.execute("SELECT * FROM qr_requests WHERE token=?", (req.token,)).fetchone()
        if not row:
            raise HTTPException(404, "QR request not found.")
        if row["status"] != "PENDING":
            raise HTTPException(400, "This QR is not pending.")
        con.execute("UPDATE qr_requests SET status='VERIFIED_DEMO' WHERE token=?", (req.token,))
    return {"ok":True, "status":"VERIFIED_DEMO",
            "message":"Simulated biometric check passed. No fingerprint was captured."}

@app.post("/api/seller/bill")
def create_bill(req: Bill):
    with db() as con:
        row = con.execute("SELECT * FROM qr_requests WHERE token=?", (req.token,)).fetchone()
        if not row:
            raise HTTPException(404, "QR request not found.")
        if row["status"] != "VERIFIED_DEMO":
            raise HTTPException(400, "Complete demo farmer verification first.")
        total = 0.0
        clean = []
        for item in req.items:
            try:
                name = str(item["name"])
                qty = int(item["qty"])
                price = float(item["price"])
                if qty <= 0 or price < 0: raise ValueError()
            except Exception:
                raise HTTPException(400, "Invalid bill item.")
            subtotal = qty * price
            total += subtotal
            clean.append({"name":name,"qty":qty,"price":price,"subtotal":round(subtotal,2)})
        if not clean:
            raise HTTPException(400, "Add at least one bill item.")
        cur = con.execute("INSERT INTO bills(token,farmer,items,total,created) VALUES(?,?,?,?,?)",
            (req.token,row["farmer"],json.dumps(clean),round(total,2),datetime.utcnow().isoformat()))
        bill_id = cur.lastrowid
        con.execute("UPDATE qr_requests SET status='BILLED_DEMO' WHERE token=?", (req.token,))
    return {"bill_id":bill_id,"farmer":row["farmer"],"items":clean,"total":round(total,2),
            "created":datetime.now().strftime("%d-%m-%Y %I:%M %p"),
            "notice":"DEMO BILL — NOT A GOVERNMENT DBT/FFS RECEIPT"}

@app.get("/api/seller/login")
def seller_login(retailer_id: str, password: str):
    # Demo-only credentials. Replace with secure authentication before any real deployment.
    expected_id = os.getenv("DEMO_RETAILER_ID", "DEMO123")
    expected_pw = os.getenv("DEMO_RETAILER_PASSWORD", "demo123")
    if retailer_id != expected_id or password != expected_pw:
        raise HTTPException(401, "Invalid demo retailer ID or password.")
    return {"ok":True,"retailer":"Demo Fertilizer Retailer","notice":"Demo login only"}
