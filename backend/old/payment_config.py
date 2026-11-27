"""
Payment Configuration Module
Centralizes all payment provider configurations and settings
"""
import os
from typing import Dict, Any
from dotenv import load_dotenv

load_dotenv()


class PaymentConfig:
    """Centralized payment configuration"""
    
    # ===== MonCash Configuration =====
    MONCASH_CLIENT_ID = os.getenv("MONCASH_CLIENT_ID", "")
    MONCASH_CLIENT_SECRET = os.getenv("MONCASH_CLIENT_SECRET", "")
    MONCASH_MODE = os.getenv("MONCASH_MODE", "sandbox")  # sandbox or production
    
    MONCASH_SANDBOX_URL = "https://sandbox.moncashbutton.digicelgroup.com/Api"
    MONCASH_PRODUCTION_URL = "https://moncashbutton.digicelgroup.com/Api"
    
    @property
    def MONCASH_BASE_URL(self) -> str:
        return self.MONCASH_PRODUCTION_URL if self.MONCASH_MODE == "production" else self.MONCASH_SANDBOX_URL
    
    # ===== Unicarte Configuration =====
    UNICARTE_API_KEY = os.getenv("UNICARTE_API_KEY", "")
    UNICARTE_MERCHANT_ID = os.getenv("UNICARTE_MERCHANT_ID", "")
    UNICARTE_MODE = os.getenv("UNICARTE_MODE", "test")  # test or live
    
    UNICARTE_TEST_URL = "https://test-api.unicarte.com/v1"
    UNICARTE_LIVE_URL = "https://api.unicarte.com/v1"
    
    @property
    def UNICARTE_BASE_URL(self) -> str:
        return self.UNICARTE_LIVE_URL if self.UNICARTE_MODE == "live" else self.UNICARTE_TEST_URL
    
    # ===== CoinGate Configuration =====
    COINGATE_API_KEY = os.getenv("COINGATE_API_KEY", "")
    COINGATE_MODE = os.getenv("COINGATE_MODE", "sandbox")  # sandbox or live
    
    COINGATE_SANDBOX_URL = "https://api-sandbox.coingate.com/v2"
    COINGATE_LIVE_URL = "https://api.coingate.com/v2"
    
    @property
    def COINGATE_BASE_URL(self) -> str:
        return self.COINGATE_LIVE_URL if self.COINGATE_MODE == "live" else self.COINGATE_SANDBOX_URL
    
    # ===== General Settings =====
    PAYMENT_TIMEOUT_SECONDS = int(os.getenv("PAYMENT_TIMEOUT_SECONDS", "1800"))  # 30 minutes
    MAX_RETRY_ATTEMPTS = int(os.getenv("MAX_RETRY_ATTEMPTS", "3"))
    RETRY_DELAY_SECONDS = int(os.getenv("RETRY_DELAY_SECONDS", "5"))
    
    # Webhook URLs (will be set dynamically or via env)
    WEBHOOK_BASE_URL = os.getenv("WEBHOOK_BASE_URL", "http://localhost:8001")
    
    @property
    def MONCASH_WEBHOOK_URL(self) -> str:
        return f"{self.WEBHOOK_BASE_URL}/api/payments/webhook/moncash"
    
    @property
    def UNICARTE_WEBHOOK_URL(self) -> str:
        return f"{self.WEBHOOK_BASE_URL}/api/payments/webhook/unicarte"
    
    @property
    def COINGATE_WEBHOOK_URL(self) -> str:
        return f"{self.WEBHOOK_BASE_URL}/api/payments/webhook/coingate"
    
    # Currency conversion (HTG to USD for crypto)
    HTG_TO_USD_RATE = float(os.getenv("HTG_TO_USD_RATE", "0.0076"))  # Approximate rate
    
    def validate_config(self) -> Dict[str, Any]:
        """Validate that all required configuration is present"""
        errors = []
        warnings = []
        
        # Check MonCash
        if not self.MONCASH_CLIENT_ID:
            warnings.append("MONCASH_CLIENT_ID not set")
        if not self.MONCASH_CLIENT_SECRET:
            warnings.append("MONCASH_CLIENT_SECRET not set")
        
        # Check Unicarte
        if not self.UNICARTE_API_KEY:
            warnings.append("UNICARTE_API_KEY not set")
        if not self.UNICARTE_MERCHANT_ID:
            warnings.append("UNICARTE_MERCHANT_ID not set")
        
        # Check CoinGate
        if not self.COINGATE_API_KEY:
            warnings.append("COINGATE_API_KEY not set")
        
        return {
            "valid": len(errors) == 0,
            "errors": errors,
            "warnings": warnings,
            "moncash_configured": bool(self.MONCASH_CLIENT_ID and self.MONCASH_CLIENT_SECRET),
            "unicarte_configured": bool(self.UNICARTE_API_KEY and self.UNICARTE_MERCHANT_ID),
            "coingate_configured": bool(self.COINGATE_API_KEY),
        }


# Global instance
payment_config = PaymentConfig()
