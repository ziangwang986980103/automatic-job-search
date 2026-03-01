import { html, createRoot, useState, useEffect, useRef, useCallback } from './react-helpers.js';

// --- Reusable MultiInput component ---
function MultiInput({ label, values, onChange, placeholder, required, max }) {
  const addItem = () => {
    if (max && values.length >= max) return;
    onChange([...values, '']);
  };
  const removeItem = (index) => {
    if (required && values.length <= 1) return;
    onChange(values.filter((_, i) => i !== index));
  };
  const updateItem = (index, value) => {
    const updated = [...values];
    updated[index] = value;
    onChange(updated);
  };

  return html`
    <div class="filter-group full-width">
      <label>${label} ${!required && html`<span class="optional">(optional)</span>`}</label>
      <div class="multi-input-list">
        ${values.map((val, i) => html`
          <div class="multi-input-row" key=${i}>
            <input
              type="text"
              value=${val}
              placeholder=${placeholder}
              onInput=${(e) => updateItem(i, e.target.value)}
            />
            ${(!required || values.length > 1) && html`
              <button class="btn-remove" onClick=${() => removeItem(i)}>×</button>
            `}
          </div>
        `)}
        ${(!max || values.length < max) && html`
          <button class="btn-add" onClick=${addItem}>+ Add</button>
        `}
      </div>
    </div>
  `;
}

// --- Resume Upload ---
function ResumeUpload({ resumeFile, setResumeFile }) {
  const fileInputRef = useRef(null);

  const handleChange = (e) => {
    const file = e.target.files[0];
    if (!file) return;
    const ext = file.name.split('.').pop().toLowerCase();
    if (!['pdf', 'docx', 'doc'].includes(ext)) {
      alert('Unsupported file type. Use PDF or DOCX.');
      e.target.value = '';
      return;
    }
    setResumeFile(file);
  };

  const handleRemove = () => {
    setResumeFile(null);
    if (fileInputRef.current) fileInputRef.current.value = '';
  };

  return html`
    <div class="filter-group full-width">
      <label>Resume <span class="optional">(optional - enables AI match scoring)</span></label>
      <div class="resume-upload">
        ${!resumeFile && html`
          <input
            ref=${fileInputRef}
            type="file"
            accept=".pdf,.docx,.doc"
            onChange=${handleChange}
          />
        `}
        ${resumeFile && html`
          <div class="resume-status">
            <span class="resume-filename">${resumeFile.name}</span>
            <button class="btn-remove" onClick=${handleRemove}>×</button>
          </div>
        `}
      </div>
    </div>
  `;
}

// --- Filters Section ---
function FiltersSection({ filters, setFilters, resumeFile, setResumeFile }) {
  const update = (key, value) => setFilters(prev => ({ ...prev, [key]: value }));

  return html`
    <div class="filters-card">
      <h2>Search Configuration</h2>
      <div class="filters-grid">

        <${MultiInput}
          label="Job Titles"
          values=${filters.jobTitles}
          onChange=${(v) => update('jobTitles', v)}
          placeholder="e.g. Product Manager"
          required=${true}
          max=${5}
        />

        <${MultiInput}
          label="Locations"
          values=${filters.locations}
          onChange=${(v) => update('locations', v)}
          placeholder="e.g. San Francisco, CA"
          required=${false}
        />

        <div class="filter-group">
          <label>Job Type</label>
          <select
            value=${filters.jobType}
            onChange=${(e) => update('jobType', e.target.value)}
          >
            <option value="Full-time">Full-time</option>
            <option value="Internship">Internship</option>
            <option value="Both">Both</option>
          </select>
        </div>

        <div class="filter-group">
          <label>Remote Preference</label>
          <select
            value=${filters.remotePreference}
            onChange=${(e) => update('remotePreference', e.target.value)}
          >
            <option value="any">Any</option>
            <option value="remote">Remote</option>
            <option value="onsite">Onsite</option>
            <option value="hybrid">Hybrid</option>
          </select>
        </div>

        <div class="filter-group">
          <label>Experience Level</label>
          <select
            value=${filters.experienceLevel}
            onChange=${(e) => update('experienceLevel', e.target.value)}
          >
            <option value="junior">Junior</option>
            <option value="mid">Mid</option>
            <option value="senior">Senior</option>
          </select>
        </div>

        <div class="filter-group">
          <label>Date Posted</label>
          <select
            value=${filters.datePosted}
            onChange=${(e) => update('datePosted', e.target.value)}
          >
            <option value="past-24h">Past 24 hours</option>
            <option value="past-week">Past week</option>
            <option value="past-month">Past month</option>
          </select>
        </div>

        <div class="filter-group">
          <label>Sponsorship Required</label>
          <div class="toggle-container">
            <label class="toggle">
              <input
                type="checkbox"
                checked=${filters.sponsorshipRequired}
                onChange=${(e) => update('sponsorshipRequired', e.target.checked)}
              />
              <span class="toggle-slider"></span>
            </label>
            <span class="toggle-label">${filters.sponsorshipRequired ? 'Yes' : 'No'}</span>
          </div>
        </div>

        <${MultiInput}
          label="Title Keyword Blacklist"
          values=${filters.blacklist}
          onChange=${(v) => update('blacklist', v)}
          placeholder="e.g. Senior, Engineer"
          required=${false}
        />

        <${ResumeUpload} resumeFile=${resumeFile} setResumeFile=${setResumeFile} />

      </div>
    </div>
  `;
}

