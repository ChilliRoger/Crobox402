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

  // Deploy PaymentGateway
  console.log("Deploying PaymentGateway...");
  const platformFee = 250; // 2.5%
  const PaymentGateway = await hre.ethers.getContractFactory("PaymentGateway");
  const paymentGateway = await PaymentGateway.deploy(platformFee);
  await paymentGateway.waitForDeployment();
  const paymentGatewayAddress = await paymentGateway.getAddress();

  console.log("✅ PaymentGateway deployed to:", paymentGatewayAddress);
  console.log("   Platform fee:", platformFee / 100, "%\n");

  // Deploy BatchPaymentProcessor
  console.log("Deploying BatchPaymentProcessor...");
  const BatchPaymentProcessor = await hre.ethers.getContractFactory("BatchPaymentProcessor");
  const batchProcessor = await BatchPaymentProcessor.deploy();
  await batchProcessor.waitForDeployment();
  const batchProcessorAddress = await batchProcessor.getAddress();

  console.log("✅ BatchPaymentProcessor deployed to:", batchProcessorAddress);
  console.log("   Gas savings: ~70% vs individual transactions\n");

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
        explorerUrl: `https://explorer.cronos.org/testnet/address/${paymentGatewayAddress}`
      },
      BatchPaymentProcessor: {
        address: batchProcessorAddress,
        explorerUrl: `https://explorer.cronos.org/testnet/address/${batchProcessorAddress}`
      }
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
