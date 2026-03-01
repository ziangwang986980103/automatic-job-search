# AI Job Match — Product Requirements Document

**Version:** 1.0  
**Date:** February 27, 2026  
**Status:** Draft — Ready for engineering review  

---

## 1. Background & Context

### The Current Reality

International students and new graduates in the U.S. face a uniquely frustrating job search. Unlike domestic candidates who can apply broadly, international job seekers operate under tight constraints: they need employers willing to sponsor work visas, they're competing for entry-level roles where sponsorship is least common, and they often have limited U.S. work experience.

The tools available to them — LinkedIn, Indeed, Handshake — are built for general job seekers. None of them solve the specific filtering problem that international new grads face.

### How Users Search Today

Our target users currently:

- Manually browse LinkedIn, scrolling through hundreds of listings
- Spend 5–10+ hours per week filtering out irrelevant jobs by hand
- Mentally filter out jobs based on experience requirements, sponsorship likelihood, and title relevance
- Have no systematic way to assess which of the remaining jobs are the best fit for their specific resume
- Often apply broadly rather than strategically, because they can't easily prioritize

### The Core Pain Point

Most jobs on LinkedIn are irrelevant to an international new grad. They don't sponsor visas. They require years of experience. Or the title sounds right ("Product Manager") but the actual role is something different ("Technical Product Manager" requiring an engineering background). Users waste hours every week scrolling through hundreds of listings just to find the 5–10 they actually qualify for — and even then, they aren't sure which ones best match their background.

**The job search problem for this audience is not "finding jobs" — it's "filtering out noise and knowing which jobs to prioritize."**

---

## 2. Users

### Primary Persona: The International New Grad

| Attribute | Description |
|-----------|-------------|
| Who | International students graduating from U.S. universities (or recently graduated) |
| Experience level | 0–1 years of full-time experience; may have internship experience |
| Visa situation | Mixed — some must have sponsorship (H-1B, OPT), some don't need it |
| Search behavior | Looking for 2–3 related roles (e.g., "Product Manager" + "Product Analyst" + "Business Analyst") |
| Technical comfort | Tech-literate, comfortable with web apps, not intimidated by uploading a resume or setting filters |
| Motivation | Get a job offer before OPT/visa deadlines; stop wasting time on irrelevant listings |

### User Group Size

Initial launch: 5–10 friends/peers in a small private group. No public signup for MVP.

### What Success Looks Like for Users

- "I open the app, hit scan, and in a few minutes I have a ranked list of jobs I actually qualify for."
- "I stopped wasting time on jobs that would never sponsor me."
- "The match score helps me decide which 5 jobs to put real effort into this week instead of spray-and-praying 50."

---

## 3. Success Metrics

| Metric | Target | How to Measure |
|--------|--------|----------------|
| Weekly active usage | ≥70% of users scan at least once per week | App analytics |
| Time saved | Users report saving 3+ hours/week vs. manual browsing | User survey after 2 weeks |
| Match score trust | Users agree with AI ranking ≥80% of the time (top-ranked jobs feel like better fits) | User feedback / thumbs up-down on results |
| Filter effectiveness | <10% of displayed results are irrelevant after filtering | Spot-check with users |
| Job discovery | Users find jobs they wouldn't have found manually at least once per week | User survey |

---

## 4. Product Scope — MVP (Phase 1)

### In Scope

| Feature | Description |
|---------|-------------|
| Resume upload | User uploads their resume (PDF). System stores and parses it. |
| Search configuration | User enters 2–3 job titles to search for on LinkedIn |
| LinkedIn filters | Location, salary range, job type (internship/full-time), remote/onsite/hybrid |
| Title keyword blacklist | User lists keywords to exclude from titles (e.g., "Technical," "Engineer," "Marketing") |
| Experience level filter | Hard filter — user sets their level (entry-level / <1 year), jobs requiring more are hidden entirely |
| Sponsorship filter | Toggle — "Only show jobs that sponsor" (on/off, since not all users need it) |
| Manual scan trigger | User clicks a button to run a scan. No auto-scheduling for MVP. |
| 24-hour recency filter | Every scan only pulls jobs posted in the past 24 hours. Hardcoded — not user-configurable. Keeps results fresh and avoids re-scoring old listings. |
| AI match scoring | After filtering, AI reads each remaining JD against the user's resume and assigns a match score |
| Ranked results list | Jobs displayed in ranked order by match score, with score visible |
| Save / bookmark | User can save jobs they're interested in for later |
| Apply link | Each job has a direct link to apply on LinkedIn |

### Out of Scope (MVP)

- Automatic/scheduled scanning (future)
- Other job boards — Indeed, Handshake, etc. (future)
- Resume tailoring per job
- Cover letter generation
- Application tracking
- Interview prep
- Skill gap analysis
- Email/Slack notifications

---

## 5. Feature Details

### 5.1 Resume Upload & Parsing

**What the user does:** Uploads a PDF resume during initial setup. Can re-upload anytime.

**What the system does:**
- Stores the raw PDF
- Extracts text from the PDF
- Optionally: uses AI to extract structured data (skills list, years of experience, education, past titles) to improve objective scoring accuracy

**Edge cases:**
- Non-PDF formats → show error, ask for PDF
- Image-based/scanned PDFs → use OCR to extract text, warn user if extraction quality is low
- Resume update → re-upload replaces old resume; saved jobs get re-scored on next scan

---

### 5.2 Search Configuration

**What the user sets up:**

