import time
import random
import logging
from typing import Optional, Dict, Any
import requests

logging.basicConfig(level=logging.INFO, format="%(asctime)s [%(levelname)s] %(message)s")
logger = logging.getLogger("tsetmc_client")

class TSETMCClient:
    def __init__(self, min_interval_seconds: float = 0.8, max_retries: int = 3, timeout: float = 10.0):
        self.min_interval = min_interval_seconds
        self.max_retries = max_retries
        self.timeout = timeout
        self.last_request_time = 0.0
        self.consecutive_errors = 0
        self.session = requests.Session()
        self.session.headers.update({
            "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/128.0.0.0 Safari/537.36",
            "Accept": "application/json, text/plain, */*",
            "Referer": "http://tsetmc.com/",
        })

    def _wait_for_rate_limit(self):
        elapsed = time.time() - self.last_request_time
        if elapsed < self.min_interval:
            time.sleep((self.min_interval - elapsed) + random.uniform(0.05, 0.15))

    def get(self, url: str, params: Optional[Dict[str, Any]] = None) -> Optional[requests.Response]:
        for attempt in range(1, self.max_retries + 1):
            self._wait_for_rate_limit()
            try:
                self.last_request_time = time.time()
                response = self.session.get(url, params=params, timeout=self.timeout)
                if response.status_code == 200:
                    self.consecutive_errors = 0
                    return response
                if response.status_code >= 500 or response.status_code == 429:
                    self.consecutive_errors += 1
                    time.sleep((2 ** attempt) + random.uniform(0.5, 1.0))
                else:
                    return response
            except Exception:
                self.consecutive_errors += 1
                time.sleep((2 ** attempt) + random.uniform(0.5, 1.0))
        return None
