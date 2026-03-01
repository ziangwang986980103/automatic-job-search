"""Text parsing and keyword matching for job descriptions."""

import re


class KeywordMatcher:
    """Analyze job descriptions for work auth, visa, and experience requirements."""

    def __init__(self, keywords_config, experience_level='junior', sponsorship_required=True, title_blacklist=None):
        """Initialize keyword matcher with patterns.

        Args:
            keywords_config: Dictionary containing keyword patterns
            experience_level: One of 'junior', 'mid', 'senior'
            sponsorship_required: If True, filter out jobs requiring US work auth
            title_blacklist: List of title keywords to exclude (from frontend)
        """
        self.sponsorship_required = sponsorship_required
        self.work_auth_patterns = keywords_config['work_authorization_required']
        level_config = keywords_config['experience_levels'][experience_level]
        self.experience_excessive_patterns = level_config['excessive']
        self.experience_acceptable_patterns = level_config.get('acceptable', [])
        self.title_exclude_patterns = title_blacklist if title_blacklist else []

    def should_exclude_title(self, title):
        """Check if job title should be excluded.

        Args:
            title: Job title string

        Returns:
            True if title should be excluded, False otherwise
        """
        title_lower = title.lower()
        for pattern in self.title_exclude_patterns:
            if pattern.lower() in title_lower:
                return True
        return False

    def analyze_job_description(self, description_text):
        """Analyze job description against all criteria.

        Args:
            description_text: Full job description text

        Returns:
            Dictionary with analysis results:
                - has_auth_requirement: bool (job requires US work auth)
                - has_visa_sponsorship: bool (job mentions visa sponsorship)
                - meets_experience: bool (job is entry-level)
                - should_save: bool (overall decision)
                - match_details: dict with matched patterns
        """
        text_lower = description_text.lower()

        # Check 1: Work authorization requirement (negative filter)
        if self.sponsorship_required:
            auth_matches = self._find_matches(text_lower, self.work_auth_patterns)
            has_auth_requirement = len(auth_matches) > 0
        else:
            has_auth_requirement = False

        # Check 2: Experience level
        exp_acceptable = self._find_matches(text_lower, self.experience_acceptable_patterns)
        has_acceptable_experience = len(exp_acceptable) > 0

        exp_excessive = self._find_matches(text_lower, self.experience_excessive_patterns)
        has_excessive_experience = len(exp_excessive) > 0

        # Experience logic:
        # - If acceptable pattern found (e.g., "1-4 years") → OK
        # - Else if excessive pattern found → NOT OK
        # - Else (no patterns) → OK (default)
        if has_acceptable_experience:
            experience_ok = True
        elif has_excessive_experience:
            experience_ok = False
        else:
            experience_ok = True

        # Final decision
        should_save = not has_auth_requirement and experience_ok

        return should_save

    def _find_matches(self, text, patterns):
        """Find all matching patterns in text.

        Args:
            text: Text to search (should be lowercase)
            patterns: List of regex patterns

        Returns:
            List of matched patterns (not the actual match text)
        """
        matches = []
        for pattern in patterns:
            if re.search(pattern, text, re.IGNORECASE):
                matches.append(pattern)
        return matches
