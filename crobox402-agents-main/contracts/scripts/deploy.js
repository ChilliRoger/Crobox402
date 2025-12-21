const hre = require("hardhat");
const fs = require("fs");
const path = require("path");

async function main() {
  console.log("====================================");
  console.log("Crobox402 Contract Deployment");
  console.log("Network:", hre.network.name);
  console.log("====================================\n");

  const [deployer] = await hre.ethers.getSigners();
  console.log("Deploying contracts with account:", deployer.address);

  // Get balance
  const balance = await hre.ethers.provider.getBalance(deployer.address);
  console.log("Account balance:", hre.ethers.formatEther(balance), "CRO\n");

  // Check if we have enough balance
  if (balance < hre.ethers.parseEther("1")) {
    console.warn("⚠️  Warning: Low balance. Get test CRO from https://cronos.org/faucet\n");
  }

  // USDC on Cronos Testnet - using real USDC if available, otherwise zero address
  // Cronos Testnet USDC: 0xb5C6E18e6F163b78C4E3b21e04DF06EFB717d2a8 (if deployed)
  // For now, we'll deploy without USDC and configure it later via setUSDCToken()
  const usdcAddress = process.env.CRONOS_USDC_ADDRESS || "0x0000000000000000000000000000000000000000";
  
  // Backend wallet address for executor role
  const backendWallet = process.env.X402_WALLET_ADDRESS || deployer.address;
  
  // Deploy PaymentGateway with micro-payment support
  console.log("Deploying PaymentGateway with micro-payment support...");
  const platformFee = 250; // 2.5%
  const PaymentGateway = await hre.ethers.getContractFactory("PaymentGateway");
  const paymentGateway = await PaymentGateway.deploy(platformFee, usdcAddress);
  await paymentGateway.waitForDeployment();
  const paymentGatewayAddress = await paymentGateway.getAddress();

  console.log("✅ PaymentGateway deployed to:", paymentGatewayAddress);
  console.log("   Platform fee:", platformFee / 100, "%");
  console.log("   USDC token:", usdcAddress === "0x0000000000000000000000000000000000000000" ? "Not configured (CRO only)" : usdcAddress);
  console.log("   Features: One-time payments + Micro-payments");
  console.log("   Access control: Role-based (Executor, PriceManager)\n");

  // Grant executor role to backend wallet
  if (backendWallet !== deployer.address) {
    console.log("Granting executor role to backend wallet:", backendWallet);
    await paymentGateway.addExecutor(backendWallet);
    console.log("✅ Executor role granted\n");
  } else {
    console.log("ℹ️  Deployer is executor (backend wallet not configured)\n");
  }

  // Deploy BatchPaymentProcessor
  console.log("Deploying BatchPaymentProcessor...");
  const BatchPaymentProcessor = await hre.ethers.getContractFactory("BatchPaymentProcessor");
  const batchProcessor = await BatchPaymentProcessor.deploy();
  await batchProcessor.waitForDeployment();
  const batchProcessorAddress = await batchProcessor.getAddress();

  console.log("✅ BatchPaymentProcessor deployed to:", batchProcessorAddress);
  console.log("   Gas savings: ~70% vs individual transactions\n");

  // Initialize EIP-712 domain separator for purchase intents
  console.log("Initializing EIP-712 domain separator...");
  await paymentGateway.initializeDomain();
  console.log("✅ Domain separator initialized\n");

  // Deploy RWARegistry for mock NFTs
  console.log("Deploying RWARegistry (Mock NFT support)...");
  const RWARegistry = await hre.ethers.getContractFactory("RWARegistry");
  const rwaRegistry = await RWARegistry.deploy();
  await rwaRegistry.waitForDeployment();
  const rwaRegistryAddress = await rwaRegistry.getAddress();

  console.log("✅ RWARegistry deployed to:", rwaRegistryAddress);
  console.log("   ERC-721 compatible for NFT transfers");
  console.log("   Mock NFTs: Lazy Ape, BAYC-like collections\n");

  // Mint mock NFTs for testing
  console.log("Minting mock NFTs for testing...");
  
  // Lazy Ape Collection (5 NFTs)
  const lazyApeNames = [
    "Lazy Ape #1 - Gold Chain",
    "Lazy Ape #2 - Diamond Eyes",
    "Lazy Ape #3 - Crown",
    "Lazy Ape #4 - Laser Eyes",
    "Lazy Ape #5 - Rainbow Fur"
  ];
  const lazyApePrices = [
    hre.ethers.parseEther("1.5"),   // 1.5 CRO
    hre.ethers.parseEther("2.0"),   // 2.0 CRO
    hre.ethers.parseEther("1.8"),   // 1.8 CRO
    hre.ethers.parseEther("2.5"),   // 2.5 CRO
    hre.ethers.parseEther("3.0")    // 3.0 CRO
  ];

  const lazyApeTokenIds = [];
  for (let i = 0; i < lazyApeNames.length; i++) {
    const tx = await rwaRegistry.mintMockNFT(
      deployer.address,  // Mint to deployer (who will list them for sale)
      6,  // AssetType.NFT_COLLECTION
      lazyApeNames[i],
      lazyApePrices[i]
    );
    await tx.wait();
    lazyApeTokenIds.push(i + 1);
    console.log(`   ✅ Minted: ${lazyApeNames[i]} (${hre.ethers.formatEther(lazyApePrices[i])} CRO)`);
  }

  console.log(`\n✅ ${lazyApeTokenIds.length} Lazy Ape NFTs minted\n`);

  // Approve PaymentGateway to transfer NFTs
  console.log("Approving PaymentGateway for NFT transfers...");
  await rwaRegistry.setApprovalForAll(paymentGatewayAddress, true);
  console.log("✅ Approval granted\n");

  // Save deployment addresses
  const deploymentInfo = {
    network: hre.network.name,
    chainId: hre.network.config.chainId,
    deployer: deployer.address,
    timestamp: new Date().toISOString(),
    contracts: {
      PaymentGateway: {
        address: paymentGatewayAddress,
        platformFee: platformFee,
        usdcToken: usdcAddress,
        backendExecutor: backendWallet,
        features: [
          "one-time-payments", 
          "micro-payments", 
          "role-based-access", 
          "dynamic-pricing",
          "x402-purchase-intents",
          "eip-712-signatures",
          "nft-transfers"
        ],
        explorerUrl: `https://explorer.cronos.org/testnet/address/${paymentGatewayAddress}`
      },
      BatchPaymentProcessor: {
        address: batchProcessorAddress,
        explorerUrl: `https://explorer.cronos.org/testnet/address/${batchProcessorAddress}`
      },
      RWARegistry: {
        address: rwaRegistryAddress,
        erc721Compatible: true,
        mockNFTsMinted: lazyApeTokenIds.length,
        mockCollections: ["Lazy Ape"],
        explorerUrl: `https://explorer.cronos.org/testnet/address/${rwaRegistryAddress}`
      }
    },
    mockNFTs: {
      lazyApe: lazyApeTokenIds.map((id, idx) => ({
        tokenId: id,
        name: lazyApeNames[idx],
        price: hre.ethers.formatEther(lazyApePrices[idx]) + " CRO",
        contract: rwaRegistryAddress
      }))
    }
  };

  // Save to file
  const deploymentsDir = path.join(__dirname, "..", "..", "deployments");
  if (!fs.existsSync(deploymentsDir)) {
    fs.mkdirSync(deploymentsDir, { recursive: true });
  }

  const filename = `${hre.network.name}-${Date.now()}.json`;
  const filepath = path.join(deploymentsDir, filename);
  fs.writeFileSync(filepath, JSON.stringify(deploymentInfo, null, 2));

  // Also save latest.json
  const latestPath = path.join(deploymentsDir, `${hre.network.name}-latest.json`);
  fs.writeFileSync(latestPath, JSON.stringify(deploymentInfo, null, 2));

  console.log("====================================");
  console.log("Deployment Summary");
  console.log("====================================");
  console.log("Network:", hre.network.name);
  console.log("Chain ID:", hre.network.config.chainId);
  console.log("\nContracts:");
  console.log("  PaymentGateway:", paymentGatewayAddress);
  console.log("  BatchPaymentProcessor:", batchProcessorAddress);
  console.log("\nDeployment info saved to:", filename);
  console.log("\nExplorer URLs:");
  console.log("  PaymentGateway:", deploymentInfo.contracts.PaymentGateway.explorerUrl);
  console.log("  BatchPaymentProcessor:", deploymentInfo.contracts.BatchPaymentProcessor.explorerUrl);
  console.log("\n✅ Deployment complete!");
  console.log("====================================\n");

  // Update .env file suggestion
  console.log("📝 Add these to your .env file:");
  console.log(`PAYMENT_GATEWAY_ADDRESS=${paymentGatewayAddress}`);
  console.log(`BATCH_PROCESSOR_ADDRESS=${batchProcessorAddress}`);
  console.log(`# Optional: Set USDC address if you want ERC20 support`);
  console.log(`# CRONOS_USDC_ADDRESS=<usdc_token_address>`);
  console.log();

  // Verification instructions
  if (hre.network.name !== "hardhat" && hre.network.name !== "localhost") {
    console.log("To verify contracts on Cronos Explorer, run:");
    console.log(`npx hardhat verify --network ${hre.network.name} ${paymentGatewayAddress} ${platformFee}`);
    console.log(`npx hardhat verify --network ${hre.network.name} ${batchProcessorAddress}`);
    console.log();
  }
}

main()
  .then(() => process.exit(0))
  .catch((error) => {
    console.error(error);
    process.exit(1);
  });
