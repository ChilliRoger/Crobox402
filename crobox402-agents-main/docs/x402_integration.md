# x402 Protocol Integration Guide

## Overview

Crobox402 uses the **x402 HTTP 402 Payment Required protocol** to enable seamless "buy on the go" payments on Cronos EVM. This guide explains how the x402 integration works and how to test it.

## What is x402?

x402 is a protocol that extends HTTP with a **402 Payment Required** status code for micropayments and programmatic settlements. When a client requests a resource that requires payment:

1. Server responds with **HTTP 402 Payment Required**
2. Response includes payment details (amount, address, network)
3. Client sends payment on-chain (Cronos blockchain)
4. Client submits transaction proof to server
5. Server verifies payment on-chain
6. Server grants access to the resource

## Architecture

```
┌──────────────┐         ┌──────────────┐         ┌──────────────┐
│              │  GET    │              │ Payment │              │
│   AI Agent   ├────────►│ x402 Server  ├────────►│   Cronos     │
│   (Client)   │ 402 ◄───┤  (FastAPI)   │ Verify  │  Blockchain  │
│              │         │              │◄────────┤              │
└──────────────┘         └──────────────┘         └──────────────┘
                                │
                                │ Integrates
                                ▼
                    ┌──────────────────────┐
                    │ Payment Intent Agent │
                    │ Cronos Verifier      │
                    │ Market Data Agent    │
                    └──────────────────────┘
```

## Components

### 1. x402 Server (`backend/x402_server.py`)

FastAPI server that implements HTTP 402 payment flows:

- **`POST /payment/create`** - Create payment intent, returns 402 with payment details
- **`POST /payment/batch`** - Create batch payment (gas optimized)
- **`POST /payment/verify/{payment_id}`** - Verify payment proof on-chain
- **`GET /payment/status/{payment_id}`** - Check payment status
- **`GET /health`** - Health check
- **`GET /config`** - Get Cronos configuration

### 2. Cronos Payment Verifier (`backend/cronos_verifier.py`)

On-chain payment verification using web3.py:

- Verifies native CRO transfers
- Verifies USDC ERC20 transfers
- Checks transaction confirmations
- Validates amount, recipient, and sender
- Returns detailed verification results

### 3. Payment Intent Agent (`agents/payment_intent_agent.py`)

Creates structured payment intents:

- Generates unique payment IDs
- Sets expiration times
- Supports single and batch purchases
- Prepares x402 protocol payloads

## Payment Flow Example

### Single Asset Purchase

```python
# 1. Client requests asset
response = POST /payment/create
{
    "asset_id": "rwa_12345",
    "asset_name": "Tokenized Real Estate NYC",
    "price": 50.0,
    "chain": "CRONOS"
}

# 2. Server returns 402 Payment Required
HTTP 402 Payment Required
{
    "payment_id": "abc123",
    "payment_details": {
        "amount": 50.0,
        "pay_to": "0x742d35Cc6634C0532925a3b844Bc9e7595f0bEb",
        "network": "cronos-testnet",
        "chain_id": 338,
        "expires_in_seconds": 900
    },
    "instructions": [...]
}

# 3. Client sends CRO on-chain
tx_hash = send_transaction(
    to="0x742d35Cc6634C0532925a3b844Bc9e7595f0bEb",
    value=50.0,
    network="cronos-testnet"
)

# 4. Client submits proof
response = POST /payment/verify/abc123
{
    "payment_id": "abc123",
    "tx_hash": "0xabcdef...",
    "from_address": "0x1234...",
    "amount": 50.0
}

# 5. Server verifies and responds
HTTP 200 OK
{
    "status": "paid",
    "verified": true,
    "tx_hash": "0xabcdef...",
    "explorer_url": "https://explorer.cronos.org/testnet/tx/0xabcdef..."
}
```

### Batch Purchase (Gas Optimized)

```python
# Request batch payment
response = POST /payment/batch
{
    "assets": [
        {"asset_id": "nft_001", "asset_name": "NFT #1", "price": 25.0},
        {"asset_id": "nft_002", "asset_name": "NFT #2", "price": 30.0},
        {"asset_id": "nft_003", "asset_name": "NFT #3", "price": 15.0}
    ],
    "buyer_address": "0x1234..."
}

# Returns 402 with total amount and ~70% gas savings
{
    "batch_size": 3,
    "total_amount": 70.0,
    "gas_savings": "~70% vs individual transactions"
}
```

## Running the x402 Server

### 1. Install Dependencies

```bash
# Core dependencies
pip install loguru fastapi uvicorn httpx pydantic

# For on-chain verification (Step 4)
pip install web3
```

### 2. Configure Environment

```bash
cp .env.example .env

# Edit .env:
X402_WALLET_ADDRESS=0x742d35Cc6634C0532925a3b844Bc9e7595f0bEb
X402_NETWORK=cronos-testnet
X402_PORT=8402
CRONOS_RPC_URL=https://evm-t3.cronos.org
CRONOS_CHAIN_ID=338
```

### 3. Start Server

```bash
# Terminal 1: Start x402 server
python backend/x402_server.py

# Output:
# ============================================================
# Crobox402 x402 Payment Server
# ============================================================
# Network: cronos-testnet
# Chain ID: 338
# RPC: https://evm-t3.cronos.org
# Wallet: 0x742d35Cc6634C0532925a3b844Bc9e7595f0bEb
# Port: 8402
# ============================================================
```

### 4. Test Payment Flow

```bash
# Terminal 2: Run example
python examples/x402_flow.py
```

## Testing the Integration

The `examples/x402_flow.py` script demonstrates two scenarios:

