# Crobox402 Contracts

Smart contracts for x402 payment gateway on Cronos EVM.

## Contracts

### PaymentGateway.sol
Main payment escrow contract with:
- Payment intent creation
- Escrow management
- Automated settlement
- Platform fee collection
- Refund mechanism

### BatchPaymentProcessor.sol
Gas-optimized batch payment processing:
- Multiple asset purchases in one transaction
- ~70% gas savings vs individual transactions
- Bulk settlement support

## Setup

### Install Dependencies

```bash
cd contracts
npm install
```

### Configure Environment

Create `.env` file in project root:

```env
PRIVATE_KEY=your_private_key_here
CRONOS_RPC_URL=https://evm-t3.cronos.org
CRONOSCAN_API_KEY=your_api_key_here
```

### Compile Contracts

```bash
npm run compile
```

## Deployment

### Cronos Testnet

1. Get test CRO from faucet: https://cronos.org/faucet

2. Deploy contracts:
```bash
npm run deploy:testnet
```

3. Save the deployed contract addresses to `.env`:
```env
PAYMENT_GATEWAY_ADDRESS=0x...
BATCH_PROCESSOR_ADDRESS=0x...
```

### Cronos Mainnet

```bash
npm run deploy:mainnet
```

## Testing

### Local Hardhat Network

```bash
npx hardhat test
```

### Testnet Interaction

```bash
npx hardhat run scripts/test-interaction.js --network cronosTestnet
```

## Contract Verification

Verify on Cronos Explorer:

```bash
npx hardhat verify --network cronosTestnet <CONTRACT_ADDRESS> <CONSTRUCTOR_ARGS>
```

Example:
```bash
npx hardhat verify --network cronosTestnet 0x1234... 250
```

## Gas Optimization

- PaymentGateway: ~150,000 gas per payment
- BatchPaymentProcessor: ~200,000 gas for 5 items (~40,000 per item)
- Savings: ~70% when batching 5+ items

## Security Features

- Reentrancy protection
- Access control (owner/buyer/seller)
- Expiration mechanism
- Refund capability
- Emergency withdrawal (owner only)

## Network Details

### Cronos Testnet
- Chain ID: 338
- RPC: https://evm-t3.cronos.org
- Explorer: https://explorer.cronos.org/testnet
- Faucet: https://cronos.org/faucet

### Cronos Mainnet
- Chain ID: 25
- RPC: https://evm.cronos.org
- Explorer: https://explorer.cronos.org

## Integration

See `/backend/cronos_verifier.py` for Python integration with web3.py
