# Crobox402 Project Structure

## Directory Overview

```
crobox402-agents-main/
├── agents/                          # AI Agent System (Python)
│   ├── crobox402_agent.py          # Main orchestrator agent
│   ├── query_parser_agent.py       # NLP query parsing
│   ├── market_data_agent.py        # MCP data fetching
│   ├── payment_agent.py            # x402 payment execution
│   ├── risk_manager_agent.py       # Risk assessment & validation
│   ├── agent_wallet.py             # Wallet management
│   └── data_layer.py               # Unified data virtualization
│
├── contracts/                       # Solidity Smart Contracts
│   ├── X402PaymentGateway.sol      # Main x402 payment contract
│   ├── EscrowManager.sol           # Escrow for conditional payments
│   ├── RWASettlement.sol           # RWA token settlement logic
│   ├── BatchProcessor.sol          # Transaction batching for gas optimization
│   └── scripts/
│       ├── deploy.js               # Hardhat deployment script
│       └── interact.js             # Contract interaction examples
│
├── backend/                         # FastAPI Backend Services
│   ├── api.py                      # Main API routes
│   ├── mcp_client.py               # Crypto.com MCP integration
│   ├── logger.py                   # Logging & observability
│   └── config.py                   # Configuration management
│
├── frontend/                        # React Demo UI
│   ├── src/
│   │   ├── App.js                  # Main application
│   │   ├── ChatInterface.js        # Query input interface
│   │   ├── TransactionView.js      # x402 transaction display
│   │   └── utils/
│   │       └── cronos.js           # Cronos RPC utilities
│   └── public/
│
├── examples/                        # Usage Examples & Demos
│   ├── basic_flow.py               # Simple query → payment flow
│   ├── batch_purchases.py          # Batched transaction example
│   ├── conditional_buy.py          # Risk-managed purchase
│   └── recurring_agent.py          # Autonomous recurring trades
│
├── docs/                            # Documentation
│   ├── architecture.md             # System architecture
│   ├── x402_guide.md              # x402 integration details
│   ├── deployment.md              # Deployment instructions
│   ├── api_reference.md           # API documentation
│   └── hackathon_alignment.md     # Track alignment details
│
├── tests/                           # Test Suite
│   ├── test_agents.py              # Agent unit tests
│   ├── test_contracts.sol          # Solidity tests
│   └── test_integration.py         # End-to-end tests
│
├── .env.example                     # Environment variable template
├── .gitignore                       # Git ignore rules
├── README.md                        # Main documentation
├── requirements.txt                 # Original Python dependencies
├── requirements-cronos.txt          # Cronos-specific dependencies
├── hardhat.config.js                # Hardhat configuration
└── package.json                     # Node.js dependencies
```

## Key Components

### Agent System (`/agents`)
- **Query Parser**: Uses spaCy NLP to interpret natural language queries
- **Market Data Agent**: Fetches real-time data from Crypto.com MCP Server
- **Payment Agent**: Executes x402 payment flows on Cronos
- **Risk Manager**: Validates transactions before execution
- **Data Layer**: Unified indexing for AI decision-making

### Smart Contracts (`/contracts`)
- **X402PaymentGateway**: Core x402 protocol implementation
- **EscrowManager**: Conditional payment escrow logic
- **RWASettlement**: Handles RWA token transfers post-payment
- **BatchProcessor**: Batches multiple txns for gas savings

### Backend Services (`/backend`)
- **FastAPI REST API**: Provides HTTP endpoints for frontend
- **MCP Client**: Integrates Crypto.com MCP Server
- **Logger**: Tracks agent decisions and transactions

### Frontend (`/frontend`)
- **React Chat Interface**: User query input
- **Transaction Dashboard**: Display x402 payment status
- **Web3 Integration**: Connect to Cronos via viem/ethers.js

### Examples (`/examples`)
- Demonstrate core use cases for hackathon judges
- Ready-to-run scripts for testing on Cronos testnet

### Documentation (`/docs`)
- Comprehensive guides for setup, deployment, and usage
- Architecture diagrams and API references

## Technology Stack

- **Blockchain**: Cronos EVM (Testnet Chain ID: 338)
- **Smart Contracts**: Solidity 0.8.x with Hardhat
- **AI Agents**: Python 3.9+ with Crypto.com AI Agent SDK
- **Backend**: FastAPI
- **Frontend**: React with Next.js
- **Data Source**: Crypto.com MCP Server
- **Payment Protocol**: x402 (Coinbase)
- **Wallet**: Crypto.com Wallet SDK

## Development Workflow

1. **Local Testing**: Use Hardhat network for contract development
2. **Testnet Deployment**: Deploy to Cronos testnet with free tCRO
3. **Agent Development**: Build and test agents locally with mock data
4. **Integration**: Connect agents to deployed contracts
5. **E2E Testing**: Full flow from query to settlement on testnet
6. **Frontend Demo**: Build React UI for hackathon presentation

## Hackathon Deliverables

- ✅ Functional prototype with AI agents
- ✅ On-chain x402 contracts on Cronos testnet
- ✅ Working demo video (2-5 minutes)
- ✅ GitHub repository with documentation
- ✅ Alignment with 2+ hackathon tracks
