import os
import asyncio
from datetime import datetime
from playwright.async_api import Page, Locator

class PlaywrightHelpers:
    @staticmethod
    def create_directory_if_not_exists(dir_path):
        if not os.path.exists(dir_path):
            os.makedirs(dir_path, exist_ok=True)
            print(f"📁 Created directory: {dir_path}")

    @staticmethod
    async def take_screenshot(page: Page, filename: str, description: str = ''):
        try:
            screenshots_dir = os.path.join(os.getcwd(), 'screenshots')
            PlaywrightHelpers.create_directory_if_not_exists(screenshots_dir)
            timestamp = datetime.now().isoformat().replace(':', '-').replace('.', '-')
            screenshot_path = os.path.join(screenshots_dir, f"{timestamp}-{filename}.png")
            await page.screenshot(path=screenshot_path, full_page=True)
            print(f"📸 Screenshot saved: {os.path.basename(screenshot_path)} - {description}")
            return screenshot_path
        except Exception as e:
            print(f"❌ Failed to take screenshot: {e}")
            return None

    @staticmethod
    async def find_element_with_multiple_selectors(page: Page, selectors: list, element_name: str) -> Locator | None:
        print(f"🔍 Looking for {element_name}...")
        for selector in selectors:
            try:
                locator = page.locator(selector).first
                is_visible = await locator.is_visible(timeout=2000)
                if is_visible:
                    print(f"✅ Found {element_name} with selector: {selector}")
                    return locator
            except Exception:
                continue
        print(f"❌ Could not find {element_name} with any of these selectors: {selectors}")
        return None

    @staticmethod
    async def wait_for_login_success(page: Page, timeout: int = 15000) -> bool:
        print('🔍 Checking for login success indicators...')
        url_patterns = ['dashboard', 'home', 'main', 'profile', 'welcome', 'app']
        element_selectors = [
            '.dashboard', '.welcome', '[data-testid="dashboard"]', '.user-profile',
            '.main-content', '.app-container', '.nav-user', '.logout', '.user-menu'
        ]

        try:
            current_url = page.url
            if any(pattern in current_url.lower() for pattern in url_patterns):
                print(f"✅ Login success detected by URL: {current_url}")
                return True

            tasks = [
                page.wait_for_url(lambda url: any(pattern in url.lower() for pattern in url_patterns), timeout=timeout),
                page.wait_for_selector('|'.join(element_selectors), timeout=timeout)
            ]
            
            done, pending = await asyncio.wait(tasks, timeout=timeout, return_when=asyncio.FIRST_COMPLETED)
            
            for task in pending:
                task.cancel()
            
            if not done:
                raise asyncio.TimeoutError("Login success timeout")
            
            result = done.pop().result()
            if isinstance(result, str):
                print(f"✅ Login success detected by URL: {result}")
            else:
                print(f"✅ Login success detected by element: {result.text_content()}")
            return True
        except Exception as e:
            print(f"⚠️ Login success detection inconclusive: {e}")
            current_url = page.url.lower()
            if not any(keyword in current_url for keyword in ['login', 'signin', 'auth']):
                print('✅ Login likely successful (no longer on login page)')
                return True
            return False

    @staticmethod
    async def check_for_login_errors(page: Page) -> list:
        error_selectors = [
            '.error', '.error-message', '.alert-danger', '.invalid-feedback',
            '[role="alert"]', '.text-danger', '.field-error', '.form-error',
            '.login-error', '.auth-error'
        ]
        errors = []
        for selector in error_selectors:
            try:
                locators = page.locator(selector)
                count = await locators.count()
                for i in range(count):
                    element = locators.nth(i)
                    if await element.is_visible(timeout=1000):
                        text = await element.text_content()
                        if text and text.strip():
                            errors.append({'selector': selector, 'text': text.strip()})
            except Exception:
                continue
        return errors

    @staticmethod
    async def wait_for_page_load(page: Page, timeout: int = 30000):
        try:
            await page.wait_for_load_state('domcontentloaded', timeout=timeout)
            await page.wait_for_load_state('networkidle', timeout=min(timeout, 10000))
            print('✅ Page loaded successfully')
            return True
        except Exception:
            print('⚠️ Page load timeout, continuing anyway')
            return False

    @staticmethod
    async def smart_click(page: Page, selectors: list, element_name: str) -> bool:
        element = await PlaywrightHelpers.find_element_with_multiple_selectors(page, selectors, element_name)
        if element:
            try:
                await element.scroll_into_view_if_needed()
                await page.wait_for_timeout(500)
                await element.click()
                print(f"✅ Successfully clicked {element_name}")
                return True
            except Exception as e:
                print(f"⚠️ Regular click failed, trying force click: {e}")
                try:
                    await element.click(force=True)
                    print(f"✅ Force click successful for {element_name}")
                    return True
                except Exception as force_error:
                    print(f"❌ Force click also failed: {force_error}")
                    return False
        return False

    @staticmethod
    async def log_page_info(page: Page):
        try:
            url = page.url
            title = await page.title()
            print(f"📄 Current page: {title} ({url})")
        except Exception as e:
            print(f"❌ Could not get page info: {e}")