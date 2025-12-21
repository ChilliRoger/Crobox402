// SPDX-License-Identifier: MIT
pragma solidity ^0.8.20;

import "@openzeppelin/contracts/token/ERC20/IERC20.sol";
import "@openzeppelin/contracts/token/ERC20/utils/SafeERC20.sol";
import "@openzeppelin/contracts/access/AccessControl.sol";
import "@openzeppelin/contracts/utils/ReentrancyGuard.sol";

/**
 * @title PaymentGateway
 * @notice x402 Payment Gateway for Crobox402 on Cronos EVM
 * @dev Production-ready payment system with micro-payment support
 * 
 * Features:
 * - One-time payments (CRO + ERC20)
 * - Recurring micro-payments for monitoring/alerts
 * - Role-based access control
 * - Dynamic pricing configuration
 * - x402 protocol compliant
 */
contract PaymentGateway is AccessControl, ReentrancyGuard {
    using SafeERC20 for IERC20;

    // Roles
    bytes32 public constant EXECUTOR_ROLE = keccak256("EXECUTOR_ROLE");
    bytes32 public constant PRICE_MANAGER_ROLE = keccak256("PRICE_MANAGER_ROLE");

    // Payment intent status
    enum PaymentStatus {
        Pending,
        Paid,
        Released,
        Refunded,
        Expired
    }

    // Micro-intent status
    enum MicroIntentStatus {
        Active,
        Paused,
        Completed,
        Cancelled
    }

    // Token types
    address public constant NATIVE_TOKEN = address(0);

    // Payment intent structure (one-time)
    struct PaymentIntent {
        bytes32 intentId;
        address buyer;
        address seller;
        address token; // address(0) for CRO, token address for ERC20
        uint256 amount;
        uint256 createdAt;
        uint256 expiresAt;
        PaymentStatus status;
        string assetId;
        string metadata;
    }

    // Micro-payment intent structure (recurring)
    struct MicroIntent {
        bytes32 intentId;
        address payer;
        address payee;
        address token; // address(0) for CRO, token address for ERC20
        uint256 amountPerCycle;
        uint256 maxCycles;
        uint256 executedCycles;
        uint256 depositedAmount;
        uint256 createdAt;
        MicroIntentStatus status;
        bytes32 purposeHash; // keccak256 of service type (e.g., "price_monitoring")
    }

    // Feature pricing
    struct FeaturePricing {
        uint256 priceInCRO;
        uint256 priceInUSDC; // 6 decimals
        bool enabled;
    }

    // State variables
    mapping(bytes32 => PaymentIntent) public paymentIntents;
    mapping(bytes32 => MicroIntent) public microIntents;
    mapping(address => uint256) public sellerBalances;
    mapping(bytes32 => FeaturePricing) public featurePrices; // purposeHash => pricing
    
    address public platformWallet;
    uint256 public platformFee; // Basis points (e.g., 250 = 2.5%)
    uint256 public constant FEE_DENOMINATOR = 10000;
    uint256 public totalVolume;
    uint256 public totalFees;
    uint256 public totalMicroPayments;

    // Supported tokens
    mapping(address => bool) public supportedTokens;
    address public usdcToken; // USDC address on Cronos

    // Events - One-time payments
    event PaymentIntentCreated(
        bytes32 indexed intentId,
        address indexed buyer,
        address indexed seller,
        address token,
        uint256 amount,
        string assetId
    );

    event PaymentReceived(
        bytes32 indexed intentId,
        address indexed buyer,
        address token,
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

    // Events - Micro-payments
    event MicroIntentCreated(
        bytes32 indexed intentId,
        address indexed payer,
        address indexed payee,
        address token,
        uint256 amountPerCycle,
        uint256 maxCycles,
        bytes32 purposeHash
    );

    event MicroPaymentExecuted(
        bytes32 indexed intentId,
        address indexed payer,
        address indexed executor,
        uint256 amount,
        uint256 cycle
    );

    event MicroIntentStatusChanged(
        bytes32 indexed intentId,
        MicroIntentStatus newStatus
    );

    event DepositAdded(
        bytes32 indexed intentId,
        address indexed payer,
        uint256 amount
    );

    event FeaturePriceUpdated(
        bytes32 indexed purposeHash,
        uint256 priceInCRO,
        uint256 priceInUSDC
    );

    event SellerWithdrawal(
        address indexed seller,
        uint256 amount
    );

    // Modifiers
    modifier intentExists(bytes32 intentId) {
        require(paymentIntents[intentId].createdAt > 0, "Intent does not exist");
        _;
    }

    modifier microIntentExists(bytes32 intentId) {
        require(microIntents[intentId].createdAt > 0, "Micro intent does not exist");
        _;
    }

    constructor(
        uint256 _platformFee,
        address _usdcToken
    ) {
        require(_platformFee <= 1000, "Fee too high (max 10%)");
        
        platformWallet = msg.sender;
        platformFee = _platformFee;
        usdcToken = _usdcToken;

        // Setup roles
        _grantRole(DEFAULT_ADMIN_ROLE, msg.sender);
        _grantRole(EXECUTOR_ROLE, msg.sender);
        _grantRole(PRICE_MANAGER_ROLE, msg.sender);

        // Enable native CRO and USDC
        supportedTokens[NATIVE_TOKEN] = true;
        if (_usdcToken != address(0)) {
            supportedTokens[_usdcToken] = true;
        }

        // Set default feature prices
        _setDefaultPrices();
    }

    /**
     * @notice Set default prices for common features
     */
    function _setDefaultPrices() private {
        // Price monitoring: 0.01 CRO or 0.01 USDC per check
        featurePrices[keccak256("price_monitoring")] = FeaturePricing({
            priceInCRO: 0.01 ether,
            priceInUSDC: 10000, // 0.01 USDC (6 decimals)
            enabled: true
        });

        // NFT floor alerts: 0.02 CRO or 0.02 USDC per check
        featurePrices[keccak256("nft_alert")] = FeaturePricing({
            priceInCRO: 0.02 ether,
            priceInUSDC: 20000,
            enabled: true
        });

        // Conditional purchase: 0.05 CRO or 0.05 USDC per check
        featurePrices[keccak256("conditional_purchase")] = FeaturePricing({
            priceInCRO: 0.05 ether,
            priceInUSDC: 50000,
            enabled: true
        });
    }

    // ============================================================================
    // ONE-TIME PAYMENTS (Existing functionality with ERC20 support)
    // ============================================================================

    /**
     * @notice Create a new payment intent (supports CRO and ERC20)
     * @param intentId Unique identifier for the payment
     * @param seller Address of the seller/service provider
     * @param token Token address (address(0) for CRO)
     * @param amount Payment amount
     * @param duration Time until expiration in seconds
     * @param assetId Identifier of the asset being purchased
     * @param metadata Additional metadata (JSON string)
     */
    function createIntent(
        bytes32 intentId,
        address seller,
        address token,
        uint256 amount,
        uint256 duration,
        string calldata assetId,
        string calldata metadata
    ) external {
        require(paymentIntents[intentId].createdAt == 0, "Intent already exists");
        require(seller != address(0), "Invalid seller address");
        require(amount > 0, "Amount must be greater than 0");
        require(duration > 0, "Duration must be greater than 0");
        require(supportedTokens[token], "Token not supported");

        uint256 expiresAt = block.timestamp + duration;

        paymentIntents[intentId] = PaymentIntent({
            intentId: intentId,
            buyer: msg.sender,
            seller: seller,
            token: token,
            amount: amount,
            createdAt: block.timestamp,
            expiresAt: expiresAt,
            status: PaymentStatus.Pending,
            assetId: assetId,
            metadata: metadata
        });

        emit PaymentIntentCreated(intentId, msg.sender, seller, token, amount, assetId);
    }

    /**
     * @notice Pay for a pending payment intent
     * @param intentId The payment intent ID
     */
    function pay(bytes32 intentId) external payable nonReentrant intentExists(intentId) {
        PaymentIntent storage intent = paymentIntents[intentId];
        
        require(intent.status == PaymentStatus.Pending, "Intent not pending");
        require(block.timestamp <= intent.expiresAt, "Intent expired");
        require(msg.sender == intent.buyer, "Only buyer can pay");

        if (intent.token == NATIVE_TOKEN) {
            require(msg.value == intent.amount, "Incorrect payment amount");
        } else {
            require(msg.value == 0, "ETH not accepted for token payment");
            IERC20(intent.token).safeTransferFrom(msg.sender, address(this), intent.amount);
        }

        intent.status = PaymentStatus.Paid;
        totalVolume += intent.amount;

        emit PaymentReceived(intentId, msg.sender, intent.token, intent.amount);
    }

    /**
     * @notice Release payment to seller
     * @param intentId The payment intent ID
     */
    function releasePayment(bytes32 intentId) external nonReentrant intentExists(intentId) {
        PaymentIntent storage intent = paymentIntents[intentId];
        
        require(intent.status == PaymentStatus.Paid, "Payment not received");
        require(
            msg.sender == intent.buyer || 
            hasRole(DEFAULT_ADMIN_ROLE, msg.sender) ||
            block.timestamp > intent.expiresAt + 1 days,
            "Not authorized to release"
        );

        // Calculate platform fee
        uint256 fee = (intent.amount * platformFee) / FEE_DENOMINATOR;
        uint256 sellerAmount = intent.amount - fee;

        intent.status = PaymentStatus.Released;
        totalFees += fee;

        // Transfer to seller and platform
        if (intent.token == NATIVE_TOKEN) {
            (bool successSeller, ) = intent.seller.call{value: sellerAmount}("");
            require(successSeller, "Seller transfer failed");
            
            (bool successPlatform, ) = platformWallet.call{value: fee}("");
            require(successPlatform, "Platform fee transfer failed");
        } else {
            IERC20(intent.token).safeTransfer(intent.seller, sellerAmount);
            IERC20(intent.token).safeTransfer(platformWallet, fee);
        }

        emit PaymentReleased(intentId, intent.seller, sellerAmount, fee);
    }

    /**
     * @notice Refund payment to buyer
     * @param intentId The payment intent ID
     */
    function refund(bytes32 intentId) external nonReentrant intentExists(intentId) {
        PaymentIntent storage intent = paymentIntents[intentId];
        
        require(intent.status == PaymentStatus.Paid, "Payment not received");
        require(
            msg.sender == intent.seller || 
            hasRole(DEFAULT_ADMIN_ROLE, msg.sender),
            "Not authorized to refund"
        );

        intent.status = PaymentStatus.Refunded;
        
        // Transfer refund to buyer
        if (intent.token == NATIVE_TOKEN) {
            (bool success, ) = intent.buyer.call{value: intent.amount}("");
            require(success, "Refund transfer failed");
        } else {
            IERC20(intent.token).safeTransfer(intent.buyer, intent.amount);
        }

        emit PaymentRefunded(intentId, intent.buyer, intent.amount);
    }

    // ============================================================================
    // MICRO-PAYMENTS (New functionality for recurring services)
    // ============================================================================

    /**
     * @notice Create a micro-payment intent for recurring services
     * @param intentId Unique identifier
     * @param payee Service provider address (platform/backend)
     * @param token Token address (address(0) for CRO)
     * @param amountPerCycle Payment amount per execution
     * @param maxCycles Maximum number of payment cycles
     * @param purposeHash Hash of service type (e.g., keccak256("price_monitoring"))
     */
    function createMicroIntent(
        bytes32 intentId,
        address payee,
        address token,
        uint256 amountPerCycle,
        uint256 maxCycles,
        bytes32 purposeHash
    ) external payable nonReentrant {
        require(microIntents[intentId].createdAt == 0, "Micro intent already exists");
        require(payee != address(0), "Invalid payee address");
        require(maxCycles > 0 && maxCycles <= 1000, "Invalid max cycles (1-1000)");
        require(supportedTokens[token], "Token not supported");

        // Validate pricing if feature is configured
        FeaturePricing memory pricing = featurePrices[purposeHash];
        if (pricing.enabled) {
            if (token == NATIVE_TOKEN) {
                require(amountPerCycle >= pricing.priceInCRO, "Amount below minimum");
            } else if (token == usdcToken) {
                require(amountPerCycle >= pricing.priceInUSDC, "Amount below minimum");
            }
        }

        uint256 totalDeposit = amountPerCycle * maxCycles;

        // Handle deposit
        if (token == NATIVE_TOKEN) {
            require(msg.value == totalDeposit, "Incorrect deposit amount");
        } else {
            require(msg.value == 0, "ETH not accepted for token payment");
            IERC20(token).safeTransferFrom(msg.sender, address(this), totalDeposit);
        }

        microIntents[intentId] = MicroIntent({
            intentId: intentId,
            payer: msg.sender,
            payee: payee,
            token: token,
            amountPerCycle: amountPerCycle,
            maxCycles: maxCycles,
            executedCycles: 0,
            depositedAmount: totalDeposit,
            createdAt: block.timestamp,
            status: MicroIntentStatus.Active,
            purposeHash: purposeHash
        });

        emit MicroIntentCreated(
            intentId,
            msg.sender,
            payee,
            token,
            amountPerCycle,
            maxCycles,
            purposeHash
        );
    }

    /**
     * @notice Execute a micro-payment cycle (called by authorized executor/backend)
     * @param intentId The micro intent ID
     */
    function executeMicroPayment(bytes32 intentId) 
        external 
        nonReentrant 
        microIntentExists(intentId)
        onlyRole(EXECUTOR_ROLE)
    {
        MicroIntent storage intent = microIntents[intentId];
        
        require(intent.status == MicroIntentStatus.Active, "Intent not active");
        require(intent.executedCycles < intent.maxCycles, "All cycles completed");
        require(intent.depositedAmount >= intent.amountPerCycle, "Insufficient deposit");

        // Execute payment
        intent.executedCycles++;
        intent.depositedAmount -= intent.amountPerCycle;
        totalMicroPayments++;

        // Calculate platform fee
        uint256 fee = (intent.amountPerCycle * platformFee) / FEE_DENOMINATOR;
        uint256 payeeAmount = intent.amountPerCycle - fee;

        // Transfer funds
        if (intent.token == NATIVE_TOKEN) {
            (bool successPayee, ) = intent.payee.call{value: payeeAmount}("");
            require(successPayee, "Payee transfer failed");
            
            (bool successPlatform, ) = platformWallet.call{value: fee}("");
            require(successPlatform, "Platform fee transfer failed");
        } else {
            IERC20(intent.token).safeTransfer(intent.payee, payeeAmount);
            IERC20(intent.token).safeTransfer(platformWallet, fee);
        }

        // Update status if completed
        if (intent.executedCycles >= intent.maxCycles) {
            intent.status = MicroIntentStatus.Completed;
            emit MicroIntentStatusChanged(intentId, MicroIntentStatus.Completed);
        }

        emit MicroPaymentExecuted(
            intentId,
            intent.payer,
            msg.sender,
            intent.amountPerCycle,
            intent.executedCycles
        );
    }

    /**
     * @notice Add more deposit to existing micro-intent
     * @param intentId The micro intent ID
     * @param additionalCycles Number of additional cycles to fund
     */
    function addDeposit(bytes32 intentId, uint256 additionalCycles) 
        external 
        payable 
        nonReentrant 
        microIntentExists(intentId)
    {
        MicroIntent storage intent = microIntents[intentId];
        
        require(msg.sender == intent.payer, "Only payer can add deposit");
        require(intent.status == MicroIntentStatus.Active, "Intent not active");
        require(additionalCycles > 0, "Must add at least 1 cycle");

        uint256 additionalDeposit = intent.amountPerCycle * additionalCycles;

        if (intent.token == NATIVE_TOKEN) {
            require(msg.value == additionalDeposit, "Incorrect deposit amount");
        } else {
            require(msg.value == 0, "ETH not accepted for token payment");
            IERC20(intent.token).safeTransferFrom(msg.sender, address(this), additionalDeposit);
        }

        intent.depositedAmount += additionalDeposit;
        intent.maxCycles += additionalCycles;

        emit DepositAdded(intentId, msg.sender, additionalDeposit);
    }

    /**
     * @notice Pause micro-payment intent
     * @param intentId The micro intent ID
     */
    function pauseMicroIntent(bytes32 intentId) external microIntentExists(intentId) {
        MicroIntent storage intent = microIntents[intentId];
        require(msg.sender == intent.payer, "Only payer can pause");
        require(intent.status == MicroIntentStatus.Active, "Intent not active");

        intent.status = MicroIntentStatus.Paused;
        emit MicroIntentStatusChanged(intentId, MicroIntentStatus.Paused);
    }

    /**
     * @notice Resume paused micro-payment intent
     * @param intentId The micro intent ID
     */
    function resumeMicroIntent(bytes32 intentId) external microIntentExists(intentId) {
        MicroIntent storage intent = microIntents[intentId];
        require(msg.sender == intent.payer, "Only payer can resume");
        require(intent.status == MicroIntentStatus.Paused, "Intent not paused");

        intent.status = MicroIntentStatus.Active;
        emit MicroIntentStatusChanged(intentId, MicroIntentStatus.Active);
    }

    /**
     * @notice Cancel micro-intent and refund remaining deposit
     * @param intentId The micro intent ID
     */
    function cancelMicroIntent(bytes32 intentId) external nonReentrant microIntentExists(intentId) {
        MicroIntent storage intent = microIntents[intentId];
        require(msg.sender == intent.payer || hasRole(DEFAULT_ADMIN_ROLE, msg.sender), "Not authorized");
        require(intent.status != MicroIntentStatus.Cancelled, "Already cancelled");

        uint256 refundAmount = intent.depositedAmount;
        intent.depositedAmount = 0;
        intent.status = MicroIntentStatus.Cancelled;

        if (refundAmount > 0) {
            if (intent.token == NATIVE_TOKEN) {
                (bool success, ) = intent.payer.call{value: refundAmount}("");
                require(success, "Refund failed");
            } else {
                IERC20(intent.token).safeTransfer(intent.payer, refundAmount);
            }
        }

        emit MicroIntentStatusChanged(intentId, MicroIntentStatus.Cancelled);
    }

    // ============================================================================
    // CONFIGURATION & ADMIN FUNCTIONS
    // ============================================================================

    /**
     * @notice Update feature pricing (dynamic pricing)
     * @param purposeHash Hash of feature type
     * @param priceInCRO Price in CRO (18 decimals)
     * @param priceInUSDC Price in USDC (6 decimals)
     * @param enabled Whether feature is enabled
     */
    function setFeaturePrice(
        bytes32 purposeHash,
        uint256 priceInCRO,
        uint256 priceInUSDC,
        bool enabled
    ) external onlyRole(PRICE_MANAGER_ROLE) {
        featurePrices[purposeHash] = FeaturePricing({
            priceInCRO: priceInCRO,
            priceInUSDC: priceInUSDC,
            enabled: enabled
        });

        emit FeaturePriceUpdated(purposeHash, priceInCRO, priceInUSDC);
    }

    /**
     * @notice Add executor role to address (for backend/agents)
     * @param executor Address to grant executor role
     */
    function addExecutor(address executor) external onlyRole(DEFAULT_ADMIN_ROLE) {
        grantRole(EXECUTOR_ROLE, executor);
    }

    /**
     * @notice Remove executor role
     * @param executor Address to revoke executor role
     */
    function removeExecutor(address executor) external onlyRole(DEFAULT_ADMIN_ROLE) {
        revokeRole(EXECUTOR_ROLE, executor);
    }

    /**
     * @notice Add supported token
     * @param token Token address
     */
    function addSupportedToken(address token) external onlyRole(DEFAULT_ADMIN_ROLE) {
        supportedTokens[token] = true;
    }

    /**
     * @notice Remove supported token
     * @param token Token address
     */
    function removeSupportedToken(address token) external onlyRole(DEFAULT_ADMIN_ROLE) {
        supportedTokens[token] = false;
    }

    /**
     * @notice Update platform fee
     * @param newFee New fee in basis points
     */
    function setPlatformFee(uint256 newFee) external onlyRole(DEFAULT_ADMIN_ROLE) {
        require(newFee <= 1000, "Fee too high (max 10%)");
        platformFee = newFee;
    }

    /**
     * @notice Update platform wallet
     * @param newWallet New platform wallet address
     */
    function setPlatformWallet(address newWallet) external onlyRole(DEFAULT_ADMIN_ROLE) {
        require(newWallet != address(0), "Invalid wallet address");
        platformWallet = newWallet;
    }

    /**
     * @notice Update USDC token address
     * @param newUSDC New USDC token address
     */
    function setUSDCToken(address newUSDC) external onlyRole(DEFAULT_ADMIN_ROLE) {
        require(newUSDC != address(0), "Invalid USDC address");
        usdcToken = newUSDC;
        supportedTokens[newUSDC] = true;
    }

    // ============================================================================
    // VIEW FUNCTIONS
    // ============================================================================

    /**
     * @notice Get payment intent details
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
     * @notice Get micro-intent details
     */
    function getMicroIntent(bytes32 intentId)
        external
        view
        microIntentExists(intentId)
        returns (MicroIntent memory)
    {
        return microIntents[intentId];
    }

    /**
     * @notice Check if payment is paid
     */
    function isPaid(bytes32 intentId) external view returns (bool) {
        PaymentIntent storage intent = paymentIntents[intentId];
        return intent.status == PaymentStatus.Paid || intent.status == PaymentStatus.Released;
    }

    /**
     * @notice Get feature price
     */
    function getFeaturePrice(bytes32 purposeHash) 
        external 
        view 
        returns (uint256 priceInCRO, uint256 priceInUSDC, bool enabled)
    {
        FeaturePricing memory pricing = featurePrices[purposeHash];
        return (pricing.priceInCRO, pricing.priceInUSDC, pricing.enabled);
    }

    /**
     * @notice Get contract statistics
     */
    function getStats() external view returns (
        uint256 volume,
        uint256 fees,
        uint256 fee,
        uint256 microPaymentCount
    ) {
        return (totalVolume, totalFees, platformFee, totalMicroPayments);
    }

    /**
     * @notice Check if address has executor role
     */
    function isExecutor(address account) external view returns (bool) {
        return hasRole(EXECUTOR_ROLE, account);
    }

    // ============================================================================
    // EMERGENCY FUNCTIONS
    // ============================================================================

    /**
     * @notice Mark expired intent
     */
    function markExpired(bytes32 intentId) external intentExists(intentId) {
        PaymentIntent storage intent = paymentIntents[intentId];
        
        require(intent.status == PaymentStatus.Pending, "Intent not pending");
        require(block.timestamp > intent.expiresAt, "Intent not expired yet");

        intent.status = PaymentStatus.Expired;
    }

    /**
     * @notice Emergency withdraw (admin only, for stuck funds)
     */
    function emergencyWithdraw(address token, uint256 amount) 
        external 
        onlyRole(DEFAULT_ADMIN_ROLE) 
    {
        if (token == NATIVE_TOKEN) {
            (bool success, ) = platformWallet.call{value: amount}("");
            require(success, "Emergency withdrawal failed");
        } else {
            IERC20(token).safeTransfer(platformWallet, amount);
        }
    }

    // ============================================================================
    // X402 PURCHASE INTENTS (Step 3 - NFT/RWA Purchases with Micro-Fee)
    // ============================================================================

    // EIP-712 Domain separator
    bytes32 public DOMAIN_SEPARATOR;
    bytes32 public constant PURCHASE_INTENT_TYPEHASH = keccak256(
        "PurchaseIntent(bytes32 intentId,address payer,uint256 microFee,uint256 assetPrice,bytes32 assetId,address nftContract)"
    );

    // Purchase intent status
    enum PurchaseStatus {
        Pending,
        MicroFeePaid,
        Completed,
        Cancelled
    }

    // Purchase intent structure
    struct PurchaseIntent {
        bytes32 intentId;
        address payer;
        uint256 microFee;         // 0.01 tCRO for AI agent processing
        uint256 assetPrice;       // Full NFT/RWA price
        bytes32 assetId;
        address nftContract;      // ERC-721 contract or RWA Registry
        uint256 tokenId;          // NFT token ID (set after mint/transfer)
        uint256 createdAt;
        PurchaseStatus status;
    }

    mapping(bytes32 => PurchaseIntent) public purchaseIntents;

    // Events
    event PurchaseIntentCreated(
        bytes32 indexed intentId,
        address indexed payer,
        uint256 microFee,
        uint256 assetPrice,
        bytes32 assetId,
        address nftContract
    );

    event MicroFeePaid(
        bytes32 indexed intentId,
        address indexed payer,
        uint256 amount
    );

    event PurchaseCompleted(
        bytes32 indexed intentId,
        address indexed to,
        uint256 tokenId,
        address nftContract
    );

    event PurchaseCancelled(bytes32 indexed intentId);

    /**
     * @notice Initialize EIP-712 domain separator
     * @dev Called during contract initialization
     */
    function initializeDomain() external onlyRole(DEFAULT_ADMIN_ROLE) {
        DOMAIN_SEPARATOR = keccak256(
            abi.encode(
                keccak256("EIP712Domain(string name,string version,uint256 chainId,address verifyingContract)"),
                keccak256(bytes("Crobox402 Payment Gateway")),
                keccak256(bytes("1")),
                block.chainid,
                address(this)
            )
        );
    }

    /**
     * @notice Create a new purchase intent with x402 micro-fee
     * @param intentId Unique identifier
     * @param payer Buyer address
     * @param microFee AI agent processing fee (0.01 tCRO)
     * @param assetPrice Full asset price
     * @param assetId Asset identifier hash
     * @param nftContract NFT contract address or RWA Registry
     */
    function createPurchaseIntent(
        bytes32 intentId,
        address payer,
        uint256 microFee,
        uint256 assetPrice,
        bytes32 assetId,
        address nftContract
    ) external returns (bytes32) {
        require(purchaseIntents[intentId].createdAt == 0, "Intent exists");
        require(payer != address(0), "Invalid payer");
        require(nftContract != address(0), "Invalid NFT contract");
        require(microFee >= 0.01 ether, "Micro-fee must be at least 0.01 tCRO");

        purchaseIntents[intentId] = PurchaseIntent({
            intentId: intentId,
            payer: payer,
            microFee: microFee,
            assetPrice: assetPrice,
            assetId: assetId,
            nftContract: nftContract,
            tokenId: 0,
            createdAt: block.timestamp,
            status: PurchaseStatus.Pending
        });

        emit PurchaseIntentCreated(
            intentId,
            payer,
            microFee,
            assetPrice,
            assetId,
            nftContract
        );

        return intentId;
    }

    /**
     * @notice Pay the micro-fee for AI agent processing
     * @param intentId Purchase intent ID
     */
    function payMicroFee(bytes32 intentId) external payable nonReentrant {
        PurchaseIntent storage intent = purchaseIntents[intentId];
        
        require(intent.createdAt > 0, "Intent does not exist");
        require(intent.status == PurchaseStatus.Pending, "Invalid status");
        require(msg.sender == intent.payer, "Only payer can pay");
        require(msg.value == intent.microFee, "Incorrect micro-fee amount");

        intent.status = PurchaseStatus.MicroFeePaid;
        
        // Transfer micro-fee to platform for AI agent operations
        (bool success, ) = platformWallet.call{value: msg.value}("");
        require(success, "Fee transfer failed");

        totalMicroPayments++;

        emit MicroFeePaid(intentId, msg.sender, msg.value);
    }

    /**
     * @notice Execute purchase: verify payment, transfer NFT
     * @param intentId Purchase intent ID
     * @param tokenId NFT token ID to transfer
     */
    function executePurchase(bytes32 intentId, uint256 tokenId, address nftOwner) 
        external 
        payable 
        nonReentrant 
        onlyRole(EXECUTOR_ROLE) 
    {
        PurchaseIntent storage intent = purchaseIntents[intentId];
        
        require(intent.createdAt > 0, "Intent does not exist");
        require(intent.status == PurchaseStatus.MicroFeePaid, "Micro-fee not paid");
        require(msg.value == intent.assetPrice, "Incorrect asset price");

        // Update intent
        intent.tokenId = tokenId;
        intent.status = PurchaseStatus.Completed;

        // Transfer NFT to buyer using safeTransferFrom (ERC-721)
        // The nftOwner must have approved this contract as operator
        IERC721(intent.nftContract).safeTransferFrom(
            nftOwner,
            intent.payer,
            tokenId
        );

        totalVolume += intent.assetPrice;

        emit PurchaseCompleted(intentId, intent.payer, tokenId, intent.nftContract);
    }

    /**
     * @notice Cancel a purchase intent (before completion)
     * @param intentId Purchase intent ID
     */
    function cancelPurchaseIntent(bytes32 intentId) external {
        PurchaseIntent storage intent = purchaseIntents[intentId];
        
        require(intent.createdAt > 0, "Intent does not exist");
        require(
            msg.sender == intent.payer || hasRole(DEFAULT_ADMIN_ROLE, msg.sender),
            "Not authorized"
        );
        require(
            intent.status == PurchaseStatus.Pending || 
            intent.status == PurchaseStatus.MicroFeePaid,
            "Cannot cancel completed purchase"
        );

        intent.status = PurchaseStatus.Cancelled;

        emit PurchaseCancelled(intentId);
    }

    /**
     * @notice Get purchase intent details
     * @param intentId Purchase intent ID
     */
    function getPurchaseIntent(bytes32 intentId) 
        external 
        view 
        returns (PurchaseIntent memory) 
    {
        return purchaseIntents[intentId];
    }

    /**
     * @notice Verify EIP-712 signature for purchase intent
     * @param intentId Intent ID
     * @param payer Payer address
     * @param microFee Micro-fee amount
     * @param assetPrice Asset price
     * @param assetId Asset identifier
     * @param nftContract NFT contract address
     * @param signature EIP-712 signature
     */
    function verifyPurchaseSignature(
        bytes32 intentId,
        address payer,
        uint256 microFee,
        uint256 assetPrice,
        bytes32 assetId,
        address nftContract,
        bytes memory signature
    ) public view returns (bool) {
        bytes32 structHash = keccak256(
            abi.encode(
                PURCHASE_INTENT_TYPEHASH,
                intentId,
                payer,
                microFee,
                assetPrice,
                assetId,
                nftContract
            )
        );

        bytes32 digest = keccak256(
            abi.encodePacked("\x19\x01", DOMAIN_SEPARATOR, structHash)
        );

        return recoverSigner(digest, signature) == payer;
    }

    /**
     * @notice Recover signer from signature
     */
    function recoverSigner(bytes32 hash, bytes memory signature) 
        internal 
        pure 
        returns (address) 
    {
        require(signature.length == 65, "Invalid signature length");

        bytes32 r;
        bytes32 s;
        uint8 v;

        assembly {
            r := mload(add(signature, 32))
            s := mload(add(signature, 64))
            v := byte(0, mload(add(signature, 96)))
        }

        if (v < 27) {
            v += 27;
        }

        require(v == 27 || v == 28, "Invalid signature 'v' value");

        return ecrecover(hash, v, r, s);
    }

    // Receive function to accept CRO
    receive() external payable {}
}

// ERC-721 interface for NFT transfers
interface IERC721 {
    function safeTransferFrom(address from, address to, uint256 tokenId) external;
    function ownerOf(uint256 tokenId) external view returns (address);
    function approve(address to, uint256 tokenId) external;
}
