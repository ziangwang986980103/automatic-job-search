"""Flask web UI for LinkedIn Job Scanner."""

import json
import os
import threading
import subprocess
from flask import Flask, render_template, jsonify, request

WEB_DIR = os.path.dirname(os.path.abspath(__file__))
PROJECT_ROOT = os.path.dirname(WEB_DIR)
SRC_DIR = os.path.join(PROJECT_ROOT, 'src')
VENV_PYTHON = os.path.join(PROJECT_ROOT, 'venv', 'bin', 'python3')
RESUME_DIR = os.path.join(PROJECT_ROOT, 'data', 'resume')

app = Flask(__name__)


class ScanState:
    def __init__(self):
        self.lock = threading.Lock()
        self.process = None
        self.is_running = False
        self.logs = []

    def reset(self):
        self.logs = []


state = ScanState()


def _stdout_reader(process, scan_state, resume_path=None):
    """Read subprocess stdout line-by-line into the log list."""
    for line in iter(process.stdout.readline, ''):
        scan_state.logs.append(line.rstrip())
    process.wait()
    with scan_state.lock:
        scan_state.is_running = False
        scan_state.process = None
    # Clean up temp resume file
    if resume_path and os.path.exists(resume_path):
        try:
            os.remove(resume_path)
        except OSError:
            pass


@app.route('/')
def index():
    return render_template('index.html')


@app.route('/api/start', methods=['POST'])
def start():
    with state.lock:
        if state.is_running:
            return jsonify({"error": "Scan already running"}), 409

        state.reset()

        # Parse filters from multipart form data or JSON
        if request.content_type and 'multipart' in request.content_type:
            filters = json.loads(request.form.get('filters', '{}'))
        else:
            filters = request.get_json() or {}

        # Build CLI args from frontend filters
        cmd = [VENV_PYTHON, 'main.py']
        if filters.get('experienceLevel'):
            cmd += ['--experience-level', filters['experienceLevel']]
        if filters.get('jobType'):
            cmd += ['--job-type', filters['jobType']]
        if filters.get('datePosted'):
            cmd += ['--date-posted', filters['datePosted']]
        cmd += ['--sponsorship-required', 'true' if filters.get('sponsorshipRequired', True) else 'false']
        job_titles = [t for t in filters.get('jobTitles', []) if t.strip()]
        if job_titles:
            cmd += ['--job-titles'] + job_titles
        locations = [loc for loc in filters.get('locations', []) if loc.strip()]
        if locations:
            cmd += ['--locations'] + locations
        blacklist = [b for b in filters.get('blacklist', []) if b.strip()]
        if blacklist:
            cmd += ['--blacklist'] + blacklist

        # Handle resume file upload
        resume_path = None
        resume_file = request.files.get('resume')
        if resume_file and resume_file.filename:
            ext = resume_file.filename.rsplit('.', 1)[-1].lower() if '.' in resume_file.filename else ''
            if ext in ('pdf', 'docx', 'doc'):
                os.makedirs(RESUME_DIR, exist_ok=True)
                resume_path = os.path.join(RESUME_DIR, f'resume.{ext}')
                resume_file.save(resume_path)
                cmd += ['--resume', resume_path]

        env = os.environ.copy()
        env['VIRTUAL_ENV'] = os.path.join(PROJECT_ROOT, 'venv')
        env['PATH'] = os.path.join(PROJECT_ROOT, 'venv', 'bin') + ':' + env.get('PATH', '')
        env.pop('PYTHONHOME', None)

        process = subprocess.Popen(
            cmd,
            cwd=SRC_DIR,
            stdout=subprocess.PIPE,
            stderr=subprocess.STDOUT,
            stdin=subprocess.PIPE,
            env=env,
            bufsize=1,
            text=True,
        )

        state.process = process
        state.is_running = True

    t = threading.Thread(target=_stdout_reader, args=(process, state, resume_path), daemon=True)
    t.start()

    return jsonify({"status": "started"})


@app.route('/api/continue', methods=['POST'])
def continue_scan():
    try:
        state.process.stdin.write('\n')
        state.process.stdin.flush()
        return jsonify({"status": "continued"})
    except (AttributeError, OSError):
        return jsonify({"error": "No process waiting"}), 400


@app.route('/api/logs')
def logs():
    return jsonify({
        "logs": state.logs,
        "is_running": state.is_running,
    })


if __name__ == '__main__':
    print("Starting LinkedIn Job Scanner at http://localhost:5001")
    app.run(host='127.0.0.1', port=5001, debug=False, threaded=True)
