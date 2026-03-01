# LinkedIn Job Automation Tool

Automated LinkedIn job search and filtering tool that finds entry-level positions and saves jobs that meet your work authorization and visa sponsorship requirements.

## Features

- Searches LinkedIn for entry-level operations and product manager positions
- Filters jobs based on:
  - Work authorization requirements (excludes jobs requiring US work auth)
  - Visa sponsorship availability (includes jobs that provide or don't mention sponsorship)
  - Experience level (1-2 years or no prior experience)
- Automatically saves qualifying jobs on LinkedIn
- Exports job data to CSV for tracking
- Handles pagination to process multiple pages of results

## Requirements

- Python 3.8 or higher
- LinkedIn account (you must be logged in)
- Internet connection

## Installation

1. Clone or download this project

2. Install Python dependencies:
```bash
pip install -r requirements.txt
```

3. Install Playwright browsers:
```bash
playwright install chromium
```

## Configuration

### Search Criteria

Edit `config/search_criteria.json` to customize your job search:

```json
{
  "search_queries": [
    "operations manager new grad",
    "product manager new grad"
  ],
  "location": "United States",
  "date_posted": "past-24h"
}
```

### Keyword Patterns

Edit `config/keywords.json` to customize filtering keywords. The tool uses regex patterns to match:

- **Work authorization requirements** (to exclude): Jobs requiring US work auth
- **Visa sponsorship** (to include): Jobs that provide visa sponsorship
- **Experience level** (to include): Entry-level positions

## Usage

### Basic Usage

1. Log into LinkedIn in your browser first

2. Run the automation tool:
```bash
cd src
python main.py
```

3. When prompted, press Enter to start (ensure you're logged into LinkedIn)

4. The browser will open and begin processing jobs automatically

### Command-Line Options

```bash
# Specify custom configuration directory
python main.py --config-dir /path/to/config

# Specify custom output CSV file
python main.py --output /path/to/output.csv

# Limit number of pages per search query
python main.py --max-pages 5

# Run in headless mode (not recommended - may trigger bot detection)
python main.py --headless
```

### Example Output

```
==================================================
LinkedIn Job Automation Tool
==================================================

Loading configuration...
Initializing keyword matcher...
Initializing data storage...
Starting browser...
NOTE: Please ensure you are logged into LinkedIn before proceeding.
Press Enter when you are ready to continue...

Processing query: 'operations manager new grad'
  Page 1...
    Found 25 jobs on this page
    Job 1: SAVED - Operations Manager - Entry Level
    Job 2: Skipped - Senior Operations Manager
    ...
  Page 1: Reviewed 25 jobs, saved 8 jobs

Processing query: 'product manager new grad'
  Page 1...
    Found 25 jobs on this page
    Job 1: SAVED - Associate Product Manager
    ...

==================================================
SUMMARY
==================================================
Total jobs reviewed: 75
Total jobs saved: 25

By search query:
  - "operations manager new grad": 40 reviewed, 12 saved
  - "product manager new grad": 35 reviewed, 13 saved

Saved jobs written to: data/saved_jobs.csv
==================================================
```

## Output

The tool creates a CSV file (`data/saved_jobs.csv` by default) with the following columns:

- `timestamp`: When the job was saved
- `job_id`: LinkedIn job ID
- `job_title`: Job title
- `company`: Company name
- `location`: Job location
- `job_url`: Full LinkedIn job URL
- `search_query`: Which search query found this job
- `has_auth_req`: Whether job requires US work authorization
- `has_sponsorship`: Whether job mentions visa sponsorship
- `meets_experience`: Whether job is entry-level
- `description_snippet`: First 200 characters of job description
- `saved_status`: "newly_saved" or "already_saved"

## How It Works

1. **Search**: Navigates to LinkedIn with your search criteria
2. **Iterate**: Clicks through each job posting in the search results
3. **Extract**: Reads the full job description
4. **Analyze**: Uses regex patterns to check for:
   - Work authorization requirements
   - Visa sponsorship mentions
   - Experience level requirements
5. **Filter**: Decides if job meets all criteria
6. **Save**: Clicks the "Save" button on LinkedIn if job qualifies
7. **Record**: Logs job details to CSV file
8. **Paginate**: Moves to next page and repeats

## Filtering Logic

A job is saved if:
1. **Sponsorship OK**: Either provides visa sponsorship OR doesn't mention work auth/sponsorship (assumed yes)
2. **Experience OK**: Mentions 1-2 years experience OR no prior experience needed

A job is skipped if:
- Requires US work authorization
- Explicitly states "no sponsorship available"
- Requires more than 2 years of experience
- Doesn't mention being entry-level

## Troubleshooting

### "Element not found" errors
- LinkedIn frequently updates their UI. You may need to update selectors in `job_scraper.py`
- Try slowing down the automation by increasing sleep times

### Bot detection / CAPTCHA
- Run in visible mode (not headless)
- Increase delays between actions in `job_scraper.py`
- Process fewer pages at a time
- Ensure you're logged in manually first

### Jobs not saving
- Check that the Save button selector is correct
- Verify you're logged into LinkedIn
- Check if you've already saved too many jobs (LinkedIn may have limits)

### No jobs found
- Verify your search criteria in `config/search_criteria.json`
- Check that the job card selectors are still valid
- Try searching manually on LinkedIn first to confirm jobs exist

## Notes

- **LinkedIn Terms of Service**: This tool is for personal use only. Use responsibly and in accordance with LinkedIn's terms
- **Rate Limiting**: The tool includes delays to avoid triggering LinkedIn's rate limits
- **Visible Browser**: Running in visible mode (default) is more reliable and less likely to trigger bot detection
- **Session**: You need to be logged into LinkedIn before running the tool
- **Duplicates**: The tool tracks saved job IDs to avoid saving duplicates

## Project Structure

```
job_helper/
├── src/
│   ├── main.py              # Entry point
│   ├── browser_manager.py   # Browser initialization
│   ├── job_scraper.py       # LinkedIn automation
│   ├── keyword_matcher.py   # Text parsing
│   ├── data_storage.py      # CSV operations
│   └── config.py            # Configuration management
├── config/
│   ├── search_criteria.json # Search parameters
│   └── keywords.json        # Filter keywords
├── data/
│   └── saved_jobs.csv       # Output file
├── requirements.txt         # Dependencies
└── README.md               # This file
```

## License

This project is for educational and personal use only. Please respect LinkedIn's Terms of Service when using automation tools.
