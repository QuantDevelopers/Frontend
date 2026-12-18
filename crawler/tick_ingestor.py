import os
import json
import hashlib
import logging
from datetime import datetime, timezone
import pandas as pd
from .utils.rate_limiter import TSETMCClient

logging.basicConfig(level=logging.INFO, format="%(asctime)s [%(levelname)s] %(message)s")
logger = logging.getLogger("tick_ingestor")

def format_heven(heven_val):
    if heven_val is None:
        return "00:00:00"
    num_str = str(int(heven_val)).zfill(6)
    return f"{num_str[0:2]}:{num_str[2:4]}:{num_str[4:6]}"

class TickIngestor:
    def __init__(self, client=None):
        self.client = client or TSETMCClient()
        base_dir = os.path.dirname(os.path.abspath(__file__))
        self.raw_dir = os.path.join(base_dir, "data", "raw", "ticks")
        self.manifest_dir = os.path.join(base_dir, "data", "manifests", "ticks")
        self.clean_dir = os.path.join(base_dir, "data", "clean", "ticks")
        for d in [self.raw_dir, self.manifest_dir, self.clean_dir]:
            os.makedirs(d, exist_ok=True)

    def ingest_sample(self, ins_code="42511156565416187", date_str="20261028"):
        url = f"http://cdn.tsetmc.com/api/Trade/GetTradeHistory/{ins_code}/{date_str}/true"
        resp = self.client.get(url)
        if not resp or resp.status_code != 200:
            raise RuntimeError("Failed to fetch tick history.")

        raw_bytes = resp.content
        payload = resp.json()

        # Save raw
        ins_dir = os.path.join(self.raw_dir, ins_code)
        os.makedirs(ins_dir, exist_ok=True)
        raw_path = os.path.join(ins_dir, f"{date_str}.json")
        with open(raw_path, "wb") as f:
            f.write(raw_bytes)

        # Parse
        trade_items = payload.get("tradeHistory") or []
        clean_records = []
        for item in trade_items:
            clean_records.append({
                "insCode": ins_code, "date": date_str,
                "nTran": int(item.get("nTran", 0) or 0),
                "hEven": item.get("hEven", 0),
                "time": format_heven(item.get("hEven", 0)),
                "price": float(item.get("pTran", 0) or 0),
                "quantity": int(item.get("qTitTran", 0) or 0),
                "contract_size": 1000,
                "notional_value": float(item.get("pTran", 0) or 0) * int(item.get("qTitTran", 0) or 0) * 1000,
                "is_canceled": bool(int(item.get("canceled", 0) or 0)),
            })
        clean_records.sort(key=lambda x: x["nTran"])

        # Manifest
        manifest = {
            "insCode": ins_code, "date": date_str, "status": "ok",
            "records_count": len(clean_records), "raw_size_bytes": len(raw_bytes),
            "sha256": hashlib.sha256(raw_bytes).hexdigest(),
            "fetched_at": datetime.now(timezone.utc).isoformat(),
        }
        with open(os.path.join(self.manifest_dir, f"{ins_code}_{date_str}_manifest.json"), "w", encoding="utf-8") as f:
            json.dump(manifest, f, indent=2)

        # Clean output
        with open(os.path.join(self.clean_dir, f"{ins_code}_{date_str}_clean.json"), "w", encoding="utf-8") as f:
            json.dump(clean_records, f, indent=2, ensure_ascii=False)
        pd.DataFrame(clean_records).to_csv(os.path.join(self.clean_dir, f"{ins_code}_{date_str}_clean.csv"), index=False, encoding="utf-8-sig")

        logger.info(f"Ingested {len(clean_records)} trades for {ins_code}")
        return manifest

if __name__ == "__main__":
    ingestor = TickIngestor()
    ingestor.ingest_sample()
