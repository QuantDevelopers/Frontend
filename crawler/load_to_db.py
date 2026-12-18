"""
Loads crawled real data (underlyings & active option contracts)
into the backend PostgreSQL database (quant_postgres).
Usage:
    python -m crawler.load_to_db
"""

import os
import json
import subprocess

def load_data_to_postgres():
    base_dir = os.path.dirname(os.path.abspath(__file__))
    underlyings_file = os.path.join(base_dir, "data", "registry", "underlyings.json")
    contracts_file = os.path.join(base_dir, "data", "registry", "active_contracts.json")

    if not os.path.exists(underlyings_file) or not os.path.exists(contracts_file):
        print("Crawler registry files not found. Running discovery first...")
        from .discovery import ContractDiscovery
        ContractDiscovery().run()

    with open(underlyings_file, "r", encoding="utf-8") as f:
        underlyings = json.load(f)

    with open(contracts_file, "r", encoding="utf-8") as f:
        contracts = json.load(f)

    sql_statements = []

    # 1. Update/Insert Underlyings with real tsetmc_id
    for u in underlyings:
        sym = u["symbol"].replace("'", "''")
        name = u["name"].replace("'", "''")
        ins = u["insCode"]
        mkt = "Fund" if u["market"] == "صندوق" else ("Farabourse" if u["market"] == "فرابورس" else "Bourse")
        
        sql = f"""
        INSERT INTO underlying_assets (symbol_fa, name_fa, tsetmc_id, market_type, is_active, created_at, updated_at)
        VALUES ('{sym}', '{name}', '{ins}', '{mkt}', true, NOW(), NOW())
        ON CONFLICT (symbol_fa) 
        DO UPDATE SET tsetmc_id = EXCLUDED.tsetmc_id, name_fa = EXCLUDED.name_fa;
        """
        sql_statements.append(sql)

    # 2. Insert Option Contracts
    for c in contracts:
        sym = c["symbol"].replace("'", "''")
        name = c.get("name", sym).replace("'", "''")
        ctype = c["side"].upper()
        strike = c["strike_price"]
        csize = c["contract_size"]
        ins = c["insCode"]
        ua_ins = c["uaInsCode"]
        
        # parse date
        exp_raw = c.get("expiry_date", "")
        if len(exp_raw) == 8:
            exp_date = f"{exp_raw[:4]}-{exp_raw[4:6]}-{exp_raw[6:]}"
        else:
            exp_date = "2027-01-20"

        sql = f"""
        INSERT INTO option_contracts (
            underlying_asset_id, symbol_fa, name_fa, contract_type, 
            strike_price, contract_size, expiration_date, tsetmc_id, is_active, status, created_at, updated_at
        )
        SELECT id, '{sym}', '{name}', '{ctype}', {strike}, {csize}, '{exp_date}'::date, '{ins}', true, 'ACTIVE', NOW(), NOW()
        FROM underlying_assets WHERE tsetmc_id = '{ua_ins}' OR symbol_fa = '{c.get("underlying_symbol", "")}'
        ON CONFLICT (symbol_fa) DO NOTHING;
        """
        sql_statements.append(sql)

    full_sql = "\n".join(sql_statements)
    
    # Execute directly into quant_postgres container
    cmd = ["docker", "exec", "-i", "quant_postgres", "psql", "-U", "postgres", "-d", "quant_db"]
    proc = subprocess.Popen(cmd, stdin=subprocess.PIPE, stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True, encoding="utf-8")
    stdout, stderr = proc.communicate(input=full_sql)

    if proc.returncode == 0:
        print(f"SUCCESS: Loaded {len(underlyings)} underlyings and {len(contracts)} option contracts into PostgreSQL!")
    else:
        print(f"ERROR: {stderr}")

if __name__ == "__main__":
    load_data_to_postgres()
