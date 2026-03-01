# LinkedIn Job Helper

Automates finding and saving LinkedIn jobs that don't require U.S. work authorization, don't exceed the desired experience level, and match desired job titles.

## Architecture

- `src/main.py` - Entry point, orchestrates the workflow
- `src/browser_manager.py` - Playwright browser lifecycle
- `src/job_scraper.py` - LinkedIn page automation and data extraction
- `src/keyword_matcher.py` - Regex-based job filtering (auth requirements, experience level)
- `src/job_validator.py` - AI post-validation using Claude API (auto-updates keywords)
- `src/data_storage.py` - CSV output handling
- `config/` - Search queries and filter keywords (JSON)
- `data/` - Output CSVs

## Running

```bash
./run.sh
```

First run requires manual LinkedIn login; session persists in `.browser_profile/`.

Set `ANTHROPIC_API_KEY` env var to enable AI validation (auto-removes invalid jobs and updates keyword filters).

## Modifying Filters

Edit `config/keywords.json` for regex patterns (work auth, experience level, title exclusions).
Edit `config/search_criteria.json` for search queries and LinkedIn filters.
