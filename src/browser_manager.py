"""Browser management using Playwright."""

import os
from playwright.sync_api import sync_playwright


class BrowserManager:
    """Manage Playwright browser instance with persistent profile."""

    def __init__(self, headless=False, profile_dir=None):
        """Initialize browser manager.

        Args:
            headless: Whether to run browser in headless mode (default: False for visible browser)
            profile_dir: Directory to store browser profile data. If None, uses default location.
        """
        self.headless = headless
        self.playwright = None
        self.context = None
        self.page = None

        # Set up profile directory for persistent session
        if profile_dir is None:
            # Use project directory for profile storage
            src_dir = os.path.dirname(os.path.abspath(__file__))
            project_root = os.path.dirname(src_dir)
            self.profile_dir = os.path.join(project_root, '.browser_profile')
        else:
            self.profile_dir = profile_dir

    def start(self):
        """Start browser with persistent context and create a new page.

        Returns:
            Playwright Page object
        """
        self.playwright = sync_playwright().start()

        # Launch persistent context (saves cookies and session between runs)
        self.context = self.playwright.chromium.launch_persistent_context(
            self.profile_dir,
            headless=self.headless,
            slow_mo=500,  # Slow down actions by 500ms for visibility
            viewport={'width': 1920, 'height': 1080},
            user_agent='Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36',
            # Additional settings for better compatibility
            args=['--disable-blink-features=AutomationControlled']
        )

        # Get the first page (persistent context creates one automatically)
        if len(self.context.pages) > 0:
            self.page = self.context.pages[0]
        else:
            self.page = self.context.new_page()

        return self.page

    def close(self):
        """Close browser and cleanup resources. Profile data is preserved."""
        if self.context:
            self.context.close()
        if self.playwright:
            self.playwright.stop()

    def __enter__(self):
        """Context manager entry."""
        return self.start()

    def __exit__(self, exc_type, exc_val, exc_tb):
        """Context manager exit."""
        self.close()
