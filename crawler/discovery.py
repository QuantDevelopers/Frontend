import os
import json
import logging
from typing import List, Dict, Any, Optional
import pandas as pd

from .utils.normalizer import normalize_persian
from .utils.rate_limiter import TSETMCClient

logging.basicConfig(level=logging.INFO, format="%(asctime)s [%(levelname)s] %(message)s")
logger = logging.getLogger("discovery")

OPTION_WATCH_URL = "http://cdn.tsetmc.com/api/Instrument/GetInstrumentOptionMarketWatch/0"

class ContractDiscovery:
    def __init__(self, client: Optional[TSETMCClient] = None):
        self.client = client or TSETMCClient()
        base_dir = os.path.dirname(os.path.abspath(__file__))
        self.data_dir = os.path.join(base_dir, "data", "registry")
        self.fixture_dir = os.path.join(base_dir, "tests", "fixtures")
        os.makedirs(self.data_dir, exist_ok=True)
        os.makedirs(self.fixture_dir, exist_ok=True)

    def fetch_market_watch(self) -> Dict[str, Any]:
        resp = self.client.get(OPTION_WATCH_URL)
        if resp and resp.status_code == 200:
            data = resp.json()
            with open(os.path.join(self.fixture_dir, "sample_option_watch.json"), "w", encoding="utf-8") as f:
                json.dump(data, f, ensure_ascii=False, indent=2)
            return data
        fixture_path = os.path.join(self.fixture_dir, "sample_option_watch.json")
        if os.path.exists(fixture_path):
            with open(fixture_path, "r", encoding="utf-8") as f:
                return json.load(f)
        raise RuntimeError("Failed to fetch option watch data.")

    def parse_contracts(self, payload: Dict[str, Any]):
        raw_items = payload.get("instrumentOptMarketWatch", [])
        underlyings_map = {}
        active_contracts = []

        for row in raw_items:
            ua_ins_code = str(row.get("uaInsCode", "")).strip()
            if not ua_ins_code:
                continue
            ua_symbol = normalize_persian(str(row.get("lval30_UA", "")).strip())
            strike = float(row.get("strikePrice", 0) or 0)
            contract_size = int(row.get("contractSize", 1000) or 1000)
            begin_date = str(row.get("beginDate", "")).strip()
            end_date = str(row.get("endDate", "")).strip()

            if ua_ins_code not in underlyings_map:
                market = "صندوق" if "اهرم" in ua_symbol or "طلا" in ua_symbol else "بورس"
                underlyings_map[ua_ins_code] = {
                    "insCode": ua_ins_code,
                    "symbol": ua_symbol,
                    "name": ua_symbol,
                    "market": market,
                    "last_price": float(row.get("pDrCotVal_UA", 0) or row.get("pClosing_UA", 0) or 0),
                    "close_price": float(row.get("pClosing_UA", 0) or 0),
                    "yesterday_price": float(row.get("priceYesterday_UA", 0) or 0),
                    "active_options_count": 0,
                    "call_count": 0,
                    "put_count": 0,
                    "discovered_by": "tsetmc_option_watch_api",
                }

            # Call
            call_ins = str(row.get("insCode_C", "")).strip()
            call_sym = normalize_persian(str(row.get("lVal18AFC_C", "")).strip())
            if call_ins and call_sym:
                active_contracts.append({
                    "insCode": call_ins, "symbol": call_sym, "side": "Call",
                    "uaInsCode": ua_ins_code, "underlying_symbol": ua_symbol,
                    "strike_price": strike, "contract_size": contract_size,
                    "begin_date": begin_date, "expiry_date": end_date,
                    "last_price": float(row.get("pDrCotVal_C", 0) or 0),
                    "discovered_by": "tsetmc_option_watch_api",
                })
                underlyings_map[ua_ins_code]["call_count"] += 1
                underlyings_map[ua_ins_code]["active_options_count"] += 1

            # Put
            put_ins = str(row.get("insCode_P", "")).strip()
            put_sym = normalize_persian(str(row.get("lVal18AFC_P", "")).strip())
            if put_ins and put_sym:
                active_contracts.append({
                    "insCode": put_ins, "symbol": put_sym, "side": "Put",
                    "uaInsCode": ua_ins_code, "underlying_symbol": ua_symbol,
                    "strike_price": strike, "contract_size": contract_size,
                    "begin_date": begin_date, "expiry_date": end_date,
                    "last_price": float(row.get("pDrCotVal_P", 0) or 0),
                    "discovered_by": "tsetmc_option_watch_api",
                })
                underlyings_map[ua_ins_code]["put_count"] += 1
                underlyings_map[ua_ins_code]["active_options_count"] += 1

        underlyings_list = list(underlyings_map.values())
        for u in underlyings_list:
            if u["yesterday_price"] > 0 and u["last_price"] > 0:
                u["price_change"] = round(((u["last_price"] - u["yesterday_price"]) / u["yesterday_price"]) * 100, 2)
            else:
                u["price_change"] = 0.0

        return underlyings_list, active_contracts

    def run(self):
        payload = self.fetch_market_watch()
        underlyings, contracts = self.parse_contracts(payload)

        with open(os.path.join(self.data_dir, "underlyings.json"), "w", encoding="utf-8") as f:
            json.dump(underlyings, f, ensure_ascii=False, indent=2)
        pd.DataFrame(underlyings).to_csv(os.path.join(self.data_dir, "underlyings.csv"), index=False, encoding="utf-8-sig")

        with open(os.path.join(self.data_dir, "active_contracts.json"), "w", encoding="utf-8") as f:
            json.dump(contracts, f, ensure_ascii=False, indent=2)
        pd.DataFrame(contracts).to_csv(os.path.join(self.data_dir, "active_contracts.csv"), index=False, encoding="utf-8-sig")

        logger.info(f"Discovery complete! Discovered {len(underlyings)} underlyings and {len(contracts)} contracts.")
        return underlyings, contracts

if __name__ == "__main__":
    discovery = ContractDiscovery()
    discovery.run()
