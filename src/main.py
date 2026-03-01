"""Main entry point for LinkedIn job automation."""

import argparse
import logging
import os
import time
from datetime import datetime
from dotenv import load_dotenv

load_dotenv(os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', '.env'))
from config import load_keywords, get_search_url
from keyword_matcher import KeywordMatcher
from data_storage import JobStorage
from browser_manager import BrowserManager
from job_scraper import LinkedInJobScraper


# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)


def print_banner():
    """Print application banner."""
    print("\n" + "=" * 50)
    print("LinkedIn Job Automation Tool")
    print("=" * 50 + "\n")


def print_summary(stats, storage):
    """Print summary statistics.

    Args:
        stats: Dictionary with statistics
        storage: JobStorage instance
    """
    print("\n" + "=" * 50)
    print("SUMMARY")
    print("=" * 50)
    print(f"Total jobs reviewed: {stats['total_reviewed']}")
    print(f"Total jobs saved: {stats['total_saved']}")
    print()
    print("By search query:")

    for query, query_stats in stats['by_query'].items():
        print(f'  - "{query}": {query_stats["reviewed"]} reviewed, {query_stats["saved"]} saved')

    print()
    print(f"Saved jobs written to: {storage.csv_path}")
    print("=" * 50 + "\n")


def main():
    """Main execution function."""
    # Parse command-line arguments
    # Generate default filename with current date (MM_DD_YYYY format)
    date_str = datetime.now().strftime('%m_%d_%Y')
    default_output = f'data/{date_str}.csv'

    parser = argparse.ArgumentParser(description='Automate LinkedIn job search and filtering')
    parser.add_argument('--config-dir', default='config', help='Configuration directory')
    parser.add_argument('--output', default=default_output, help='Output CSV file path')
    parser.add_argument('--max-pages', type=int, default=10, help='Maximum pages per query')
    parser.add_argument('--headless', action='store_true', help='Run browser in headless mode')
    parser.add_argument('--experience-level', default='junior', choices=['junior', 'mid', 'senior'],
                        help='Experience level for filtering (default: junior)')
    parser.add_argument('--job-type', default='Full-time', choices=['Full-time', 'Internship', 'Both'])
    parser.add_argument('--date-posted', default='past-24h', choices=['past-24h', 'past-week', 'past-month'])
    parser.add_argument('--locations', nargs='+', default=['United States'], help='Locations to search')
    parser.add_argument('--job-titles', nargs='+', default=None, help='Job titles to search (overrides config)')
    parser.add_argument('--sponsorship-required', choices=['true', 'false'], default='true')
    parser.add_argument('--blacklist', nargs='+', default=[], help='Title keywords to exclude')
    parser.add_argument('--resume', default=None, help='Path to resume file for AI match scoring')
    args = parser.parse_args()

    print_banner()

    try:
        # Resolve output path relative to project root if it's relative
        output_path = args.output
        if not os.path.isabs(output_path):
            # Get the directory containing this file (src/)
            src_dir = os.path.dirname(os.path.abspath(__file__))
            # Get project root (one level up from src/)
            project_root = os.path.dirname(src_dir)
            # Resolve output path relative to project root
            output_path = os.path.join(project_root, output_path)

        # 1. Load keywords
        logger.info("Loading configuration...")
        keywords = load_keywords(config_dir=args.config_dir)

        # 2. Initialize keyword matcher
        logger.info("Initializing keyword matcher...")
        keyword_matcher = KeywordMatcher(keywords, experience_level=args.experience_level, sponsorship_required=(args.sponsorship_required == 'true'), title_blacklist=args.blacklist)

        # 3. Initialize storage
        logger.info("Initializing data storage...")
        storage = JobStorage(output_path)

        # 3.5. Initialize resume scorer (optional)
        resume_scorer = None
        if args.resume:
            try:
                from resume_scorer import ResumeScorer
                resume_scorer = ResumeScorer(args.resume)
                if not resume_scorer.is_available():
                    logger.info("Resume loaded but scoring disabled (no ANTHROPIC_API_KEY)")
            except Exception as e:
                logger.warning(f"Could not initialize resume scorer: {e}")
                resume_scorer = None

        # 4. Initialize browser
        logger.info("Starting browser with persistent profile...")
        logger.info("Opening LinkedIn homepage...")

        browser_manager = BrowserManager(headless=args.headless)
        page = browser_manager.start()

        # Navigate to LinkedIn homepage first
        page.goto("https://www.linkedin.com", wait_until='domcontentloaded')

        # Give page time to render (don't wait for networkidle - LinkedIn has continuous network activity)
        time.sleep(3)

        # Check if user needs to log in
        print("\n" + "=" * 50)
        print("IMPORTANT: Please check the browser window")
        print("=" * 50)
        print("If you see a login page:")
        print("  1. Log into LinkedIn in the browser window")
        print("  2. Wait for the homepage to load")
        print("  3. Come back here and press Enter")
        print()
        print("If you're already logged in:")
        print("  1. Just press Enter to continue")
        print("=" * 50)
        input("\nPress Enter when you are logged in and ready to continue...")

        # 5. Initialize scraper
        scraper = LinkedInJobScraper(page, keyword_matcher, storage, resume_scorer=resume_scorer)

        # 6. Initialize statistics
        stats = {
            'total_reviewed': 0,
            'total_saved': 0,
            'by_query': {}
        }

        # 7. Process each search query (across all locations)
        locations = args.locations if args.locations else ['United States']
        queries = args.job_titles

        for query in queries:
            for location in locations:
                search_url = get_search_url(query, experience_level=args.experience_level, job_type=args.job_type, date_posted=args.date_posted, location=location)

                # Process query
                reviewed, saved = scraper.process_search_query(
                        search_url,
                        query,
                        max_pages=args.max_pages
                )

                # Update statistics
                stats['total_reviewed'] += reviewed
                stats['total_saved'] += saved
                stats['by_query'][query] = {
                        'reviewed': reviewed,
                        'saved': saved
                }

        # 8. Print summary
        print_summary(stats, storage)

        # 9. Cleanup
        logger.info("Closing browser...")
        browser_manager.close()

        logger.info("Done!")

    except KeyboardInterrupt:
        logger.info("\nProcess interrupted by user")
    except Exception as e:
        logger.error(f"Error: {str(e)}", exc_info=True)
        return 1

    return 0


if __name__ == '__main__':
    exit(main())
