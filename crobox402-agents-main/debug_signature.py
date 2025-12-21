"""
Debug signature verification
"""

from eth_account import Account
from eth_account.messages import encode_defunct

PRIVATE_KEY = "0x0ed04b520ee7f6310229c0b23a1e68fdf873117768f4c14d438acf59ac86e26d"
account = Account.from_key(PRIVATE_KEY)

message = "Sign in to Crobox402"

print("Testing signature creation and verification...")
print(f"Address: {account.address}")
print(f"Message: '{message}'")

# Sign
message_encoded = encode_defunct(text=message)
signed_message = account.sign_message(message_encoded)
signature = signed_message.signature.hex()

if not signature.startswith('0x'):
    signature = '0x' + signature

print(f"Signature: {signature}")

# Verify
try:
    recovered = Account.recover_message(message_encoded, signature=signature)
    print(f"Recovered: {recovered}")
    print(f"Match: {recovered.lower() == account.address.lower()}")
except Exception as e:
    print(f"Error: {e}")
