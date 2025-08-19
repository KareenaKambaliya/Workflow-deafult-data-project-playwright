import os
import asyncio
from playwright.async_api import async_playwright
from dotenv import load_dotenv  # <-- Add this line
from helpers import PlaywrightHelpers

# Add this line to load variables from the .env file
load_dotenv()

class LoginAutomation:
    def __init__(self):
        self.browser = None
        self.context = None
        self.page = None
        self.config = {
            'url': os.getenv('LOGIN_URL'),
            'email': os.getenv('LOGIN_EMAIL'),
            'password': os.getenv('LOGIN_PASSWORD'),
            'browser_type': os.getenv('BROWSER'),
            'headless': os.getenv('HEADLESS').lower() == 'true',
            'slow_mo': int(os.getenv('SLOW_MO')),
            'timeout': int(os.getenv('TIMEOUT'))
        }

        if not all([self.config['url'], self.config['email'], self.config['password']]):
            raise ValueError('Missing required environment variables: LOGIN_URL, LOGIN_EMAIL, LOGIN_PASSWORD')

        print('🔧 Configuration loaded:')
        print(f"   URL: {self.config['url']}")
        print(f"   Email: {self.config['email']}")
        print(f"   Browser: {self.config['browser_type']}")
        print(f"   Headless: {self.config['headless']}")

    async def init(self):
        print('\n🚀 Initializing Playwright...')
        p = await async_playwright().start()
        
        browser_type = getattr(p, self.config['browser_type'])
        self.browser = await browser_type.launch(
            headless=self.config['headless'],
            slow_mo=self.config['slow_mo'],
            args=['--start-maximized', '--disable-web-security', '--disable-dev-shm-usage']
        )
        
        self.context = await self.browser.new_context(
            viewport={'width': 1920, 'height': 1080}
        )
        
        self.page = await self.context.new_page()
        self.page.set_default_timeout(self.config['timeout'])

        self.page.on('console', lambda msg: print(f"🔥 Browser console error: {msg.text}") if msg.type == 'error' else None)

        print('✅ Browser initialized successfully')

    async def navigate_to_login(self):
        print(f"\n🔗 Navigating to: {self.config['url']}")
        try:
            response = await self.page.goto(self.config['url'], wait_until='domcontentloaded', timeout=self.config['timeout'])
            if response and not response.ok:
                print(f"⚠️ Server responded with status: {response.status}")
            
            await PlaywrightHelpers.wait_for_page_load(self.page)
            await PlaywrightHelpers.take_screenshot(self.page, '01-initial-page', 'Initial page load')
            await PlaywrightHelpers.log_page_info(self.page)
            print('✅ Successfully navigated to login page')
            return True
        except Exception as e:
            print(f"❌ Navigation failed: {e}")
            await PlaywrightHelpers.take_screenshot(self.page, 'navigation-error', 'Navigation error')
            return False

    async def perform_login(self):
        print('\n🔐 Starting login process...')
        try:
            await self.page.wait_for_timeout(2000)
            
            email_selectors = [
                'input[type="email"]', 'input[name="email"]', 'input[name="username"]',
                'input[name="user"]', '#email', '#username', '#user', '.email-input',
                '[placeholder*="email" i]', '[placeholder*="username" i]'
            ]
            email_field = await PlaywrightHelpers.find_element_with_multiple_selectors(self.page, email_selectors, 'email field')
            if not email_field:
                raise Exception('Email field not found with any selector')

            await email_field.clear()
            await email_field.fill(self.config['email'])
            await self.page.wait_for_timeout(500)
            print('✅ Email filled successfully')

            password_selectors = [
                'input[type="password"]', 'input[name="password"]', 'input[name="pwd"]',
                '#password', '#pwd', '.password-input', '[placeholder*="password" i]'
            ]
            password_field = await PlaywrightHelpers.find_element_with_multiple_selectors(self.page, password_selectors, 'password field')
            if not password_field:
                raise Exception('Password field not found with any selector')

            await password_field.clear()
            await password_field.fill(self.config['password'])
            await self.page.wait_for_timeout(500)
            print('✅ Password filled successfully')

            await PlaywrightHelpers.take_screenshot(self.page, '02-form-filled', 'Form filled with credentials')
            await self.submit_login_form()
            return True
        except Exception as e:
            print(f"❌ Login process failed: {e}")
            await PlaywrightHelpers.take_screenshot(self.page, 'login-error', 'Login error')
            errors = await PlaywrightHelpers.check_for_login_errors(self.page)
            if errors:
                print('🔍 Detected error messages:')
                for error in errors:
                    print(f"   - {error['text']} ({error['selector']})")
            return False

    async def submit_login_form(self):
        print('\n📤 Submitting login form...')
        submit_selectors = [
            'button[type="submit"]', 'input[type="submit"]', 'button:has-text("Sign In")',
            'button:has-text("Login")', 'button:has-text("Log In")', 'button:has-text("Submit")',
            '.login-btn', '.signin-btn', '.submit-btn', '#login-btn', '#signin-btn',
            '#submit-btn', '[value="Login"]', '[value="Sign In"]'
        ]
        submit_success = await PlaywrightHelpers.smart_click(self.page, submit_selectors, 'submit button')
        if not submit_success:
            print('⚡ Trying Enter key as fallback...')
            await self.page.keyboard.press('Enter')

        await self.page.wait_for_timeout(2000)

        errors = await PlaywrightHelpers.check_for_login_errors(self.page)
        if errors:
            print('❌ Login errors detected:')
            for error in errors:
                print(f"   - {error['text']}")
            await PlaywrightHelpers.take_screenshot(self.page, '03-login-errors', 'Login errors detected')
            return False

        success = await PlaywrightHelpers.wait_for_login_success(self.page, self.config['timeout'])
        if success:
            print('🎉 Login successful!')
            await PlaywrightHelpers.take_screenshot(self.page, '04-login-success', 'Successful login')
            await PlaywrightHelpers.log_page_info(self.page)
        else:
            print('⚠️ Login result uncertain')
            await PlaywrightHelpers.take_screenshot(self.page, '05-login-uncertain', 'Uncertain login result')
            await PlaywrightHelpers.log_page_info(self.page)

        return success

    async def cleanup(self):
        try:
            if self.context:
                await self.context.close()
            if self.browser:
                await self.browser.close()
                print('🧹 Browser closed successfully')
        except Exception as e:
            print(f"Error during cleanup: {e}")

    async def run(self):
        print('🎬 Starting Login Automation\n')
        print('=' * 50)
        try:
            PlaywrightHelpers.create_directory_if_not_exists('./screenshots')
            await self.init()
            nav_success = await self.navigate_to_login()
            if not nav_success:
                raise Exception('Failed to navigate to login page')
            login_success = await self.perform_login()
            
            print('\n' + '=' * 50)
            if login_success:
                print('🎉 AUTOMATION COMPLETED SUCCESSFULLY!')
                print('✅ You are now logged in')
                if not self.config['headless']:
                    print('\n💡 Browser will remain open for 30 seconds for inspection')
                    await self.page.wait_for_timeout(30000)
            else:
                print('⚠️ AUTOMATION COMPLETED WITH ISSUES')
                print('🔍 Please check the screenshots and browser for more details')
                if not self.config['headless']:
                    print('\n💡 Browser will remain open for 60 seconds for debugging')
                    await self.page.wait_for_timeout(60000)
            return login_success
        except Exception as e:
            print(f"\n❌ AUTOMATION FAILED: {e}")
            if self.page:
                await PlaywrightHelpers.take_screenshot(self.page, 'critical-error', 'Critical error')
            return False
        finally:
            await self.cleanup()

async def main():
    automation = LoginAutomation()
    success = await automation.run()
    exit(0 if success else 1)

if __name__ == '__main__':
    asyncio.run(main())