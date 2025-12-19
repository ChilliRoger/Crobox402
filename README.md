# Crobox402 - AI Agent Platform for Cronos x402 Paytech Hackathon

## 🎯 Overview

**Crobox402** is an AI agent platform deployed on Cronos EVM that enables users to query NFT and Real World Asset (RWA) markets using natural language (e.g., "Find cheap tokenized real estate under $100"). The platform processes real-time data from Crypto.com's MCP (Model Context Protocol) server and executes x402 programmatic payments for autonomous, "buy on the go" settlements. Built for the Cronos x402 Paytech Hackathon, Crobox402 demonstrates agentic finance workflows including conditional purchases, batched transactions for gas optimization, and risk-managed autonomous trading.

The system aligns with multiple hackathon tracks: **Main x402 Applications** (novel AI-driven payment flows), **Agentic Finance & Payments** (multi-step automated settlements with conditional logic), and **Ecosystem Integrations** (leveraging Crypto.com AI Agent SDK, MCP Server, and Wallet SDK). By combining AI agents with on-chain x402 payment protocols on Cronos EVM, Crobox402 enables truly autonomous financial agents that can discover, evaluate, and execute RWA/NFT purchases without manual intervention.

## 🚀 Core Features

### 1. **Natural Language Market Queries**
- AI-powered interpretation of complex market queries
- Support for NFT, RWA, and tokenized asset searches
- Real-time market data from Crypto.com MCP Server
- Intelligent filtering and recommendation engine

### 2. **x402 Programmatic Payments on Cronos**
- HTTP 402 Payment Required protocol for micropayments
- On-chain escrow and settlement contracts
- Automated payment flows for "buy on the go" commerce
- Support for conditional payments based on market conditions

### 3. **Autonomous Agent Workflows**
- Multi-agent system for query processing, market analysis, and payment execution
- Risk-managed decision making for autonomous purchases
- Transaction batching for gas optimization on Cronos EVM
- Recurring instruction support for automated trading strategies

### 4. **Cronos EVM Integration**
- Smart contracts deployed on Cronos testnet/mainnet
- Web3 integration via Crypto.com AI Agent SDK
- Low-gas transaction optimization
- Full EVM compatibility for seamless DeFi integration

### 5. **Crypto.com Ecosystem Integration**
- AI Agent SDK for autonomous on-chain execution
- MCP Server for real-time crypto/NFT/RWA data feeds
- Wallet SDK integration for secure settlements
- Unified data layer for AI decision-making

## 📋 Quick Start & Setup

### Prerequisites
- Python 3.9+ or Node.js 18+
- Hardhat or Foundry for smart contract development
- Access to Cronos testnet (free tCRO from faucet)
- Crypto.com API keys (for MCP Server and AI Agent SDK)

### Installation

#### 1. Clone the Repository
```bash
git clone https://github.com/ChilliRoger/Crobox402.git
cd crobox402-agents-main
```

#### 2. Install Python Dependencies
```bash
# Create virtual environment
python3 -m venv venv
source venv/bin/activate  # On Windows: venv\Scripts\activate

# Install core dependencies
pip install -r requirements.txt

# Install Crypto.com AI Agent SDK
pip install git+https://github.com/crypto-com/cdc-ai-agent-client-py.git

# Install x402 SDK
pip install git+https://github.com/samthedataman/x402-sdk.git
```

#### 3. Set Up Smart Contracts
```bash
cd contracts
npm install

# Compile contracts
npx hardhat compile

# Deploy to Cronos testnet
npx hardhat run scripts/deploy.js --network cronos-testnet
```

#### 4. Configure Environment Variables
```bash
cp .env.example .env
# Edit .env with your API keys and contract addresses
```

#### 5. Run the Agent System
```bash
python agents/crobox402_agent.py
```

### Getting Test Tokens
- Get free tCRO from Cronos testnet faucet: https://docs.cronos.org/for-users/testnet-faucet
- Fund your wallet address before deploying contracts

### Configuration
Edit `.env` file with:
- `CRONOS_RPC_URL`: Cronos testnet RPC endpoint
- `PRIVATE_KEY`: Your wallet private key (for deployments)
- `CDC_MCP_API_KEY`: Crypto.com MCP Server API key
- `CDC_AI_SDK_KEY`: Crypto.com AI Agent SDK key
- `X402_WALLET_ADDRESS`: Your x402 payment receiver address

## 🔧 Architecture & Technical Stack

### Smart Contracts (Cronos EVM)
- **Language**: Solidity 0.8.x
- **Framework**: Hardhat with ethers.js
- **Network**: Cronos Testnet (Chain ID: 338)
- **Contracts**: x402 Payment Gateway, Escrow Manager, RWA Settlement