| Field | Type | Example | Required? |
|-------|------|---------|-----------|
| Job titles to search | 1–5 free-text entries | "Product Manager", "Product Analyst", "Business Analyst" | Yes (at least 1) |
| Location(s) | Multi-select or free text | "San Francisco, CA", "New York, NY", "Remote" | Yes |
| Job type | Single select | Full-time / Internship / Both | Yes |
| Remote preference | Single select | Remote / Onsite / Hybrid / Any | Yes |
| Salary range | Optional min value | "$70,000+" | No |
| Experience level | Single select | Entry-level / <1 year | Yes |
| Sponsorship required | Toggle | On / Off | Yes |
| Date posted | Fixed | Past 24 hours only | Yes (hardcoded) |
| Title keyword blacklist | Free-text list | "Technical", "Engineer", "Marketing", "Senior", "Staff", "Lead" | No |

**How search works:**
- System generates LinkedIn search queries from the cartesian product of (job titles) × (locations)
- Example: 3 titles × 2 locations = 6 LinkedIn searches per scan
- All LinkedIn-native filters (job type, remote, salary, **past 24 hours**) are applied at the LinkedIn query level
- Custom filters (blacklist, experience, sponsorship) are applied after results come back

---

### 5.3 Filtering Pipeline

Jobs pass through filters in this order:

```
LinkedIn results (raw, searched by job titles, filterd by locations, job type, remote preference, and salary range)
    │
    ▼
Step 1: Deduplicate by LinkedIn job ID
         → Also dedup against jobs from previous scans
    │
    ▼
Step 2: Title keyword blacklist
         → If title contains ANY blacklisted keyword, remove it
         → Case-insensitive matching
         → Example: blacklist "Engineer" removes "Software Engineer",
           "Engineering Manager", "Sales Engineer"
    │
    ▼
Step 3: Experience level filter (hard filter)
         → Parse JD for experience requirements
         → If JD requires more than user's level, hide entirely
         → If experience requirement is ambiguous or not stated, keep the job
    │
    ▼
Step 4: Sponsorship filter (if toggled on)
         → Parse JD for sponsorship language
         → Keep if: explicitly sponsors, doesn't mention either way
         → Remove if: explicitly states "no sponsorship" or
           "must be authorized to work without sponsorship"
    │
    ▼
Step 5: AI Match Scoring (on remaining jobs only)
         → Saves API costs by not scoring filtered-out jobs
```

**Important design decisions:**
- Experience and sponsorship parsing from JD text can use AI (part of JD parsing step) or regex/keyword matching. Recommend AI for accuracy since phrasing varies widely.
- When in doubt, **keep the job** rather than filtering it out. False negatives (hiding a good job) are worse than false positives (showing an irrelevant one) for this use case.
- Since only past-24-hour jobs are fetched, users should scan at least once per day to avoid missing listings. The UI should surface a reminder if the user hasn't scanned in >24 hours.

---

### 5.4 AI Match Scoring

After filtering, each remaining job is scored by comparing the JD against the user's resume.

**Display:**

| Score | Label | Color |
|-------|-------|-------|
| 85–100 | Strong Match | Green |
| 70–84 | Good Match | Blue |
| 55–69 | Moderate Match | Yellow |
| 40–54 | Weak Match | Orange |
| 0–39 | Poor Match | Gray |

Each job shows the total score, the label, and a brief AI-generated summary ("Strong skill overlap in SQL and Python. No direct PM internship, but business analyst project experience is highly relevant. Domain mismatch — role is in healthcare, your background is in fintech.").

---

### 5.5 Results View

**Ranked List (Main View)**

After a scan completes, the tool exports an excel:

- Total jobs found vs. jobs after filtering vs. jobs scored
  (e.g., "Found 142 jobs → 38 after filters → 38 scored")
- Jobs ranked by match score, highest first
- Each job card shows:
  - Match score + label (e.g., "82 — Good Match")
  - Job title
  - Company name
  - Location + remote status
  - Sponsorship status (if relevant to user)
  - 1-line AI match summary
  - Posted date
  - [Apply on LinkedIn ↗] link

---

## 6. User Flow Summary

```
                    ┌─────────────┐
                    │   Sign Up   │
                    └──────┬──────┘
                           │
                    ┌──────▼──────┐
                    │   Upload    │
                    │   Resume    │
                    └──────┬──────┘
                           │
                    ┌──────▼──────────────────┐
                    │   Set Search Config     │
                    │   - Job titles (1-5)    │
                    │   - Location            │
                    │   - Job type            │
                    │   - Remote pref         │
                    │   - Experience level    │
                    │   - Sponsorship toggle  │
                    │   - Title blacklist     │
                    │   - Salary (optional)   │
                    └──────┬──────────────────┘
                           │
               ┌───────────▼───────────┐
               │   Click "Scan Now"    │◄──── (user can re-scan anytime)
               └───────────┬───────────┘
                           │
          ┌────────────────▼────────────────┐
          │        Processing...            │
          │  1. Query LinkedIn              │
          │  2. Deduplicate                 │
          │  3. Apply title blacklist       │
          │  4. Filter experience level     │
          │  5. Filter sponsorship          │
          │  6. AI scores remaining jobs    │
          └────────────────┬────────────────┘
                           │
               ┌───────────▼───────────┐
               │        Results        │
               │   -Linkedin           |
               │   -Excel              |
               └───────────────────────┘
```

---

## 8. Future Phases (Not in MVP)

For context on where this product could go — these are not committed, just directional.

**Phase 2 — Apply Smarter:**
Resume tailoring per job, cover letter generation, auto-scheduled scans, red flag detection in JDs.

**Phase 3 — Search Smarter:**
Additional job boards (Indeed, Handshake), skill gap analysis across saved jobs, interview prep, application tracking.

**Phase 4 — Scale:**
Public launch, multi-user accounts, Chrome extension for inline LinkedIn scoring, feedback loop (user rates match quality → improves AI scoring over time).

---

