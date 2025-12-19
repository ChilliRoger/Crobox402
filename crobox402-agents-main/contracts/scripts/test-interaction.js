const hre = require("hardhat");

async function main() {
  console.log("Testing PaymentGateway contract interaction...\n");

  const [signer] = await hre.ethers.getSigners();
  console.log("Using account:", signer.address);

  // Replace with your deployed contract address
  const PAYMENT_GATEWAY_ADDRESS = process.env.PAYMENT_GATEWAY_ADDRESS || "YOUR_CONTRACT_ADDRESS";

  if (PAYMENT_GATEWAY_ADDRESS === "YOUR_CONTRACT_ADDRESS") {
    console.error("❌ Please set PAYMENT_GATEWAY_ADDRESS in .env or pass as argument");
    process.exit(1);
  }

  // Get contract instance
  const PaymentGateway = await hre.ethers.getContractFactory("PaymentGateway");
  const gateway = PaymentGateway.attach(PAYMENT_GATEWAY_ADDRESS);

  console.log("Connected to PaymentGateway at:", PAYMENT_GATEWAY_ADDRESS);
  console.log();

  // Test 1: Get contract stats
  console.log("Test 1: Getting contract statistics...");
  try {
    const stats = await gateway.getStats();
    console.log("  Total Volume:", hre.ethers.formatEther(stats[0]), "CRO");
    console.log("  Total Fees:", hre.ethers.formatEther(stats[1]), "CRO");
    console.log("  Platform Fee:", stats[2].toString(), "basis points");
    console.log("✅ Stats retrieved\n");
  } catch (error) {
    console.error("❌ Error:", error.message, "\n");
  }

  // Test 2: Create a payment intent
  console.log("Test 2: Creating a payment intent...");
  try {
    const intentId = hre.ethers.id("test-intent-" + Date.now());
    const seller = "0x742d35Cc6634C0532925a3b844Bc9e7595f0bEb"; // Example seller
    const amount = hre.ethers.parseEther("0.1"); // 0.1 CRO
    const duration = 900; // 15 minutes
    const assetId = "nft_12345";
    const metadata = JSON.stringify({ name: "Test NFT", description: "Test purchase" });

    const tx = await gateway.createIntent(
      intentId,
      seller,
      amount,
      duration,
      assetId,
      metadata
    );
    
    console.log("  Transaction hash:", tx.hash);
    console.log("  Waiting for confirmation...");
    
    const receipt = await tx.wait();
    console.log("  Confirmed in block:", receipt.blockNumber);
    console.log("  Intent ID:", intentId.substring(0, 10) + "...");
    console.log("✅ Intent created\n");

    // Test 3: Get intent details
    console.log("Test 3: Getting intent details...");
    const intent = await gateway.getIntent(intentId);
    console.log("  Buyer:", intent.buyer);
    console.log("  Seller:", intent.seller);
    console.log("  Amount:", hre.ethers.formatEther(intent.amount), "CRO");
    console.log("  Status:", ["Pending", "Paid", "Released", "Refunded", "Expired"][intent.status]);
    console.log("  Asset ID:", intent.assetId);
    console.log("✅ Intent details retrieved\n");

    // Test 4: Check if paid
    console.log("Test 4: Checking payment status...");
    const isPaid = await gateway.isPaid(intentId);
    console.log("  Is Paid:", isPaid);
    console.log("✅ Payment status checked\n");

  } catch (error) {
    console.error("❌ Error:", error.message, "\n");
  }

  console.log("✅ All tests completed!");
}

main()
  .then(() => process.exit(0))
  .catch((error) => {
    console.error(error);
    process.exit(1);
  });