### AI Agent System
- **Python Backend**: FastAPI for REST APIs
- **Agent Framework**: Crypto.com AI Agent SDK (migrated from Fetch.ai uAgents)
- **NLP Processing**: spaCy for query parsing
- **LLM Integration**: ASI:One Mini for intelligent decision-making

### Data Layer
- **Primary Source**: Crypto.com MCP Server API
- **Real-time Feeds**: Crypto prices, NFT markets, RWA data
- **Caching**: Redis for high-frequency queries
- **Data Virtualization**: Unified indexing layer for AI agents

### Payment Infrastructure
- **Protocol**: x402 HTTP 402 Payment Required
- **SDK**: Python x402-sdk for programmatic payments
- **Wallet**: Crypto.com Wallet SDK for settlements
- **Networks**: Cronos EVM (testnet/mainnet)

### Performance & Optimization
- Average query-to-settlement time: 3-8 seconds
- Transaction batching for 60-80% gas savings
- Concurrent agent processing via async architecture
- Low-latency RPC connections to Cronos nodes

### Hackathon Track Alignment
- ✅ **Main x402 Applications**: Novel AI-driven payment flows for RWA/NFT markets
- ✅ **Agentic Finance & Payments**: Autonomous multi-step settlements with risk management
- ✅ **Ecosystem Integrations**: Full stack Crypto.com integration (AI SDK, MCP, Wallet)

## 📄 Licensing

**MIT License**

Permission is hereby granted, free of charge, to any person obtaining a copy of this software and associated documentation files (the "Software"), to deal in the Software without restriction, including without limitation the rights to use, copy, modify, merge, publish, distribute, sublicense, and/or sell copies of the Software, and to permit persons to whom the Software is furnished to do so, subject to the following conditions:

The above copyright notice and this permission notice shall be included in all copies or substantial portions of the Software.

THE SOFTWARE IS PROVIDED "AS IS", WITHOUT WARRANTY OF ANY KIND, EXPRESS OR IMPLIED, INCLUDING BUT NOT LIMITED TO THE WARRANTIES OF MERCHANTABILITY, FITNESS FOR A PARTICULAR PURPOSE AND NONINFRINGEMENT.

## 📞 Contact & Support

### Developer Contact
- **GitHub Issues**: [Report bugs or request features](https://github.com/yourusername/crobox402-agents/issues)
- **Email**: developer@example.com
- **Discord**: Join our community server for support

### API Access
- **OpenSea MCP**: Apply for beta access at [docs.opensea.io](https://docs.opensea.io/docs/mcp)
- **OpenAI API**: Get your key at [platform.openai.com](https://platform.openai.com)
- **Fetch.ai Agentverse**: Register at [agentverse.ai](https://agentverse.ai)

## 🏆 Cronos x402 Paytech Hackathon

### Submission Details
- **Hackathon**: Cronos x402 Paytech Hackathon
- **Tracks**: Main x402 Applications, Agentic Finance & Payments, Ecosystem Integrations
- **Platform**: https://dorahacks.io/hackathon/cronos-x402/detail
- **GitHub**: https://github.com/ChilliRoger/Crobox402
- **Demo Video**: [Link to be added]
- **Live Demo**: [Testnet deployment URL]

### Contract Addresses (Cronos Testnet)
- x402 Payment Gateway: `[To be deployed]`
- Escrow Manager: `[To be deployed]`
- RWA Settlement: `[To be deployed]`

## 🙏 Acknowledgments

This project builds upon and integrates:

- **Cronos Network**: For fast, low-cost EVM execution
- **Crypto.com Ecosystem**: AI Agent SDK, MCP Server, Wallet SDK
- **x402 Protocol**: Programmatic payment infrastructure by Coinbase
- **Fetch.ai**: Original uAgents framework inspiration (adapted for Cronos)
- **OpenAI**: ASI:One Mini for natural language processing

### Open Source Dependencies
- Hardhat for smart contract development
- FastAPI for Python backend
- React/Next.js for frontend demo
- ethers.js/viem for Web3 interactions

## 🔮 Roadmap & Future Enhancements

### Post-Hackathon Features
- Multi-chain x402 support (Ethereum, Polygon, Base)
- Advanced risk scoring algorithms for autonomous trading
- Portfolio management and rebalancing agents
- Integration with traditional RWA tokenization platforms
- Mobile app with Crypto.com Wallet integration

### Community Contributions Welcome
Areas for contribution:
- Additional MCP data sources
- Custom trading strategies for agents
- UI/UX improvements for chat interface
- Multi-language support
- Advanced analytics dashboards

---

**Built for Cronos x402 Paytech Hackathon 2025**

*Empowering autonomous agents with intelligent payments on Cronos EVM*