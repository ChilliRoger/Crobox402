// SPDX-License-Identifier: MIT
pragma solidity ^0.8.20;

/**
 * @title PaymentGateway
 * @notice x402 Payment Gateway for Crobox402 on Cronos EVM
 * @dev Handles payment intents, escrow, and settlement for AI agent purchases
 */
contract PaymentGateway {
    // Payment intent status
    enum PaymentStatus {
        Pending,
        Paid,
        Released,
        Refunded,
        Expired
    }

    // Payment intent structure
    struct PaymentIntent {
        bytes32 intentId;
        address buyer;
        address seller;
        uint256 amount;
        uint256 createdAt;
        uint256 expiresAt;
        PaymentStatus status;
        string assetId;
        string metadata;
    }

    // State variables
    mapping(bytes32 => PaymentIntent) public paymentIntents;
    mapping(address => uint256) public sellerBalances;
    
    address public owner;
    uint256 public platformFee; // Basis points (e.g., 250 = 2.5%)
    uint256 public constant FEE_DENOMINATOR = 10000;
    uint256 public totalVolume;
    uint256 public totalFees;

    // Events
    event PaymentIntentCreated(
        bytes32 indexed intentId,
        address indexed buyer,
        address indexed seller,
        uint256 amount,
        string assetId
    );

    event PaymentReceived(
        bytes32 indexed intentId,
        address indexed buyer,
        uint256 amount
    );

    event PaymentReleased(
        bytes32 indexed intentId,
        address indexed seller,
        uint256 amount,
        uint256 fee
    );

    event PaymentRefunded(
        bytes32 indexed intentId,
        address indexed buyer,
        uint256 amount
    );

    event SellerWithdrawal(
        address indexed seller,
        uint256 amount
    );

    // Modifiers
    modifier onlyOwner() {
        require(msg.sender == owner, "Only owner can call this");
        _;
    }

    modifier intentExists(bytes32 intentId) {
        require(paymentIntents[intentId].createdAt > 0, "Intent does not exist");
        _;
    }

    constructor(uint256 _platformFee) {
        owner = msg.sender;
        platformFee = _platformFee; // e.g., 250 for 2.5%
    }

    /**
     * @notice Create a new payment intent
     * @param intentId Unique identifier for the payment
     * @param seller Address of the seller/service provider
     * @param amount Payment amount in wei
     * @param duration Time until expiration in seconds
     * @param assetId Identifier of the asset being purchased
     * @param metadata Additional metadata (JSON string)
     */
    function createIntent(
        bytes32 intentId,
        address seller,
        uint256 amount,
        uint256 duration,
        string calldata assetId,
        string calldata metadata
    ) external {
        require(paymentIntents[intentId].createdAt == 0, "Intent already exists");
        require(seller != address(0), "Invalid seller address");
        require(amount > 0, "Amount must be greater than 0");
        require(duration > 0, "Duration must be greater than 0");

        uint256 expiresAt = block.timestamp + duration;

        paymentIntents[intentId] = PaymentIntent({
            intentId: intentId,
            buyer: msg.sender,
            seller: seller,
            amount: amount,
            createdAt: block.timestamp,
            expiresAt: expiresAt,
            status: PaymentStatus.Pending,
            assetId: assetId,
            metadata: metadata
        });

        emit PaymentIntentCreated(intentId, msg.sender, seller, amount, assetId);
    }

    /**
     * @notice Pay for a pending payment intent
     * @param intentId The payment intent ID
     */
    function pay(bytes32 intentId) external payable intentExists(intentId) {
        PaymentIntent storage intent = paymentIntents[intentId];
        
        require(intent.status == PaymentStatus.Pending, "Intent not pending");
        require(block.timestamp <= intent.expiresAt, "Intent expired");
        require(msg.value == intent.amount, "Incorrect payment amount");
        require(msg.sender == intent.buyer, "Only buyer can pay");

        intent.status = PaymentStatus.Paid;
        totalVolume += msg.value;

        emit PaymentReceived(intentId, msg.sender, msg.value);
    }

    /**
     * @notice Release payment to seller (called by buyer or after timeout)
     * @param intentId The payment intent ID
     */
    function releasePayment(bytes32 intentId) external intentExists(intentId) {
        PaymentIntent storage intent = paymentIntents[intentId];
        
        require(intent.status == PaymentStatus.Paid, "Payment not received");
        require(
            msg.sender == intent.buyer || 
            msg.sender == owner ||
            block.timestamp > intent.expiresAt + 1 days,
            "Not authorized to release"
        );

        // Calculate platform fee
        uint256 fee = (intent.amount * platformFee) / FEE_DENOMINATOR;
        uint256 sellerAmount = intent.amount - fee;

        intent.status = PaymentStatus.Released;
        sellerBalances[intent.seller] += sellerAmount;
        sellerBalances[owner] += fee;
        totalFees += fee;

        emit PaymentReleased(intentId, intent.seller, sellerAmount, fee);
    }

    /**
     * @notice Refund payment to buyer (only if not released)
     * @param intentId The payment intent ID
     */
    function refund(bytes32 intentId) external intentExists(intentId) {
        PaymentIntent storage intent = paymentIntents[intentId];
        
        require(intent.status == PaymentStatus.Paid, "Payment not received");
        require(
            msg.sender == intent.seller || 
            msg.sender == owner,
            "Not authorized to refund"
        );

        intent.status = PaymentStatus.Refunded;
        
        // Transfer refund to buyer
        (bool success, ) = intent.buyer.call{value: intent.amount}("");
        require(success, "Refund transfer failed");

        emit PaymentRefunded(intentId, intent.buyer, intent.amount);
    }

    /**
     * @notice Withdraw seller balance
     */
    function withdrawSellerBalance() external {
        uint256 balance = sellerBalances[msg.sender];
        require(balance > 0, "No balance to withdraw");

        sellerBalances[msg.sender] = 0;

        (bool success, ) = msg.sender.call{value: balance}("");
        require(success, "Withdrawal failed");

        emit SellerWithdrawal(msg.sender, balance);
    }

    /**
     * @notice Mark expired intents
     * @param intentId The payment intent ID
     */
    function markExpired(bytes32 intentId) external intentExists(intentId) {
        PaymentIntent storage intent = paymentIntents[intentId];
        
        require(intent.status == PaymentStatus.Pending, "Intent not pending");
        require(block.timestamp > intent.expiresAt, "Intent not expired yet");

        intent.status = PaymentStatus.Expired;
    }

    /**
     * @notice Get payment intent details
     * @param intentId The payment intent ID
     */
    function getIntent(bytes32 intentId) 
        external 
        view 
        intentExists(intentId) 
        returns (PaymentIntent memory) 
    {
        return paymentIntents[intentId];
    }

    /**
     * @notice Check if intent is paid
     * @param intentId The payment intent ID
     */
    function isPaid(bytes32 intentId) external view returns (bool) {
        PaymentIntent storage intent = paymentIntents[intentId];
        return intent.status == PaymentStatus.Paid || intent.status == PaymentStatus.Released;
    }

    /**
     * @notice Update platform fee (owner only)
     * @param newFee New fee in basis points
     */
    function setPlatformFee(uint256 newFee) external onlyOwner {
        require(newFee <= 1000, "Fee too high (max 10%)");
        platformFee = newFee;
    }

    /**
     * @notice Get contract statistics
     */
    function getStats() external view returns (
        uint256 volume,
        uint256 fees,
        uint256 fee
    ) {
        return (totalVolume, totalFees, platformFee);
    }

    /**
     * @notice Emergency withdraw (owner only, for stuck funds)
     */
    function emergencyWithdraw() external onlyOwner {
        (bool success, ) = owner.call{value: address(this).balance}("");
        require(success, "Emergency withdrawal failed");
    }

    // Receive function to accept CRO
    receive() external payable {}
}
