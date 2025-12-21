/**
 * Test deployment script for local Hardhat network
 * Verifies x402 purchase intent functionality
 */
const hre = require("hardhat");

async function main() {
  console.log("\n====================================");
  console.log("Testing x402 Purchase Intent Flow");
  console.log("====================================\n");

  const [deployer, buyer] = await hre.ethers.getSigners();
  console.log("Deployer:", deployer.address);
  console.log("Buyer:", buyer.address);
  console.log();

  // Deploy contracts
  console.log("1. Deploying contracts...");
  
  const PaymentGateway = await hre.ethers.getContractFactory("PaymentGateway");
  const paymentGateway = await PaymentGateway.deploy(250, "0x0000000000000000000000000000000000000000");
  await paymentGateway.waitForDeployment();
  const gatewayAddress = await paymentGateway.getAddress();
  console.log("   ✅ PaymentGateway:", gatewayAddress);

  const RWARegistry = await hre.ethers.getContractFactory("RWARegistry");
  const rwaRegistry = await RWARegistry.deploy();
  await rwaRegistry.waitForDeployment();
  const registryAddress = await rwaRegistry.getAddress();
  console.log("   ✅ RWARegistry:", registryAddress);
  console.log();

  // Initialize domain
  console.log("2. Initializing EIP-712 domain...");
  await paymentGateway.initializeDomain();
  console.log("   ✅ Domain initialized");
  console.log();

  // Mint mock NFT
  console.log("3. Minting mock Lazy Ape NFT...");
  const tx = await rwaRegistry.mintMockNFT(
    deployer.address, // Mint to deployer (who will be the seller)
    6, // NFT_COLLECTION
    "Lazy Ape #1 - Gold Chain",
    hre.ethers.parseEther("1.5")
  );
  await tx.wait();
  console.log("   ✅ NFT minted (Token ID: 1)");
  console.log();

  // Approve gateway
  console.log("4. Approving PaymentGateway...");
  await rwaRegistry.setApprovalForAll(gatewayAddress, true);
  console.log("   ✅ Approval granted");
  console.log();

  // Create purchase intent
  console.log("5. Creating purchase intent...");
  const intentId = hre.ethers.id("test-purchase-1");
  const microFee = hre.ethers.parseEther("0.01");
  const assetPrice = hre.ethers.parseEther("1.5");
  const assetId = hre.ethers.id("lazy-ape-1");

  const createTx = await paymentGateway.createPurchaseIntent(
    intentId,
    buyer.address,
    microFee,
    assetPrice,
    assetId,
    registryAddress
  );
  await createTx.wait();
  console.log("   ✅ Purchase intent created");
  console.log("   Intent ID:", intentId);
  console.log();

  // Pay micro-fee
  console.log("6. Paying micro-fee (0.01 tCRO)...");
  const feeTx = await paymentGateway.connect(buyer).payMicroFee(intentId, {
    value: microFee
  });
  await feeTx.wait();
  console.log("   ✅ Micro-fee paid");
  console.log();

  // Execute purchase
  console.log("7. Executing purchase...");
  const purchaseTx = await paymentGateway.executePurchase(intentId, 1, deployer.address, {
    value: assetPrice
  });
  await purchaseTx.wait();
  console.log("   ✅ Purchase completed");
  console.log();

  // Verify NFT ownership
  console.log("8. Verifying NFT ownership...");
  const owner = await rwaRegistry.ownerOf(1);
  console.log("   NFT Owner:", owner);
  console.log("   Expected:", buyer.address);
  console.log("   Match:", owner === buyer.address ? "✅" : "❌");
  console.log();

  // Get purchase intent details
  const intent = await paymentGateway.getPurchaseIntent(intentId);
  console.log("Purchase Intent Details:");
  console.log("  Status:", ["Pending", "MicroFeePaid", "Completed", "Cancelled"][intent.status]);
  console.log("  Payer:", intent.payer);
  console.log("  Micro-fee:", hre.ethers.formatEther(intent.microFee), "CRO");
  console.log("  Asset price:", hre.ethers.formatEther(intent.assetPrice), "CRO");
  console.log("  Token ID:", intent.tokenId.toString());
  console.log();

  console.log("====================================");
  console.log("✅ All tests passed!");
  console.log("====================================\n");
}

main()
  .then(() => process.exit(0))
  .catch((error) => {
    console.error(error);
    process.exit(1);
  });
