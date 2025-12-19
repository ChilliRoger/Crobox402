// SPDX-License-Identifier: MIT
pragma solidity ^0.8.20;

/**
 * @title RWARegistry
 * @dev Real-World Asset Registry for tokenized assets on Cronos
 * Supports: Real Estate, Commodities (Gold, Oil, etc.), Bonds, and other RWAs
 * Simplified version without external dependencies
 */
contract RWARegistry {
    
    address public owner;
    
    // Asset Types
    enum AssetType {
        REAL_ESTATE,
        GOLD,
        OIL,
        BOND,
        COMMODITY,
        OTHER
    }
    
    // RWA Metadata Structure
    struct RWAMetadata {
        AssetType assetType;
        string name;              // e.g., "Luxury Apartment - Miami Beach"
        string location;          // e.g., "1234 Ocean Drive, Miami, FL 33139"
        uint256 valuation;        // Current valuation in USD (6 decimals)
        uint256 tokenizedAmount;  // Amount tokenized (e.g., grams for gold)
        string documentHash;      // IPFS hash of legal documents
        address priceOracle;      // Chainlink price feed address (if applicable)
        bool isActive;
        uint256 createdAt;
        uint256 updatedAt;
    }
    
    // Storage
    uint256 private _nextTokenId;
    mapping(uint256 => RWAMetadata) public rwas;
    mapping(uint256 => address) public rwaOwners;
    mapping(AssetType => uint256[]) public assetsByType;
    
    // Events
    event RWARegistered(uint256 indexed tokenId, AssetType assetType, string name, uint256 valuation);
    event RWAUpdated(uint256 indexed tokenId, uint256 newValuation);
    event RWADeactivated(uint256 indexed tokenId);
    
    modifier onlyOwner() {
        require(msg.sender == owner, "Not owner");
        _;
    }
    
    constructor() {
        owner = msg.sender;
        _nextTokenId = 1;
    }
    
    /**
     * @dev Register a new Real-World Asset
     */
    function registerRWA(
        AssetType _assetType,
        string memory _name,
        string memory _location,
        uint256 _valuation,
        uint256 _tokenizedAmount,
        string memory _documentHash,
        address _priceOracle,
        address _owner
    ) external onlyOwner returns (uint256) {
        uint256 tokenId = _nextTokenId++;
        
        rwas[tokenId] = RWAMetadata({
            assetType: _assetType,
            name: _name,
            location: _location,
            valuation: _valuation,
            tokenizedAmount: _tokenizedAmount,
            documentHash: _documentHash,
            priceOracle: _priceOracle,
            isActive: true,
            createdAt: block.timestamp,
            updatedAt: block.timestamp
        });
        
        assetsByType[_assetType].push(tokenId);
        rwaOwners[tokenId] = _owner;
        
        emit RWARegistered(tokenId, _assetType, _name, _valuation);
        return tokenId;
    }
    
    /**
     * @dev Update RWA valuation (e.g., after appraisal or market change)
     */
    function updateValuation(uint256 tokenId, uint256 newValuation) external onlyOwner {
        require(rwas[tokenId].isActive, "RWA not active");
        rwas[tokenId].valuation = newValuation;
        rwas[tokenId].updatedAt = block.timestamp;
        
        emit RWAUpdated(tokenId, newValuation);
    }
    
    /**
     * @dev Deactivate an RWA (e.g., asset sold or redeemed)
     */
    function deactivateRWA(uint256 tokenId) external onlyOwner {
        rwas[tokenId].isActive = false;
        rwas[tokenId].updatedAt = block.timestamp;
        
        emit RWADeactivated(tokenId);
    }
    
    /**
     * @dev Get all RWAs of a specific type
     */
    function getRWAsByType(AssetType _assetType) external view returns (uint256[] memory) {
        return assetsByType[_assetType];
    }
    
    /**
     * @dev Get RWA details with current price from oracle (if applicable)
     */
    function getRWAWithPrice(uint256 tokenId) external view returns (
        RWAMetadata memory rwa,
        uint256 currentPrice
    ) {
        rwa = rwas[tokenId];
        
        // If price oracle exists (for commodities), fetch current price
        if (rwa.priceOracle != address(0)) {
            // Chainlink price feed interface
            try AggregatorV3Interface(rwa.priceOracle).latestRoundData() returns (
                uint80,
                int256 price,
                uint256,
                uint256,
                uint80
            ) {
                currentPrice = uint256(price);
            } catch {
                currentPrice = rwa.valuation; // Fallback to stored valuation
            }
        } else {
            currentPrice = rwa.valuation;
        }
        
        return (rwa, currentPrice);
    }
    
    /**
     * @dev Get total number of registered RWAs
     */
    function totalRWAs() external view returns (uint256) {
        return _nextTokenId - 1;
    }
    
    /**
     * @dev Check if token exists and is active
     */
    function isRWAActive(uint256 tokenId) external view returns (bool) {
        return rwas[tokenId].isActive && rwaOwners[tokenId] != address(0);
    }
    
    /**
     * @dev Get owner of RWA token
     */
    function ownerOf(uint256 tokenId) external view returns (address) {
        return rwaOwners[tokenId];
    }
}

/**
 * @dev Chainlink Price Feed Interface
 */
interface AggregatorV3Interface {
    function latestRoundData() external view returns (
        uint80 roundId,
        int256 answer,
        uint256 startedAt,
        uint256 updatedAt,
        uint80 answeredInRound
    );
}
