"""Configuration management for LinkedIn job automation."""

import json
import os
from urllib.parse import urlencode

experienceLevelMapping = {
    'junior': '2',       # Entry level
    'mid': '3,4',        # Associate + Mid-Senior
    'senior': '4,5,6',   # Mid-Senior + Director + Executive
}

jobTypeMapping = {
    'Full-time': 'F',
    'Internship': 'I',
    'Both': None
}

datePostedMapping = {
    'past-24h': 'r86400',
    'past-week': 'r604800',
    'past-month': 'r2592000'
}

def load_keywords(config_dir='config'):
    """Load keywords configuration from JSON file."""
    if not os.path.isabs(config_dir):
        src_dir = os.path.dirname(os.path.abspath(__file__))
        project_root = os.path.dirname(src_dir)
        config_dir = os.path.join(project_root, config_dir)

    path = os.path.join(config_dir, 'keywords.json')
    with open(path, 'r') as f:
        return json.load(f)


def get_search_url(query, experience_level='junior', job_type='Full-time', date_posted='past-24h', location='United States'):
    """Build LinkedIn search URL with parameters."""
    base = "https://www.linkedin.com/jobs/search/"

    params = {
        'keywords': query,
        'f_TPR': datePostedMapping[date_posted],
        'f_E': experienceLevelMapping[experience_level],
    }

    jt = jobTypeMapping.get(job_type)
    if jt:
        params['f_JT'] = jt

    if location:
        params['location'] = location

    return base + '?' + urlencode(params)