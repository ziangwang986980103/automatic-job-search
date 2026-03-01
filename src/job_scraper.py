"""LinkedIn job scraping and automation logic."""

import re
import time
import random
import logging


# Configure logging
logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(levelname)s - %(message)s')
logger = logging.getLogger(__name__)


class LinkedInJobScraper:
    """Scrape and filter LinkedIn job postings."""

    # LinkedIn element selectors (with fallbacks)
    SELECTORS = {
        'job_card': [
            'div.job-card-container',
            'li.jobs-search-results__list-item',
            'div[data-job-id]'
        ],
        'job_details': [
            'div.jobs-search__job-details',
            'div[class*="job-details"]'
        ],
        'show_more': [
            'button[aria-label*="Show more"]',
            'button:has-text("Show more")',
            'button.jobs-description__footer-button'
        ],
        'description': [
            'div.jobs-description__content',
            'div[class*="jobs-description"]',
            'article.jobs-description'
        ],
        'save_button': [
            'div.jobs-search__job-details button[class*="jobs-save-button"]',
            'div[class*="job-details"] button[class*="jobs-save-button"]',
            'button[aria-label*="Save"]'
        ],
        'next_button': [
            'button[aria-label="View next page"]',
            'button:has-text("Next")'
        ],
        'job_title': [
            '.job-details-jobs-unified-top-card__job-title',
            'h2.job-details-jobs-unified-top-card__job-title',
            'h1.job-details-jobs-unified-top-card__job-title',
            'h2.t-24',
            'h1[class*="job-title"]',
            'h2[class*="job-title"]'
        ],
        'company_name': [
            '.job-details-jobs-unified-top-card__company-name',
            'a.job-details-jobs-unified-top-card__company-name',
            'a[class*="company-name"]',
            'a[href*="/company/"]'
        ],
        'applicants': [
            'span.tvm__text:has-text("applicant")',
            'span:has-text("applicant")',
            '.job-details-jobs-unified-top-card__applicant-count',
            '[class*="applicant"]'
        ]
    }

    def __init__(self, page, keyword_matcher, storage, resume_scorer=None):
        """Initialize scraper.

        Args:
            page: Playwright Page object
            keyword_matcher: KeywordMatcher instance
            storage: JobStorage instance
            resume_scorer: Optional ResumeScorer instance for AI match scoring
        """
        self.page = page
        self.keyword_matcher = keyword_matcher
        self.storage = storage
        self.resume_scorer = resume_scorer

    def process_search_query(self, search_url, query_name, max_pages=10):
        """Process all jobs for a single search query.

        Args:
            search_url: LinkedIn search URL
            query_name: Name of the search query (for logging)
            max_pages: Maximum number of pages to process

        Returns:
            Tuple of (total_reviewed, total_saved)
        """
        logger.info(f"Processing query: '{query_name}'")

        # Navigate to search results
        logger.info(f"  Navigating to: {search_url}")
        self.page.goto(search_url, wait_until='domcontentloaded')

        # Wait for job cards to appear (more reliable than networkidle)
        logger.info("  Waiting for job listings to load...")
        try:
            # Try primary selector
            self.page.wait_for_selector(
                self.SELECTORS['job_card'][0],
                timeout=15000,
                state='visible'
            )
            logger.info("  Job listings loaded successfully")
        except Exception as e:
            # Try fallback selectors
            logger.warning(f"  Primary selector timed out, trying fallback...")
            selector_found = False
            for selector in self.SELECTORS['job_card'][1:]:
                try:
                    self.page.wait_for_selector(selector, timeout=10000, state='visible')
                    logger.info(f"  Found jobs using fallback selector: {selector}")
                    selector_found = True
                    break
                except Exception:
                    continue

            if not selector_found:
                logger.error("  Could not find job listings. Page might require login or have no results.")
                logger.error(f"  Current URL: {self.page.url}")
                # Continue anyway to let _process_page handle it gracefully

        time.sleep(1.2)  # Additional wait for dynamic content

        total_reviewed = 0
        total_saved = 0
        page_num = 1

        while page_num <= max_pages:
            logger.info(f"  Page {page_num}...")

            # Process current page
            reviewed, saved = self._process_page(query_name)
            total_reviewed += reviewed
            total_saved += saved

            logger.info(f"  Page {page_num}: Reviewed {reviewed} jobs, saved {saved} jobs")

            # Try to go to next page
            if not self._go_to_next_page():
                logger.info("  No more pages available")
                break

            page_num += 1
            time.sleep(random.uniform(0.5, 1.2))  # Delay between pages

        return total_reviewed, total_saved

    def _process_page(self, query_name):
        """Process all jobs on current page.

        Args:
            query_name: Name of the search query

        Returns:
            Tuple of (reviewed_count, saved_count)
        """
        reviewed = 0
        saved = 0

        try:
            # Wait for job cards to load - try all selectors with fallback
            working_selector = None
            for selector in self.SELECTORS['job_card']:
                try:
                    self.page.wait_for_selector(selector, timeout=5000, state='visible')
                    working_selector = selector
                    logger.info(f"    Using job card selector: {selector}")
                    break
                except Exception:
                    continue

            if not working_selector:
                logger.error("    No job cards found with any selector")
                return 0, 0

            # Scroll the job list to load all jobs (LinkedIn lazy-loads them)
            logger.info("    Scrolling to load all jobs...")
            try:
                # Find the job list container to hover over
                job_list_container = self.page.locator('div.scaffold-layout__list').first

                if job_list_container.is_visible(timeout=3000):
                    # Hover over the job list to position mouse there
                    job_list_container.hover()
                    time.sleep(0.3)

                    # Get initial job count
                    initial_count = len(self.page.locator(working_selector).all())
                    logger.info(f"    Initial job count: {initial_count}")

                    # Use mouse wheel to scroll down the job list
                    for i in range(7):
                        # Simulate mouse wheel scroll (delta_y positive = scroll down)
                        self.page.mouse.wheel(0, 500)
                        time.sleep(0.5)  # Wait for jobs to load

                        # Log job count after each scroll
                        current_count = len(self.page.locator(working_selector).all())
                        logger.info(f"    Scroll {i+1}: {current_count} jobs visible")

                    # Scroll back to top using mouse wheel
                    for _ in range(4):
                        self.page.mouse.wheel(0, -2500)
                        time.sleep(0.1)
                    time.sleep(0.5)
                    logger.info("    Successfully scrolled job list")
                else:
                    logger.warning("    Job list container not visible")

            except Exception as e:
                logger.warning(f"    Could not scroll: {e}")
                # Continue anyway with whatever jobs are loaded

            # Get all job cards after scrolling
            job_cards = self.page.locator(working_selector).all()
            total_jobs = len(job_cards)

            logger.info(f"    Found {total_jobs} jobs on this page after scrolling")

            for index in range(total_jobs):
                try:
                    # Re-locate job cards to avoid stale elements
                    current_cards = self.page.locator(working_selector).all()
                    if index >= len(current_cards):
                        logger.warning(f"    Job {index + 1}: Card no longer available")
                        continue

                    card = current_cards[index]

                    # Scroll into view
                    card.scroll_into_view_if_needed()
                    time.sleep(0.5)

                    # Extract title from job card first (before clicking)
                    try:
                        card_title = card.locator('a[class*="job-card-list__title"], strong, [class*="title"]').first.inner_text(timeout=2000)
                        card_title = card_title.strip()
                    except Exception:
                        card_title = None

                    # Check title filter before clicking
                    if card_title and self.keyword_matcher.should_exclude_title(card_title):
                        logger.info(f"    Job {index + 1}: SKIPPED - {card_title} (excluded title)")
                        continue

                    # Click job card to load details
                    card.click()
                    time.sleep(random.uniform(0.3, 0.6))

                    # Wait for details panel
                    self.page.wait_for_selector(self.SELECTORS['job_details'][0], timeout=5000)

                    # Try to expand description
                    self._try_expand_description()

                    # Extract job data
                    job_data = self._extract_job_data(query_name)

                    if not job_data:
                        logger.warning(f"    Job {index + 1}: Failed to extract data")
                        continue

                    reviewed += 1

                    # Analyze description - returns True if job should be saved
                    should_save = self.keyword_matcher.analyze_job_description(job_data['description'])

                    # If meets criteria, save
                    if should_save:
                        if not self.storage.is_duplicate(job_data['job_id']):
                            # Score against resume if available
                            if self.resume_scorer and self.resume_scorer.is_available():
                                logger.info(f"    Job {index + 1}: Scoring against resume...")
                                score = self.resume_scorer.score_job(
                                    job_data['description'],
                                    job_title=job_data['job_title'],
                                    company=job_data['company']
                                )
                                job_data['match_score'] = score if score is not None else ''
                                if score is not None:
                                    logger.info(f"    Job {index + 1}: Match score = {score}/100")
                            else:
                                job_data['match_score'] = ''

                            success = self._save_job(job_data)
                            if success:
                                saved += 1
                                logger.info(f"    Job {index + 1}: SAVED - {job_data['job_title']} (ID: {job_data['job_id']})")
                            else:
                                logger.warning(f"    Job {index + 1}: SAVE FAILED - {job_data['job_title']} (ID: {job_data['job_id']})")
                        else:
                            logger.info(f"    Job {index + 1}: Already saved (duplicate) - {job_data['job_title']} (ID: {job_data['job_id']})")
                    else:
                        logger.info(f"    Job {index + 1}: SKIPPED - {job_data['job_title']} (requires work auth or excessive experience)")

                    # Random delay between jobs
                    time.sleep(random.uniform(0.3, 0.6))

                except Exception as e:
                    logger.error(f"    Job {index + 1}: Error - {str(e)}")
                    continue

        except Exception as e:
            logger.error(f"  Error processing page: {str(e)}")

        return reviewed, saved

    def _try_expand_description(self):
        """Try to click 'Show more' button if it exists."""
        try:
            show_more = self.page.locator(self.SELECTORS['show_more'][0]).first
            if show_more.is_visible(timeout=2000):
                show_more.click()
                time.sleep(0.5)
        except Exception:
            pass  # Button doesn't exist or already expanded

    def _extract_job_data(self, query_name):
        """Extract job metadata from details panel.

        Args:
            query_name: Name of the search query

        Returns:
            Dictionary with job data, or None if extraction fails
        """
        try:
            # Extract job ID - try multiple methods
            job_url = self.page.url
            job_id = None

            # Method 1: Check URL for currentJobId parameter
            if 'currentJobId=' in job_url:
                match = re.search(r'currentJobId=(\d+)', job_url)
                if match:
                    job_id = match.group(1)

            # Method 2: Look for job ID in the job details panel link
            if not job_id:
                try:
                    job_link = self.page.locator('a[href*="/jobs/view/"]').first
                    if job_link.is_visible(timeout=1000):
                        href = job_link.get_attribute('href')
                        match = re.search(r'/jobs/view/(\d+)', href)
                        if match:
                            job_id = match.group(1)
                except Exception:
                    pass

            # Method 3: Look for data-job-id attribute in job details
            if not job_id:
                try:
                    job_elem = self.page.locator('[data-job-id]').first
                    if job_elem.is_visible(timeout=1000):
                        job_id = job_elem.get_attribute('data-job-id')
                except Exception:
                    pass

            # Fallback: use URL path
            if not job_id:
                job_id = self._extract_job_id_from_url(job_url)

            # Build job URL from ID
            if job_id and job_id.isdigit():
                job_url = f"https://www.linkedin.com/jobs/view/{job_id}/"

            # Extract title - try multiple selectors
            title = None
            for selector in self.SELECTORS['job_title']:
                try:
                    title = self.page.locator(selector).first.inner_text(timeout=2000)
                    if title:
                        break
                except Exception:
                    continue

            if not title:
                raise Exception("Could not find job title with any selector")

            # Extract company - try multiple selectors
            company = None
            for selector in self.SELECTORS['company_name']:
                try:
                    company = self.page.locator(selector).first.inner_text(timeout=2000)
                    if company:
                        break
                except Exception:
                    continue

            if not company:
                company = "Unknown Company"

            # Extract description - try multiple selectors
            description = None
            for selector in self.SELECTORS['description']:
                try:
                    description_elem = self.page.locator(selector).first
                    description = description_elem.inner_text(timeout=3000)
                    if description:
                        break
                except Exception:
                    continue

            if not description:
                description = "Description not available"

            # Extract applicants count - try multiple selectors
            applicants_num = 0
            for selector in self.SELECTORS['applicants']:
                try:
                    applicants_text = self.page.locator(selector).first.inner_text(timeout=2000)
                    if applicants_text:
                        # Extract number from text like "25 applicants" or "Over 100 applicants"
                        match = re.search(r'(\d+)', applicants_text)
                        if match:
                            applicants_num = int(match.group(1))
                        break
                except Exception:
                    continue

            return {
                'job_id': job_id,
                'job_title': title.strip(),
                'company': company.strip(),
                'applicants_num': applicants_num,
                'job_url': job_url,
                'search_query': query_name,
                'description': description
            }

        except Exception as e:
            logger.error(f"      Error extracting job data: {str(e)}")
            return None

    def _extract_job_id_from_url(self, url):
        """Extract job ID from LinkedIn URL.

        Args:
            url: LinkedIn job URL

        Returns:
            Job ID string
        """
        # LinkedIn URLs format: /jobs/view/123456789/
        match = re.search(r'/jobs/view/(\d+)', url)
        if match:
            return match.group(1)

        # Fallback: use full URL as ID
        return url.split('?')[0]

    def _save_job(self, job_data):
        """Click Save button and record to CSV.

        Args:
            job_data: Dictionary with job information

        Returns:
            True if saved successfully, False otherwise
        """
        try:
            # Find Save button
            save_button = self.page.locator(self.SELECTORS['save_button'][0]).first

            # Check if visible and clickable
            if not save_button.is_visible(timeout=3000):
                logger.warning("      Save button not visible")
                return False

            # Check button text to see if already saved
            button_text = save_button.inner_text().lower()
            if 'saved' in button_text or 'unsave' in button_text:
                saved_status = 'already_saved'
                logger.info("      Job already saved on LinkedIn")
            else:
                # Click Save button
                save_button.click()
                time.sleep(0.5)
                saved_status = 'newly_saved'

            # Record to CSV with full description
            csv_data = {
                'job_id': job_data['job_id'],
                'job_title': job_data['job_title'],
                'company': job_data['company'],
                'applicants_num': job_data['applicants_num'],
                'job_url': job_data['job_url'],
                'search_query': job_data['search_query'],
                'description': job_data['description'],
                'saved_status': saved_status,
                'match_score': job_data.get('match_score', '')
            }
            self.storage.save_job(csv_data)

            return True

        except Exception as e:
            logger.error(f"      Error saving job: {str(e)}")
            return False

    def _go_to_next_page(self):
        """Click Next button to go to next page.

        Returns:
            True if successfully navigated to next page, False otherwise
        """
        try:
            # Try multiple selectors for next button
            next_selectors = [
                'button[aria-label="View next page"]',
                'li[data-test-pagination-page-btn].active + li button',  # Next page number after active
                'button:has-text("Next")',
                '.artdeco-pagination__button--next'
            ]

            for selector in next_selectors:
                try:
                    next_button = self.page.locator(selector).first
                    if next_button.is_visible(timeout=2000) and next_button.is_enabled():
                        logger.info(f"    Found next page button with selector: {selector}")
                        next_button.click()
                        time.sleep(1.5)  # Wait for page to load
                        self.page.wait_for_load_state('domcontentloaded')
                        return True
                except Exception:
                    continue

            logger.info("    No next page button found")
            return False

        except Exception as e:
            logger.error(f"    Error navigating to next page: {e}")
            return False
