// API Configuration
const API_BASE_URL = 'http://localhost:8000';

// State
let currentAnalysisId = null;
let eventSource = null;
let currentResults = null;

// Initialize
document.addEventListener('DOMContentLoaded', () => {
    initializeApp();
});

async function initializeApp() {
    checkApiStatus();
    setupEventListeners();
    
    // Check API status every 30 seconds
    setInterval(checkApiStatus, 30000);
}

// API Status Check
async function checkApiStatus() {
    const statusBadge = document.getElementById('apiStatus');
    try {
        const response = await fetch(`${API_BASE_URL}/health`);
        if (response.ok) {
            statusBadge.textContent = 'Connected';
            statusBadge.className = 'status-badge connected';
        } else {
            throw new Error('API not responding');
        }
    } catch (error) {
        statusBadge.textContent = 'Disconnected';
        statusBadge.className = 'status-badge error';
    }
}

// Event Listeners
function setupEventListeners() {
    // Tab switching
    document.querySelectorAll('.tab-button').forEach(btn => {
        btn.addEventListener('click', () => switchTab(btn.dataset.tab));
    });

    // Analyze button
    document.getElementById('analyzeBtn').addEventListener('click', startAnalysis);

    // Close progress
    document.getElementById('closeProgress').addEventListener('click', () => {
        document.getElementById('progressSection').style.display = 'none';
        if (eventSource) {
            eventSource.close();
            eventSource = null;
        }
    });

    // New analysis
    document.getElementById('newAnalysisBtn').addEventListener('click', resetAnalysis);

    // Report tabs
    document.querySelectorAll('.report-tab').forEach(tab => {
        tab.addEventListener('click', () => switchReportTab(tab.dataset.report));
    });

    // Export button
    document.getElementById('exportBtn').addEventListener('click', exportResults);
}

// Tab Switching
function switchTab(tab) {
    // Update buttons
    document.querySelectorAll('.tab-button').forEach(btn => {
        btn.classList.toggle('active', btn.dataset.tab === tab);
    });

    // Update content
    document.getElementById('contentSnippet').classList.toggle('active', tab === 'snippet');
    document.getElementById('contentGitHub').classList.toggle('active', tab === 'github');
}

// Start Analysis
async function startAnalysis() {
    const activeTab = document.querySelector('.tab-button.active').dataset.tab;
    const format = document.getElementById('outputFormat').value;
    const modelChoice = document.getElementById('modelChoice').value;
    
    let code = null;
    let githubUrl = null;

    if (activeTab === 'snippet') {
        code = document.getElementById('codeInput').value.trim();
        if (!code) {
            alert('Please enter some code to analyze');
            return;
        }
    } else {
        githubUrl = document.getElementById('githubUrl').value.trim();
        if (!githubUrl) {
            alert('Please enter a GitHub repository URL');
            return;
        }
    }

    // Disable button
    const analyzeBtn = document.getElementById('analyzeBtn');
    analyzeBtn.disabled = true;
    analyzeBtn.innerHTML = '<span class="spinner"></span> Starting...';

    try {
        const endpoint = activeTab === 'snippet' 
            ? '/api/analyze/snippet' 
            : '/api/analyze/github';
        
        const response = await fetch(`${API_BASE_URL}${endpoint}`, {
            method: 'POST',
            headers: {
                'Content-Type': 'application/json',
            },
            body: JSON.stringify({
                code: code,
                github_url: githubUrl,
                format: format,
                model_choice: modelChoice
            })
        });

        if (!response.ok) {
            const error = await response.json();
            throw new Error(error.detail || 'Failed to start analysis');
        }

        const data = await response.json();
        currentAnalysisId = data.analysis_id;

        // Show progress section
        document.getElementById('progressSection').style.display = 'block';
        document.getElementById('resultsSection').style.display = 'none';
        
        // Scroll to progress
        document.getElementById('progressSection').scrollIntoView({ behavior: 'smooth' });

        // Start streaming
        startStreaming(data.analysis_id);

    } catch (error) {
        alert(`Error: ${error.message}`);
        analyzeBtn.disabled = false;
        analyzeBtn.innerHTML = `
            <svg width="20" height="20" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2">
                <polyline points="22 12 18 12 15 21 9 3 6 12 2 12"></polyline>
            </svg>
            Analyze Code
        `;
    }
}

