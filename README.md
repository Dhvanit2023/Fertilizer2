# Two-Portal FFS-style Fertilizer Workflow Demo

This project contains two separate web portals:
- Farmer portal: demo login, land/crop selection, illustrative fertilizer list, bag selection and QR generation.
- Retailer portal: demo retailer ID/password, camera QR scan (or manual token), simulated biometric verification, retailer-entered bags/prices, final bill and browser print.

## Safety and scope
This is an independent educational prototype. It is NOT the official FFS app, DBT POS software, iFMS/e-Urvarak service, or a government application. It does not connect to government systems, Aadhaar, real biometric devices, subsidy records, payment systems or retailer IDs. Never enter real personal or biometric data. Fertilizer list and prices are sample demo values, not recommendations or official prices.

## Run locally
Requires Python 3.10+.

```bash
python -m venv .venv
# Windows:
.venv\\Scripts\\activate
# Linux/macOS:
source .venv/bin/activate

pip install -r requirements.txt
uvicorn app.main:app --reload
```

Open:
- Home: http://127.0.0.1:8000/
- Farmer: http://127.0.0.1:8000/farmer
- Seller: http://127.0.0.1:8000/seller

Demo retailer credentials:
- ID: DEMO123
- Password: demo123

## Camera QR scanning
Camera scanning works on localhost and on HTTPS-hosted sites in supported browsers. If camera permission is unavailable, paste the QR reference shown under the farmer QR code into the seller portal.

## Hosting on Render
1. Create a GitHub repository and upload this project.
2. In Render, choose New > Blueprint and connect the repository.
3. Render reads `render.yaml` and deploys the FastAPI app.
4. Set `DEMO_RETAILER_ID` and `DEMO_RETAILER_PASSWORD` environment variables in Render if you want different demo credentials.

Note: Render's default filesystem may be ephemeral; the demo SQLite database can reset on redeploy/restart. For persistent hosting, attach a persistent disk and place the SQLite DB on it, or move to a managed PostgreSQL database. Do not expose this demo publicly with default credentials for real business use.
