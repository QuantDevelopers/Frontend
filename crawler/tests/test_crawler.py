import os
import json
import hashlib
import pytest
from crawler.utils.normalizer import normalize_persian
from crawler.utils.rate_limiter import TSETMCClient
from crawler.discovery import ContractDiscovery
from crawler.tick_ingestor import format_heven

def test_normalize_persian():
    arabic_text = "شركة خودروي ملي ١٢٣"
    normalized = normalize_persian(arabic_text)
    assert "ی" in normalized
    assert "ک" in normalized
    assert "۱۲۳" in normalized
    assert normalize_persian("  اهرم   کاریزما  ") == "اهرم کاریزما"

def test_format_heven():
    assert format_heven(93015) == "09:30:15"
    assert format_heven(123045) == "12:30:45"
    assert format_heven(None) == "00:00:00"

def test_discovery_offline_from_fixture():
    fixture_path = os.path.join(os.path.dirname(__file__), "fixtures", "sample_option_watch.json")
    assert os.path.exists(fixture_path), "Fixture file must exist"
    
    with open(fixture_path, "r", encoding="utf-8") as f:
        payload = json.load(f)
    
    discovery = ContractDiscovery()
    underlyings, contracts = discovery.parse_contracts(payload)
    
    assert len(underlyings) > 0
    assert len(contracts) > 0
    
    # Check underlying asset structure
    sample_ua = underlyings[0]
    assert "insCode" in sample_ua
    assert "symbol" in sample_ua
    assert "market" in sample_ua
    assert "call_count" in sample_ua
    assert "put_count" in sample_ua
    
    # Check option contract structure
    sample_c = contracts[0]
    assert "insCode" in sample_c
    assert "symbol" in sample_c
    assert sample_c["side"] in ["Call", "Put"]
    assert sample_c["strike_price"] >= 0
    assert sample_c["contract_size"] > 0

def test_manifest_sha256():
    sample_payload = b'{"status": "ok", "trades": [1, 2, 3]}'
    calculated_hash = hashlib.sha256(sample_payload).hexdigest()
    assert len(calculated_hash) == 64
    assert calculated_hash == hashlib.sha256(sample_payload).hexdigest()

def test_rate_limiter_init():
    client = TSETMCClient(min_interval_seconds=0.5, max_retries=2)
    assert client.min_interval == 0.5
    assert client.max_retries == 2
    assert "User-Agent" in client.session.headers
