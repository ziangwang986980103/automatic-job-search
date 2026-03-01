"""CSV data storage for saved jobs."""

import csv
import os
from datetime import datetime


class JobStorage:
    """Handle CSV operations for saving job data."""

    # CSV column headers
    CSV_COLUMNS = [
        'count',
        'timestamp',
        'job_id',
        'job_title',
        'company',
        'applicants_num',
        'job_url',
        'search_query',
        'description',
        'saved_status',
        'match_score'
    ]

    def __init__(self, csv_path):
        """Initialize job storage.

        Args:
            csv_path: Path to CSV file for storing job data
        """
        self.csv_path = csv_path
        self.saved_job_ids = self._load_existing_ids()

        # Ensure data directory exists
        os.makedirs(os.path.dirname(csv_path), exist_ok=True)

    def _load_existing_ids(self):
        """Load already saved job IDs to prevent duplicates.

        Returns:
            Set of job IDs that have already been saved
        """
        if not os.path.exists(self.csv_path):
            return set()

        with open(self.csv_path, 'r', encoding='utf-8') as f:
            reader = csv.DictReader(f)
            return {row['job_id'] for row in reader if 'job_id' in row}

    def is_duplicate(self, job_id):
        """Check if job has already been saved.

        Args:
            job_id: LinkedIn job ID

        Returns:
            True if job already exists in CSV
        """
        return job_id in self.saved_job_ids

    def save_job(self, job_data):
        """Append job to CSV file.

        Args:
            job_data: Dictionary containing job information
        """
        file_exists = os.path.exists(self.csv_path)

        with open(self.csv_path, 'a', newline='', encoding='utf-8') as f:
            writer = csv.DictWriter(f, fieldnames=self.CSV_COLUMNS)

            # Write header if file is new
            if not file_exists:
                writer.writeheader()

            # Write job data with count and timestamp
            writer.writerow({
                'count': len(self.saved_job_ids) + 1,
                'timestamp': datetime.now().isoformat(),
                **job_data
            })

        # Add to in-memory set
        self.saved_job_ids.add(job_data['job_id'])

    def get_total_saved(self):
        """Get total number of saved jobs.

        Returns:
            Count of saved jobs
        """
        return len(self.saved_job_ids)