// Start SSE Streaming
function startStreaming(analysisId) {
    if (eventSource) {
        eventSource.close();
    }

    eventSource = new EventSource(`${API_BASE_URL}/api/analysis/${analysisId}/stream`);

    eventSource.addEventListener('progress', (event) => {
        const data = JSON.parse(event.data);
        updateProgress(data);
    });

    eventSource.addEventListener('error', (event) => {
        console.error('SSE Error:', event);
        if (eventSource.readyState === EventSource.CLOSED) {
            // Connection closed, check if analysis is complete
            checkAnalysisStatus(analysisId);
        }
    });

    eventSource.onerror = (error) => {
        console.error('EventSource error:', error);
        // Try to get final result
        setTimeout(() => checkAnalysisStatus(analysisId), 2000);
    };
}

// Update Progress
function updateProgress(data) {
    const progress = data.progress || 0;
    const status = data.status || 'running';

    // Update progress bar
    document.getElementById('progressFill').style.width = `${progress}%`;
    
    // Update progress text
    const progressText = document.getElementById('progressText');
    if (status === 'completed') {
        progressText.textContent = 'Analysis completed!';
        if (eventSource) {
            eventSource.close();
            eventSource = null;
        }
        // Show results
        setTimeout(() => displayResults(data), 500);
    } else if (status === 'error') {
        progressText.textContent = `Error: ${data.message || 'Analysis failed'}`;
        progressText.style.color = 'var(--danger)';
    } else {
        progressText.textContent = `Analyzing... ${progress}%`;
    }

    // Update steps
    updateProgressSteps(data);
}

// Update Progress Steps
function updateProgressSteps(data) {
    const stepsContainer = document.getElementById('progressSteps');
    const steps = [
        { id: 'input', label: 'Parsing Input', icon: '✓' },
        { id: 'fetch', label: 'Fetching Code', icon: '✓' },
        { id: 'index', label: 'Indexing Code', icon: '✓' },
        { id: 'route', label: 'Routing Analysis', icon: '✓' },
        { id: 'analyze', label: 'Analyzing Code', icon: '⏳' },
        { id: 'aggregate', label: 'Aggregating Results', icon: '✓' },
        { id: 'report', label: 'Generating Report', icon: '✓' }
    ];

    const progress = data.progress || 0;
    const activeStep = Math.floor((progress / 100) * steps.length);

    stepsContainer.innerHTML = steps.map((step, index) => {
        const isActive = index === activeStep && progress < 100;
        const isCompleted = index < activeStep;
        
        return `
            <div class="progress-step ${isActive ? 'active' : ''} ${isCompleted ? 'completed' : ''}">
                <div class="step-icon">${isCompleted ? '✓' : isActive ? '⏳' : '○'}</div>
                <span>${step.label}</span>
            </div>
        `;
    }).join('');
}

// Check Analysis Status
async function checkAnalysisStatus(analysisId) {
    try {
        const response = await fetch(`${API_BASE_URL}/api/analysis/${analysisId}?format=json`);
        if (response.ok) {
            const data = await response.json();
            if (data.status === 'completed' || data.report_json) {
                displayResults({ status: 'completed', report_json: data });
            }
        }
    } catch (error) {
        console.error('Error checking analysis status:', error);
    }
}

