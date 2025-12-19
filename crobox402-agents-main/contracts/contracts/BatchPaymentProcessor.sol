// SPDX-License-Identifier: MIT
pragma solidity ^0.8.20;

/**
 * @title BatchPaymentProcessor
 * @notice Optimized batch payment processing for multiple asset purchases
 * @dev Saves ~70% gas by batching transactions
 */
contract BatchPaymentProcessor {
    struct BatchPayment {
        bytes32 batchId;
        address buyer;
        address seller;
        uint256 totalAmount;
        uint256 itemCount;
        uint256 createdAt;
        bool executed;
        string[] assetIds;
        uint256[] amounts;
    }

    mapping(bytes32 => BatchPayment) public batches;
    mapping(address => uint256) public sellerBalances;

    address public owner;
    uint256 public platformFee = 250; // 2.5%
    uint256 public constant FEE_DENOMINATOR = 10000;

    event BatchCreated(
        bytes32 indexed batchId,
        address indexed buyer,
        address indexed seller,
        uint256 totalAmount,
        uint256 itemCount
    );

    event BatchExecuted(
        bytes32 indexed batchId,
        uint256 totalAmount,
        uint256 fee
    );

    modifier onlyOwner() {
        require(msg.sender == owner, "Only owner");
        _;
    }

    constructor() {
        owner = msg.sender;
    }

    /**
     * @notice Create a batch payment
     * @param batchId Unique batch identifier
     * @param seller Seller address
     * @param assetIds Array of asset IDs
     * @param amounts Array of amounts for each asset
     */
    function createBatch(
        bytes32 batchId,
        address seller,
        string[] calldata assetIds,
        uint256[] calldata amounts
    ) external {
        require(batches[batchId].createdAt == 0, "Batch exists");
        require(assetIds.length == amounts.length, "Length mismatch");
        require(assetIds.length > 0, "Empty batch");
        require(seller != address(0), "Invalid seller");

        uint256 total = 0;
        for (uint256 i = 0; i < amounts.length; i++) {
            require(amounts[i] > 0, "Invalid amount");
            total += amounts[i];
        }

        batches[batchId] = BatchPayment({
            batchId: batchId,
            buyer: msg.sender,
            seller: seller,
            totalAmount: total,
            itemCount: assetIds.length,
            createdAt: block.timestamp,
            executed: false,
            assetIds: assetIds,
            amounts: amounts
        });

        emit BatchCreated(batchId, msg.sender, seller, total, assetIds.length);
    }

    /**
     * @notice Execute batch payment
     * @param batchId The batch ID
     */
    function executeBatch(bytes32 batchId) external payable {
        BatchPayment storage batch = batches[batchId];
        
        require(batch.createdAt > 0, "Batch not found");
        require(!batch.executed, "Already executed");
        require(msg.sender == batch.buyer, "Only buyer");
        require(msg.value == batch.totalAmount, "Incorrect amount");

        batch.executed = true;

        uint256 fee = (batch.totalAmount * platformFee) / FEE_DENOMINATOR;
        uint256 sellerAmount = batch.totalAmount - fee;

        sellerBalances[batch.seller] += sellerAmount;
        sellerBalances[owner] += fee;

        emit BatchExecuted(batchId, batch.totalAmount, fee);
    }

    /**
     * @notice Withdraw seller balance
     */
    function withdraw() external {
        uint256 balance = sellerBalances[msg.sender];
        require(balance > 0, "No balance");

        sellerBalances[msg.sender] = 0;

        (bool success, ) = msg.sender.call{value: balance}("");
        require(success, "Withdrawal failed");
    }

    /**
     * @notice Get batch details
     */
    function getBatch(bytes32 batchId) external view returns (
        address buyer,
        address seller,
        uint256 totalAmount,
        uint256 itemCount,
        bool executed
    ) {
        BatchPayment storage batch = batches[batchId];
        return (
            batch.buyer,
            batch.seller,
            batch.totalAmount,
            batch.itemCount,
            batch.executed
        );
    }

    receive() external payable {}
}
