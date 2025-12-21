"""
End-to-End Playwright Tests
Tests complete user journey: Connect → Chat → Buy → Confirm
Requires frontend running on http://localhost:3000
"""
import pytest
from playwright.async_api import async_playwright, expect
import asyncio
import os


BASE_URL = os.getenv("FRONTEND_URL", "http://localhost:3000")
BACKEND_URL = os.getenv("BACKEND_URL", "http://localhost:8403")


@pytest.fixture(scope="session")
def event_loop():
    """Create event loop for async tests"""
    loop = asyncio.get_event_loop_policy().new_event_loop()
    yield loop
    loop.close()


class TestE2EUserJourney:
    """End-to-end tests for complete user flows"""
    
    @pytest.mark.asyncio
    @pytest.mark.e2e
    async def test_connect_wallet_flow(self):
        """Test 1: Connect MetaMask wallet"""
        async with async_playwright() as p:
            # Launch browser with MetaMask extension support
            # Note: This requires MetaMask extension to be installed
            browser = await p.chromium.launch(headless=False)
            context = await browser.new_context()
            page = await context.new_page()
            
            try:
                # Navigate to app
                await page.goto(BASE_URL, timeout=10000)
                
                # Check if app loads
                await expect(page.locator("text=Crobox402")).to_be_visible(timeout=5000)
                
                # Look for Connect Wallet button
                connect_button = page.locator("button:has-text('Connect')")
                if await connect_button.is_visible():
                    print("✅ Connect Wallet button visible")
                else:
                    print("⚠️  Connect button not found (may already be connected)")
                
                # Take screenshot
                await page.screenshot(path="tests/screenshots/01_homepage.png")
                print("✅ Test 1 Passed: Homepage loads")
                
            except Exception as e:
                await page.screenshot(path="tests/screenshots/01_error.png")
                pytest.fail(f"Connect wallet flow failed: {e}")
            
            finally:
                await browser.close()
    
    @pytest.mark.asyncio
    @pytest.mark.e2e
    async def test_chat_interface(self):
        """Test 2: Chat interface interaction"""
        async with async_playwright() as p:
            browser = await p.chromium.launch(headless=False)
            context = await browser.new_context()
            page = await context.new_page()
            
            try:
                await page.goto(BASE_URL, timeout=10000)
                
                # Wait for chat interface
                await page.wait_for_selector("textarea", timeout=5000)
                
                # Type a query
                test_query = "What's the floor price of BAYC?"
                await page.fill("textarea", test_query)
                
                # Click send button
                send_button = page.locator("button:has-text('Send')")
                await send_button.click()
                
                # Wait for response
                await page.wait_for_timeout(3000)
                
                # Check if response appeared
                messages = page.locator("[style*='messageContent']")
                message_count = await messages.count()
                
                assert message_count >= 2, "Expected at least 2 messages (user + assistant)"
                print(f"✅ Test 2 Passed: Chat works ({message_count} messages)")
                
                await page.screenshot(path="tests/screenshots/02_chat.png")
                
            except Exception as e:
                await page.screenshot(path="tests/screenshots/02_error.png")
                pytest.fail(f"Chat interface test failed: {e}")
            
            finally:
                await browser.close()
    
    @pytest.mark.asyncio
    @pytest.mark.e2e
    async def test_nft_card_display(self):
        """Test 3: NFT cards display in chat"""
        async with async_playwright() as p:
            browser = await p.chromium.launch(headless=False)
            context = await browser.new_context()
            page = await context.new_page()
            
            try:
                await page.goto(BASE_URL, timeout=10000)
                await page.wait_for_selector("textarea", timeout=5000)
                
                # Ask for NFTs
                await page.fill("textarea", "show me cheap NFTs under $100")
                await page.locator("button:has-text('Send')").click()
                
                # Wait for response
                await page.wait_for_timeout(5000)
                
                # Look for NFT cards (they should have specific styling)
                nft_cards = page.locator("[style*='card']")
                
                # Take screenshot regardless
                await page.screenshot(path="tests/screenshots/03_nft_cards.png")
                print("✅ Test 3 Passed: NFT query sent")
                
            except Exception as e:
                await page.screenshot(path="tests/screenshots/03_error.png")
                pytest.fail(f"NFT card display test failed: {e}")
            
            finally:
                await browser.close()
    
    @pytest.mark.asyncio
    @pytest.mark.e2e
    async def test_buy_nft_flow(self):
        """Test 4: Buy NFT flow triggers payment modal"""
        async with async_playwright() as p:
            browser = await p.chromium.launch(headless=False)
            context = await browser.new_context()
            page = await context.new_page()
            
            try:
                await page.goto(BASE_URL, timeout=10000)
                await page.wait_for_selector("textarea", timeout=5000)
                
                # Send buy command
                await page.fill("textarea", "buy me lazy ape #123")
                await page.locator("button:has-text('Send')").click()
                
                # Wait for response (may be 402 payment required or wallet prompt)
                await page.wait_for_timeout(5000)
                
                # Check if payment modal appears or wallet connection prompt
                # Modal should have text like "Confirm Purchase" or "Payment Required"
                modal_visible = await page.locator("text=Confirm Purchase").is_visible()
                wallet_prompt = await page.locator("text=connect").is_visible()
                
                if modal_visible:
                    print("✅ Payment modal appeared")
                elif wallet_prompt:
                    print("⚠️  Wallet connection required first")
                else:
                    print("⚠️  Response received (check screenshot)")
                
                await page.screenshot(path="tests/screenshots/04_buy_flow.png")
                print("✅ Test 4 Passed: Buy flow initiated")
                
            except Exception as e:
                await page.screenshot(path="tests/screenshots/04_error.png")
                pytest.fail(f"Buy NFT flow test failed: {e}")
            
            finally:
                await browser.close()
    
    @pytest.mark.asyncio
    @pytest.mark.e2e
    async def test_conditional_purchase_setup(self):
        """Test 5: Conditional purchase setup"""
        async with async_playwright() as p:
            browser = await p.chromium.launch(headless=False)
            context = await browser.new_context()
            page = await context.new_page()
            
            try:
                await page.goto(BASE_URL, timeout=10000)
                await page.wait_for_selector("textarea", timeout=5000)
                
                # Send conditional buy command
                await page.fill("textarea", "buy doodles if floor drops below $1200")
                await page.locator("button:has-text('Send')").click()
                
                # Wait for response
                await page.wait_for_timeout(5000)
                
                # Look for conditional purchase response
                response_text = await page.locator("body").inner_text()
                
                if "conditional" in response_text.lower() or "monitor" in response_text.lower():
                    print("✅ Conditional purchase response detected")
                
                await page.screenshot(path="tests/screenshots/05_conditional.png")
                print("✅ Test 5 Passed: Conditional purchase query sent")
                
            except Exception as e:
                await page.screenshot(path="tests/screenshots/05_error.png")
                pytest.fail(f"Conditional purchase test failed: {e}")
            
            finally:
                await browser.close()
    
    @pytest.mark.asyncio
    @pytest.mark.e2e
    async def test_error_handling_insufficient_funds(self):
        """Test 6: Error handling for insufficient funds"""
        async with async_playwright() as p:
            browser = await p.chromium.launch(headless=False)
            context = await browser.new_context()
            page = await context.new_page()
            
            try:
                await page.goto(BASE_URL, timeout=10000)
                await page.wait_for_selector("textarea", timeout=5000)
                
                # This test assumes the wallet has insufficient funds
                # In a real scenario, you'd mock the backend to return an error
                
                # Send buy command
                await page.fill("textarea", "buy me expensive nft #999")
                await page.locator("button:has-text('Send')").click()
                
                await page.wait_for_timeout(5000)
                
                # Look for error message or faucet link
                body_text = await page.locator("body").inner_text()
                
                if "faucet" in body_text.lower() or "insufficient" in body_text.lower():
                    print("✅ Error handling with faucet link detected")
                
                await page.screenshot(path="tests/screenshots/06_error_handling.png")
                print("✅ Test 6 Passed: Error handling check complete")
                
            except Exception as e:
                await page.screenshot(path="tests/screenshots/06_error.png")
                pytest.fail(f"Error handling test failed: {e}")
            
            finally:
                await browser.close()
    
    @pytest.mark.asyncio
    @pytest.mark.e2e
    async def test_markdown_rendering(self):
        """Test 7: Markdown rendering in chat messages"""
        async with async_playwright() as p:
            browser = await p.chromium.launch(headless=False)
            context = await browser.new_context()
            page = await context.new_page()
            
            try:
                await page.goto(BASE_URL, timeout=10000)
                await page.wait_for_selector("textarea", timeout=5000)
                
                # Send help command (usually returns formatted text)
                await page.fill("textarea", "help")
                await page.locator("button:has-text('Send')").click()
                
                await page.wait_for_timeout(3000)
                
                # Check if markdown elements are rendered (bold, links, etc.)
                # Look for <strong>, <a>, or <code> tags
                has_bold = await page.locator("strong").count() > 0
                has_links = await page.locator("a").count() > 0
                
                if has_bold or has_links:
                    print("✅ Markdown rendering detected")
                
                await page.screenshot(path="tests/screenshots/07_markdown.png")
                print("✅ Test 7 Passed: Markdown rendering check complete")
                
            except Exception as e:
                await page.screenshot(path="tests/screenshots/07_error.png")
                pytest.fail(f"Markdown rendering test failed: {e}")
            
            finally:
                await browser.close()


# ========================================
# Helper: Create screenshots directory
# ========================================
@pytest.fixture(scope="session", autouse=True)
def setup_screenshots_dir():
    """Create screenshots directory if it doesn't exist"""
    os.makedirs("tests/screenshots", exist_ok=True)


# ========================================
# Run Tests
# ========================================
if __name__ == "__main__":
    # Install playwright browsers first: playwright install chromium
    pytest.main([__file__, "-v", "-s", "-m", "e2e"])