// Display Results
function displayResults(data) {
    currentResults = data;
    const report = data.report_json || data;

    // Hide progress, show results
    document.getElementById('progressSection').style.display = 'none';
    document.getElementById('resultsSection').style.display = 'block';
    document.getElementById('resultsSection').classList.add('fade-in');

    // Scroll to results
    document.getElementById('resultsSection').scrollIntoView({ behavior: 'smooth' });

    // Update summary
    updateSummary(report);

    // Update issues
    updateIssues(report);

    // Update reports
    updateReports(data);

    // Re-enable analyze button
    const analyzeBtn = document.getElementById('analyzeBtn');
    analyzeBtn.disabled = false;
    analyzeBtn.innerHTML = `
        <svg width="20" height="20" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2">
            <polyline points="22 12 18 12 15 21 9 3 6 12 2 12"></polyline>
        </svg>
        Analyze Code
    `;
}

// Update Summary
function updateSummary(report) {
    const metrics = report.metrics || {};
    const summaryGrid = document.getElementById('summaryGrid');

    const summaryCards = [
        { label: 'Total Issues', value: metrics.total_issues || 0, class: '' },
        { label: 'Critical', value: metrics.critical_count || 0, class: 'critical' },
        { label: 'High', value: metrics.high_count || 0, class: 'high' },
        { label: 'Medium', value: metrics.medium_count || 0, class: 'medium' },
        { label: 'Low', value: metrics.low_count || 0, class: 'low' },
        { label: 'Files Analyzed', value: report.files_analyzed || 0, class: '' },
        { label: 'Analysis Time', value: `${(report.analysis_time || 0).toFixed(2)}s`, class: '' },
        { label: 'Model Used', value: report.model_used || 'unknown', class: '' }
    ];

    summaryGrid.innerHTML = summaryCards.map(card => `
        <div class="summary-card ${card.class}">
            <div class="summary-card-label">${card.label}</div>
            <div class="summary-card-value">${card.value}</div>
        </div>
    `).join('');
}

// Update Issues
function updateIssues(report) {
    const issues = report.issues || [];
    const issuesList = document.getElementById('issuesList');
    const filterButtons = document.getElementById('filterButtons');

    // Create filter buttons
    const severities = ['all', 'critical', 'high', 'medium', 'low'];
    const categories = ['all', 'security', 'quality', 'performance', 'architecture', 'dependency'];
    
    const allFilters = [...severities, ...categories];
    filterButtons.innerHTML = allFilters.map(filter => `
        <button class="filter-btn ${filter === 'all' ? 'active' : ''}" data-filter="${filter}">
            ${filter.charAt(0).toUpperCase() + filter.slice(1)}
        </button>
    `).join('');

    // Filter event listeners
    document.querySelectorAll('.filter-btn').forEach(btn => {
        btn.addEventListener('click', () => {
            document.querySelectorAll('.filter-btn').forEach(b => b.classList.remove('active'));
            btn.classList.add('active');
            filterIssues(issues, btn.dataset.filter);
        });
    });

    // Display all issues initially
    displayIssues(issues);
}

// Display Issues
function displayIssues(issues) {
    const issuesList = document.getElementById('issuesList');
    
    if (issues.length === 0) {
        issuesList.innerHTML = `
            <div class="issue-card" style="text-align: center; padding: 3rem;">
                <h3 style="color: var(--success); margin-bottom: 0.5rem;">✓ No Issues Found</h3>
                <p style="color: var(--text-secondary);">Your code looks good!</p>
            </div>
        `;
        return;
    }

    issuesList.innerHTML = issues.map(issue => {
        const severity = (issue.severity || 'medium').toLowerCase();
        const type = (issue.type || 'unknown').toLowerCase();
        
        return `
            <div class="issue-card ${severity}" data-severity="${severity}" data-type="${type}">
                <div class="issue-header">
                    <div class="issue-title">${escapeHtml(issue.message || 'Issue detected')}</div>
                    <span class="issue-badge ${severity}">${severity}</span>
                </div>
                <div class="issue-message">Type: ${type}</div>
                ${issue.location ? `<div class="issue-location">📍 ${escapeHtml(issue.location)}</div>` : ''}
                ${issue.suggestion ? `
                    <div class="issue-suggestion">
                        <strong>💡 Suggestion:</strong> ${escapeHtml(issue.suggestion)}
                    </div>
                ` : ''}
            </div>
        `;
    }).join('');
}