**Scenario 1: Single Asset Purchase**
- Creates payment intent
- Simulates on-chain payment
- Submits proof
- Verifies payment

**Scenario 2: Batch Purchase**
- Creates batch intent for 3 assets
- Shows gas savings
- Processes batch payment

## Mock Mode vs Production

### Current (Step 3): Mock Mode

```python
# Payment verification is simulated
MOCK_MODE=true  # In .env

# Verifier returns mock success without blockchain calls
{
    "verified": true,
    "mock": true,
    "warning": "This is a MOCK verification"
}
```

### Step 4: Production Mode

```python
# Real on-chain verification with web3.py
MOCK_MODE=false

# Install web3
pip install web3

# Verifier makes RPC calls to Cronos
verifier = CronosPaymentVerifier(
    rpc_url="https://evm-t3.cronos.org",
    chain_id=338
)

result = verifier.verify_transaction(
    tx_hash="0xabc...",
    expected_recipient="0x742d...",
    expected_amount=50.0
)
# Returns real on-chain verification
```

## Cronos Testnet Configuration

```python
CRONOS_TESTNET = {
    "network": "cronos-testnet",
    "chain_id": 338,
    "rpc_url": "https://evm-t3.cronos.org",
    "explorer": "https://explorer.cronos.org/testnet",
    "currency": "TCRO",
    "faucet": "https://cronos.org/faucet"
}
```

## API Reference

### Health Check

```http
GET /health

Response 200 OK:
{
    "status": "healthy",
    "network": "cronos-testnet",
    "chain_id": 338,
    "wallet": "0x742d...bEb"
}
```

### Get Configuration

```http
GET /config

Response 200 OK:
{
    "network": {...},
    "payment_wallet": "0x742d35Cc6634C0532925a3b844Bc9e7595f0bEb",
    "supported_currencies": ["TCRO", "USDC"]
}
```

### Create Payment Intent

```http
POST /payment/create
Content-Type: application/json

{
    "asset_id": "rwa_12345",
    "asset_name": "Tokenized Real Estate NYC",
    "price": 50.0,
    "chain": "CRONOS",
    "buyer_address": "0x1234..." // optional
}

Response 402 Payment Required:
{
    "payment_id": "abc123",
    "asset": {...},
    "payment_details": {...},
    "x402": {...},
    "verification_url": "/payment/verify/abc123",
    "instructions": [...]
}

Headers:
X-Payment-Required: true
X-Payment-ID: abc123
X-Payment-Network: cronos-testnet
X-Payment-Address: 0x742d35Cc6634C0532925a3b844Bc9e7595f0bEb
X-Payment-Amount: 50.0
```

### Verify Payment

```http
POST /payment/verify/{payment_id}
Content-Type: application/json

{
    "payment_id": "abc123",
    "tx_hash": "0xabcdef...",
    "from_address": "0x1234...",
    "amount": 50.0
}

Response 200 OK:
{
    "status": "paid",
    "payment_id": "abc123",
    "verified": true,
    "tx_hash": "0xabcdef...",
    "amount": 50.0,
    "explorer_url": "https://explorer.cronos.org/testnet/tx/0xabcdef..."
}
```

### Check Payment Status

```http
GET /payment/status/{payment_id}

Response 200 OK (pending):
{
    "status": "pending",
    "payment_id": "abc123",
    "amount": 50.0,
    "expires_in": 850
}

Response 200 OK (completed):
{
    "status": "completed",
    "payment": {...}
}
```

## Integration with AI Agents

The x402 server integrates with Step 2 agents:

```python
from query_parser_agent import QueryParserAgent
from market_data_agent import MarketDataAgent
from payment_intent_agent import PaymentIntentAgent

# 1. Parse user query
query = "Buy cheap tokenized real estate under $100"
parsed = query_parser.parse(query)

# 2. Search market data
assets = market_data_agent.search(
    asset_type=parsed.asset_type,
    filters=parsed.filters
)

# 3. Create payment intent
intent = payment_agent.create_intent(
    asset_id=assets[0].id,
    asset_name=assets[0].name,
    amount=assets[0].price
)

# 4. Return 402 Payment Required
return HTTP_402(
    payment_id=intent.payment_id,
    payment_details={...}
)
```

## Next Steps (Step 4)

1. **Install web3.py**: `pip install web3`
2. **Deploy smart contracts** to Cronos testnet
3. **Enable real on-chain verification**
4. **Test with actual TCRO transactions**
5. **Add USDC payment support**

## Security Considerations

- **Never commit private keys** to version control
- Use environment variables for sensitive data
- Validate all transaction parameters before verification
- Implement rate limiting on payment endpoints
- Set appropriate payment expiration times
- Use HTTPS in production
- Validate CORS origins

## Troubleshooting

### Server won't start
```bash
# Check if port is in use
netstat -an | findstr :8402

# Use different port
X402_PORT=8403 python backend/x402_server.py
```

### Payment verification fails
```bash
# Check web3 connection
python -c "from web3 import Web3; w3 = Web3(Web3.HTTPProvider('https://evm-t3.cronos.org')); print(w3.is_connected())"

# Check logs
tail -f logs/x402_server.log
```

### Mock mode is active
```bash
# Install web3.py for real verification
pip install web3

# Update .env
MOCK_MODE=false
```

## Resources

- [x402 Protocol Specification](https://x402.org)
- [Cronos Developer Docs](https://docs.cronos.org)
- [Cronos Testnet Faucet](https://cronos.org/faucet)
- [Cronos Block Explorer](https://explorer.cronos.org/testnet)
- [FastAPI Documentation](https://fastapi.tiangolo.com)
- [web3.py Documentation](https://web3py.readthedocs.io)
