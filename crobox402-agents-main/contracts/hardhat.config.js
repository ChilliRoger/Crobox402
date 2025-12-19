require("@nomicfoundation/hardhat-toolbox");
require("dotenv").config({ path: "../.env" });

/** @type import('hardhat/config').HardhatUserConfig */
module.exports = {
  solidity: {
    version: "0.8.20",
    settings: {
      optimizer: {
        enabled: true,
        runs: 200
      }
    }
  },
  networks: {
    // Cronos Testnet
    cronosTestnet: {
      url: process.env.CRONOS_RPC_URL || "https://evm-t3.cronos.org",
      chainId: 338,
      accounts: process.env.CRONOS_PRIVATE_KEY ? [process.env.CRONOS_PRIVATE_KEY] : [],
      gasPrice: 5000000000000, // 5000 gwei
      gas: 10000000
    },
    // Cronos Mainnet
    cronosMainnet: {
      url: "https://evm.cronos.org",
      chainId: 25,
      accounts: process.env.PRIVATE_KEY ? [process.env.PRIVATE_KEY] : [],
      gasPrice: 5000000000000,
      gas: 10000000
    },
    // Local development
    hardhat: {
      chainId: 31337
    }
  },
  paths: {
    sources: "./contracts",
    tests: "./test",
    cache: "./cache",
    artifacts: "./artifacts"
  },
  mocha: {
    timeout: 40000
  },
  etherscan: {
    // Cronos Explorer API (for contract verification)
    apiKey: {
      cronosTestnet: process.env.CRONOSCAN_API_KEY || "",
      cronosMainnet: process.env.CRONOSCAN_API_KEY || ""
    },
    customChains: [
      {
        network: "cronosTestnet",
        chainId: 338,
        urls: {
          apiURL: "https://explorer-api.cronos.org/testnet/api",
          browserURL: "https://explorer.cronos.org/testnet"
        }
      },
      {
        network: "cronosMainnet",
        chainId: 25,
        urls: {
          apiURL: "https://explorer-api.cronos.org/mainnet/api",
          browserURL: "https://explorer.cronos.org"
        }
      }
    ]
  }
};
