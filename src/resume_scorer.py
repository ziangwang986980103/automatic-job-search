"""Resume parsing and AI-based job match scoring."""

import os
import re
import logging

logger = logging.getLogger(__name__)


class ResumeScorer:
    """Extract resume text and score job matches using Claude API."""

    def __init__(self, resume_path):
        if not os.path.exists(resume_path):
            raise FileNotFoundError(f"Resume not found: {resume_path}")

        ext = os.path.splitext(resume_path)[1].lower()
        if ext == '.pdf':
            self.resume_text = self._extract_pdf(resume_path)
        elif ext in ('.docx', '.doc'):
            self.resume_text = self._extract_docx(resume_path)
        else:
            raise ValueError(f"Unsupported file type: {ext}. Use PDF or DOCX.")

        if not self.resume_text.strip():
            raise ValueError("Could not extract text from resume.")

        logger.info(f"Resume loaded: {len(self.resume_text)} characters extracted")

        self.client = None
        api_key = os.environ.get('ANTHROPIC_API_KEY')
        if api_key:
            try:
                import anthropic
                self.client = anthropic.Anthropic(api_key=api_key)
                logger.info("Resume scoring enabled")
            except Exception as e:
                logger.warning(f"Could not initialize Anthropic client: {e}")
        else:
            logger.warning("ANTHROPIC_API_KEY not set -- resume scoring disabled")

    def _extract_pdf(self, path):
        import pdfplumber
        text_parts = []
        with pdfplumber.open(path) as pdf:
            for page in pdf.pages:
                page_text = page.extract_text()
                if page_text:
                    text_parts.append(page_text)
        return '\n'.join(text_parts)

    def _extract_docx(self, path):
        import docx
        doc = docx.Document(path)
        return '\n'.join(p.text for p in doc.paragraphs if p.text.strip())

    def score_job(self, job_description, job_title='', company=''):
        """Score how well a job matches the resume. Returns int 0-100 or None."""
        if not self.client:
            return None

        prompt = f"""Compare this resume to the job posting and rate the match from 0 to 100.

                Consider: skills overlap, experience relevance, education fit, domain alignment.

                Resume:
                {self.resume_text}

                Job: {job_title} at {company}
                Description:
                {job_description}

                Respond with ONLY a number from 0 to 100 on the first line, then a one-sentence explanation on the second line."""

        try:
            response = self.client.messages.create(
                model="claude-haiku-4-5-20251001",
                max_tokens=100,
                messages=[{"role": "user", "content": prompt}],
            )

            text = response.content[0].text.strip()
            match = re.search(r'\b(\d{1,3})\b', text.split('\n')[0])
            if match:
                score = max(0, min(100, int(match.group(1))))
                lines = text.split('\n')
                if len(lines) > 1:
                    logger.info(f"      Score rationale: {lines[1].strip()}")
                return score
            else:
                logger.warning(f"Could not parse score from response: {text}")
                return None
        except Exception as e:
            logger.warning(f"Scoring failed: {e}")
            return None

    def is_available(self):
        return self.client is not None
