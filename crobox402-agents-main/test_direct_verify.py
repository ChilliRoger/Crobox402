"""
Direct test of session_manager signature verification
"""
import sys
sys.path.insert(0, "backend")

from backend.session_manager import SessionManager
from eth_account import Account
from eth_account.messages import encode_defunct

# Test data
WALLET_ADDRESS = "0x8c2bc407Eb20D9F81BFfa633551FdbfdE2B0A0be"
PRIVATE_KEY = "0x0ed04b520ee7f6310229c0b23a1e68fdf873117768f4c14d438acf59ac86e26d"
MESSAGE = "Sign in to Crobox402"

# Create signature
account = Account.from_key(PRIVATE_KEY)
message_encoded = encode_defunct(text=MESSAGE)
signed_message = account.sign_message(message_encoded)
signature = signed_message.signature.hex()
if not signature.startswith('0x'):
    signature = '0x' + signature

print(f"Testing signature verification")
print(f"Address: {WALLET_ADDRESS}")
print(f"Message: {MESSAGE}")
print(f"Signature: {signature}")
print()

# Test with SessionManager
manager = SessionManager()

result = manager.verify_signature(
    address=WALLET_ADDRESS,
    message=MESSAGE,
    signature=signature
)

print(f"\nResult: {result}")

if result:
    print("✅ Verification PASSED")
else:
    print("❌ Verification FAILED")
