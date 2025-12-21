# Crobox402 Frontend

React-based frontend for the Crobox402 Agentic Finance Platform with MetaMask-only wallet integration.

## Features

- **MetaMask-Only Authentication**: Simple, secure wallet connection
- **No Session Persistence**: Reconnect each visit for maximum security
- **Automatic Chain Switching**: Seamlessly switch to Cronos Testnet (Chain ID 338)
- **AI Chat Interface**: Natural language commands for NFT/RWA trading
- **Real-Time Price Display**: 100% dynamic market data
- **On-Chain Verification**: All transactions verified on Cronos Testnet

## Prerequisites

- Node.js v18.0.0 or higher
- MetaMask browser extension installed
- Test CRO from [Cronos Testnet Faucet](https://docs.cronos.org/for-users/testnet-faucet)

## Installation

1. **Install dependencies**
   ```bash
   npm install
   ```

2. **Configure environment variables**
   
   The `.env` file is already configured for local development:
   ```env
   VITE_API_BASE_URL=http://localhost:8403
   VITE_CHAIN_ID=338
   VITE_CHAIN_NAME=Cronos Testnet
   VITE_RPC_URL=https://evm-t3.cronos.org
   VITE_BLOCK_EXPLORER_URL=https://testnet.cronoscan.com
   ```

3. **Start development server**
   ```bash
   npm run dev
   ```

   The app will run on `http://localhost:8003` (or next available port)

## Usage

### Connecting Wallet

1. Open the app in your browser
2. Click "Connect MetaMask" button
3. Approve the connection in MetaMask popup
4. If on wrong network, approve chain switch to Cronos Testnet
5. Sign the authentication message (no gas fee)
6. Start chatting with the AI agent!

### Chat Commands

Once authenticated, try these commands:

```
"Show me NFTs under $5000"
"What's the floor price of BAYC?"
"Alert me when CRO drops below $0.10"
"Buy me a Lazy Ape NFT #123"
```

## Project Structure

```
frontend/
├── public/
│   └── index.html          # HTML entry point
├── src/
│   ├── components/
│   │   ├── ChatInterface.jsx    # AI chat UI
│   │   └── Dashboard.jsx        # Payment dashboard
│   ├── App.jsx             # Main app component
│   ├── main.jsx            # React entry point
│   ├── config.js           # Centralized configuration
│   └── index.css           # Global styles
├── .env                    # Environment variables
├── package.json            # Dependencies
├── vite.config.js          # Vite configuration
└── README.md              # This file
```

## Technology Stack

- **React 18.3.1** - UI library
- **Vite 5.0.0** - Build tool
- **wagmi 2.5.0** - React hooks for Ethereum
- **viem 2.7.0** - TypeScript Ethereum library
- **@tanstack/react-query 5.17.0** - Data fetching

## Security Features

- **No localStorage Persistence**: Authentication tokens are NOT stored persistently
- **Per-Visit Authentication**: Users must sign message on every visit
- **MetaMask Signature Verification**: Backend verifies signed messages
- **No Gas Fees for Auth**: Message signing is free (off-chain)
- **Testnet Only**: All operations on Cronos Testnet (no mainnet risk)

## Building for Production

```bash
npm run build
```

Built files will be in the `dist/` directory.

## Troubleshooting

### MetaMask Not Detected

1. Install MetaMask: https://metamask.io/download/
2. Refresh the page
3. Click "Connect MetaMask" again

### Wrong Network

1. The app will automatically prompt you to switch
2. Click "Switch Network" in MetaMask popup
3. Approve the switch to Cronos Testnet

### Authentication Failed

1. Make sure backend is running on port 8403
2. Check browser console for errors
3. Try disconnecting and reconnecting wallet

### Need Test CRO?

Get free testnet tokens:
- Faucet: https://docs.cronos.org/for-users/testnet-faucet
- Paste your wallet address
- Receive 100 tCRO (usually within 1 minute)

## Development

Run in development mode with hot reload:
```bash
npm run dev
```

The app will automatically reload when you save changes.

## License

MIT License - see root LICENSE file