// Filter Issues
function filterIssues(issues, filter) {
    const filtered = issues.filter(issue => {
        if (filter === 'all') return true;
        
        const severity = (issue.severity || 'medium').toLowerCase();
        const type = (issue.type || 'unknown').toLowerCase();
        
        return severity === filter || type === filter;
    });

    displayIssues(filtered);
}

// Update Reports
function updateReports(data) {
    // Summary
    const summary = data.report_json?.summary || data.report_markdown || 'No summary available';
    document.getElementById('reportSummary').innerHTML = `
        <div class="markdown-content">
            <pre style="white-space: pre-wrap; font-family: inherit;">${escapeHtml(summary)}</pre>
        </div>
    `;

    // JSON
    document.getElementById('jsonContent').textContent = JSON.stringify(data.report_json || {}, null, 2);

    // Markdown
    const markdownContent = data.report_markdown || '';
    document.getElementById('markdownContent').innerHTML = markdownContent
        .replace(/\n/g, '<br>')
        .replace(/```([^`]+)```/g, '<pre><code>$1</code></pre>')
        .replace(/`([^`]+)`/g, '<code>$1</code>')
        .replace(/\*\*(.+?)\*\*/g, '<strong>$1</strong>')
        .replace(/\*(.+?)\*/g, '<em>$1</em>');

    // SARIF
    document.getElementById('sarifContent').textContent = JSON.stringify(data.report_sarif || {}, null, 2);
}

// Switch Report Tab
function switchReportTab(tab) {
    document.querySelectorAll('.report-tab').forEach(t => {
        t.classList.toggle('active', t.dataset.report === tab);
    });

    document.querySelectorAll('.report-panel').forEach(p => {
        p.classList.toggle('active', p.id === `report${tab.charAt(0).toUpperCase() + tab.slice(1)}`);
    });
}

// Export Results
function exportResults() {
    if (!currentResults) return;

    const format = document.querySelector('.report-tab.active').dataset.report;
    let content, filename, mimeType;

    if (format === 'json') {
        content = JSON.stringify(currentResults.report_json || {}, null, 2);
        filename = `analysis-${currentAnalysisId}.json`;
        mimeType = 'application/json';
    } else if (format === 'markdown') {
        content = currentResults.report_markdown || '';
        filename = `analysis-${currentAnalysisId}.md`;
        mimeType = 'text/markdown';
    } else if (format === 'sarif') {
        content = JSON.stringify(currentResults.report_sarif || {}, null, 2);
        filename = `analysis-${currentAnalysisId}.sarif.json`;
        mimeType = 'application/json';
    } else {
        content = currentResults.report_json?.summary || '';
        filename = `analysis-${currentAnalysisId}.txt`;
        mimeType = 'text/plain';
    }

    const blob = new Blob([content], { type: mimeType });
    const url = URL.createObjectURL(blob);
    const a = document.createElement('a');
    a.href = url;
    a.download = filename;
    document.body.appendChild(a);
    a.click();
    document.body.removeChild(a);
    URL.revokeObjectURL(url);
}

// Reset Analysis
function resetAnalysis() {
    currentAnalysisId = null;
    currentResults = null;
    
    if (eventSource) {
        eventSource.close();
        eventSource = null;
    }

    document.getElementById('progressSection').style.display = 'none';
    document.getElementById('resultsSection').style.display = 'none';
    document.getElementById('codeInput').value = '';
    document.getElementById('githubUrl').value = '';
    
    // Scroll to top
    window.scrollTo({ top: 0, behavior: 'smooth' });
}

// Utility: Escape HTML
function escapeHtml(text) {
    const div = document.createElement('div');
    div.textContent = text;
    return div.innerHTML;
}