// --- Scan Section ---
function ScanSection({ filters, resumeFile }) {
  const [logs, setLogs] = useState([]);
  const [isRunning, setIsRunning] = useState(false);
  const [status, setStatus] = useState('Ready');
  const [showContinue, setShowContinue] = useState(false);
  const logRef = useRef(null);
  const pollRef = useRef(null);
  const logCountRef = useRef(0);
  const continuedRef = useRef(false);

  const pollLogs = useCallback(() => {
    fetch('/api/logs')
      .then(r => {
        if (!r.ok) throw new Error('Server error');
        return r.json();
      })
      .then(data => {
        if (data.logs.length > logCountRef.current) {
          const newLines = data.logs.slice(logCountRef.current);
          setLogs(prev => [...prev, ...newLines]);
          logCountRef.current = data.logs.length;
        }

        if (!continuedRef.current && data.logs.some(l => l.toLowerCase().includes('press enter'))) {
          setShowContinue(true);
        }

        if (!data.is_running) {
          clearInterval(pollRef.current);
          setIsRunning(false);
          setShowContinue(false);
          setStatus('Scan complete');
        }
      })
      .catch(() => {}); // Silently ignore poll errors (transient network issues)
  }, []);

  // Auto-scroll logs
  useEffect(() => {
    if (logRef.current) {
      logRef.current.scrollTop = logRef.current.scrollHeight;
    }
  }, [logs]);

  // Check if scan is already running on page load
  useEffect(() => {
    fetch('/api/logs')
      .then(r => r.json())
      .then(data => {
        if (data.is_running) {
          setIsRunning(true);
          setStatus('Scan in progress...');
          pollRef.current = setInterval(pollLogs, 1000);
          pollLogs();
        }
      })
      .catch(() => {});

    return () => {
      if (pollRef.current) clearInterval(pollRef.current);
    };
  }, [pollLogs]);

  const startScan = () => {
    if (!filters.jobTitles.some(t => t.trim())) {
      setStatus('Please enter at least one job title');
      return;
    }

    setLogs([]);
    logCountRef.current = 0;
    continuedRef.current = false;
    setShowContinue(false);

    const formData = new FormData();
    formData.append('filters', JSON.stringify(filters));
    if (resumeFile) {
      formData.append('resume', resumeFile);
    }

    fetch('/api/start', {
      method: 'POST',
      body: formData,
    })
      .then(r => {
        if (!r.ok) throw new Error('Server error: ' + r.status);
        return r.json();
      })
      .then(data => {
        if (data.error) {
          setStatus(data.error);
          return;
        }
        setIsRunning(true);
        setStatus('Starting scan...');
        pollRef.current = setInterval(pollLogs, 1000);
      })
      .catch(err => {
        setStatus('Failed to start scan: ' + err.message);
      });
  };

  const continueScan = () => {
    fetch('/api/continue', { method: 'POST' })
      .then(r => {
        if (!r.ok) throw new Error('Server error');
        return r.json();
      })
      .then(() => {
        continuedRef.current = true;
        setShowContinue(false);
        setStatus('Scanning...');
      })
      .catch(err => {
        setStatus('Failed to continue: ' + err.message);
      });
  };

  return html`
    <div class="controls">
      <button class="btn-run" disabled=${isRunning} onClick=${startScan}>Run Scan</button>
      ${showContinue && html`
        <button class="btn-continue visible" onClick=${continueScan}>Continue</button>
      `}
    </div>
    <div class="status">${status}</div>
    <div class="log-container" ref=${logRef}>
      <div class="log-output">${logs.join('\n')}</div>
    </div>
  `;
}

// --- App ---
function App() {
  const [filters, setFilters] = useState({
    jobTitles: [''],
    locations: [''],
    jobType: 'Full-time',
    remotePreference: 'any',
    experienceLevel: 'junior',
    datePosted: 'past-24h',
    sponsorshipRequired: true,
    blacklist: [''],
  });
  const [resumeFile, setResumeFile] = useState(null);

  return html`
    <div class="container">
      <h1>LinkedIn Job Scanner</h1>
      <${FiltersSection} filters=${filters} setFilters=${setFilters} resumeFile=${resumeFile} setResumeFile=${setResumeFile} />
      <${ScanSection} filters=${filters} resumeFile=${resumeFile} />
    </div>
  `;
}

// --- Mount ---
createRoot(document.getElementById('root')).render(html`<${App} />`);
