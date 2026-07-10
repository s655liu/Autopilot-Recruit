import React, { useState, useEffect } from 'react';
import type { Candidate, DecisionLog, Job } from './services/api';
import {
  fetchCandidates,
  fetchLogs,
  uploadCandidateResume,
  approveCandidate,
  rejectCandidate,
  bookSlot,
  resetSystem,
  fetchJobs
} from './services/api';
import { Dashboard } from './components/Dashboard';
import { PipelineTable } from './components/PipelineTable';
import { ReviewQueue } from './components/ReviewQueue';
import { Scheduler } from './components/Scheduler';
import { CandidateQA } from './components/CandidateQA';
import { JobOpenings } from './components/JobOpenings';

export default function App() {
  const [candidates, setCandidates] = useState<Candidate[]>([]);
  const [logs, setLogs] = useState<DecisionLog[]>([]);
  const [jobs, setJobs] = useState<Job[]>([]);
  const [selectedJobId, setSelectedJobId] = useState<number | ''>('');
  const [selectedLogId, setSelectedLogId] = useState<number | ''>('');
  const [activeTab, setActiveTab] = useState<'pipeline' | 'jobs' | 'review' | 'schedule' | 'qa' | 'logs'>('pipeline');
  
  const [uploading, setUploading] = useState(false);
  const [resetting, setResetting] = useState(false);

  // Load initial data
  const loadData = () => {
    fetchCandidates()
      .then(data => setCandidates(data))
      .catch(err => console.error("Error fetching candidates:", err));
      
    fetchLogs()
      .then(data => {
        setLogs(data);
        if (data.length > 0 && selectedLogId === '') {
          setSelectedLogId(data[0].id);
        }
      })
      .catch(err => console.error("Error fetching logs:", err));

    fetchJobs()
      .then(data => {
        setJobs(data);
        if (data.length > 0 && selectedJobId === '') {
          setSelectedJobId(data[0].id);
        }
      })
      .catch(err => console.error("Error fetching jobs:", err));
  };

  useEffect(() => {
    loadData();
    // Auto-refresh candidate lists every 15 seconds to sync background updates if any
    const interval = setInterval(loadData, 15000);
    return () => clearInterval(interval);
  }, []);

  // Handle PDF upload
  const handleFileUpload = (e: React.ChangeEvent<HTMLInputElement>) => {
    const file = e.target.files?.[0];
    if (!file) return;
    if (!selectedJobId) {
      alert("Please select a Job Opening in the sidebar before uploading.");
      return;
    }

    setUploading(true);
    uploadCandidateResume(file, selectedJobId)
      .then(newCand => {
        alert(`Successfully processed candidate: ${newCand.name || 'Candidate'}`);
        loadData();
        // Clear file input
        e.target.value = '';
      })
      .catch(err => {
        alert("Upload error: " + err.message);
      })
      .finally(() => {
        setUploading(false);
      });
  };

  // Human routing actions
  const handleApprove = (id: number) => {
    approveCandidate(id)
      .then(() => {
        alert("Candidate approved and scheduling email draft created.");
        loadData();
        setActiveTab('schedule');
      })
      .catch(err => alert("Approval failed: " + err.message));
  };

  const handleReject = (id: number) => {
    rejectCandidate(id)
      .then(() => {
        alert("Candidate rejected.");
        loadData();
      })
      .catch(err => alert("Rejection failed: " + err.message));
  };

  // Booking scheduler action
  const handleBook = (
    candidateId: number,
    slotTime: string,
    emailSubject: string,
    emailBody: string,
    proposedSlots: string[]
  ) => {
    bookSlot(candidateId, slotTime, emailSubject, emailBody, proposedSlots)
      .then(() => {
        alert(`Successfully scheduled interview on: ${slotTime}`);
        loadData();
        setActiveTab('pipeline');
      })
      .catch(err => alert("Booking failed: " + err.message));
  };

  // Reset database action
  const handleReset = () => {
    if (!window.confirm("Are you sure you want to reset the database and reseed calendar slots? This will wipe all candidates and inquiries.")) return;
    
    setResetting(true);
    resetSystem()
      .then(() => {
        alert("System reset complete!");
        setCandidates([]);
        setLogs([]);
        setSelectedLogId('');
        loadData();
        setActiveTab('pipeline');
      })
      .catch(err => alert("Reset failed: " + err.message))
      .finally(() => setResetting(false));
  };

  const selectedLog = logs.find(l => l.id === selectedLogId);

  return (
    <div className="app-container">
      {/* Sidebar Admin Console */}
      <aside className="sidebar">
        <div className="sidebar-header">
          <img src="https://img.icons8.com/nolan/96/artificial-intelligence.png" alt="AI Icon" />
          <h1>Admin Console</h1>
        </div>
        
        <hr className="divider" />

        <div className="sidebar-section">
          <h3>📥 Candidate Intake</h3>
          <p style={{ fontSize: '0.8rem', color: 'var(--text-secondary)' }}>
            Upload candidate resume in PDF format to initiate the intake pipeline.
          </p>
          <div className="form-group" style={{ margin: '8px 0' }}>
            <label className="form-label" style={{ fontSize: '0.75rem' }}>Select Target Job Role:</label>
            {jobs.length === 0 ? (
              <p style={{ color: 'var(--color-danger)', fontSize: '0.8rem' }}>No jobs active. Create one first!</p>
            ) : (
              <select
                value={selectedJobId}
                onChange={e => setSelectedJobId(Number(e.target.value))}
                disabled={uploading}
                style={{ fontSize: '0.8rem', padding: '6px 10px' }}
              >
                {jobs.map(j => (
                  <option key={j.id} value={j.id}>{j.title}</option>
                ))}
              </select>
            )}
          </div>
          <input
            type="file"
            accept=".pdf"
            disabled={uploading || jobs.length === 0}
            onChange={handleFileUpload}
            style={{ fontSize: '0.8rem' }}
          />
          {uploading && (
            <p style={{ color: 'var(--color-accent)', fontSize: '0.82rem', fontWeight: 500 }}>
              ⏳ Processing resume pipeline...
            </p>
          )}
        </div>

        <hr className="divider" />

        <div className="sidebar-section">
          <h3>⚙️ System Control</h3>
          <button
            className="btn btn-secondary"
            onClick={handleReset}
            disabled={resetting}
            style={{ width: '100%', fontSize: '0.85rem' }}
          >
            {resetting ? "Resetting..." : "Reset Database & Reseed Slots"}
          </button>
        </div>

        <hr className="divider" style={{ marginTop: 'auto' }} />

        <div className="sidebar-section">
          <h3>⚙️ System Role Funnels</h3>
          <p style={{ fontSize: '0.8rem', color: 'var(--text-secondary)' }}>
            Dynamic multi-role evaluation is active. Manage descriptions inside the **Job Openings** tab.
          </p>
        </div>
      </aside>

      {/* Main Panel */}
      <main className="main-content">
        <div className="header-container">
          <div className="header-title">Autopilot Recruit Dashboard</div>
          <div className="header-subtitle">
            Qwen-powered candidate intake screening, decision auditing, and autonomous interview scheduling
          </div>
        </div>

        {/* Interactive Dashboard Metrics Grid */}
        <Dashboard candidates={candidates} />

        {/* Tab Selection Row */}
        <div className="tabs-header">
          <button
            className={`tab-btn ${activeTab === 'pipeline' ? 'active' : ''}`}
            onClick={() => setActiveTab('pipeline')}
          >
            📋 Candidate Pipeline
          </button>
          <button
            className={`tab-btn ${activeTab === 'jobs' ? 'active' : ''}`}
            onClick={() => setActiveTab('jobs')}
          >
            💼 Job Openings
          </button>
          <button
            className={`tab-btn ${activeTab === 'review' ? 'active' : ''}`}
            onClick={() => setActiveTab('review')}
          >
            ⚖️ Human Review Queue
          </button>
          <button
            className={`tab-btn ${activeTab === 'schedule' ? 'active' : ''}`}
            onClick={() => setActiveTab('schedule')}
          >
            📅 Interview Scheduler
          </button>
          <button
            className={`tab-btn ${activeTab === 'qa' ? 'active' : ''}`}
            onClick={() => setActiveTab('qa')}
          >
            💬 Candidate Q&A Portal
          </button>
          <button
            className={`tab-btn ${activeTab === 'logs' ? 'active' : ''}`}
            onClick={() => setActiveTab('logs')}
          >
            📊 Decision Logs
          </button>
        </div>

        {/* Render Active Tab */}
        {activeTab === 'pipeline' && (
          <PipelineTable candidates={candidates} />
        )}

        {activeTab === 'jobs' && (
          <JobOpenings
            jobs={jobs}
            onJobCreated={loadData}
          />
        )}

        {activeTab === 'review' && (
          <ReviewQueue
            candidates={candidates}
            onApprove={handleApprove}
            onReject={handleReject}
          />
        )}

        {activeTab === 'schedule' && (
          <Scheduler
            candidates={candidates}
            onBook={handleBook}
          />
        )}

        {activeTab === 'qa' && (
          <CandidateQA candidates={candidates} />
        )}

        {activeTab === 'logs' && (
          <div className="card">
            <h3>🛡️ LLM Audit & Decision Log Trail</h3>
            <p style={{ color: 'var(--text-secondary)', marginBottom: '20px', fontSize: '0.9rem' }}>
              All LLM reasoning, inputs, and raw JSON outputs are fully tracked to ensure transparency and debuggability.
            </p>

            {logs.length === 0 ? (
              <p style={{ color: 'var(--text-secondary)' }}>No decision logs recorded yet.</p>
            ) : (
              <div>
                <div className="form-group">
                  <label className="form-label">Inspect Decision Call Event:</label>
                  <select
                    value={selectedLogId}
                    onChange={e => setSelectedLogId(Number(e.target.value))}
                  >
                    {logs.map(log => (
                      <option key={log.id} value={log.id}>
                        Call #{log.id} - {log.agent_name} Agent (Candidate ID: {log.candidate_id || 'N/A'})
                      </option>
                    ))}
                  </select>
                </div>

                {selectedLog && (
                  <div style={{ marginTop: '20px' }}>
                    <div style={{ display: 'flex', gap: '20px', marginBottom: '15px', fontSize: '0.85rem', color: 'var(--text-secondary)' }}>
                      <div><strong>Agent:</strong> <span style={{ color: 'var(--color-accent)' }}>{selectedLog.agent_name}</span></div>
                      <div><strong>Candidate ID:</strong> {selectedLog.candidate_id || 'N/A'}</div>
                      <div><strong>Timestamp:</strong> {new Date(selectedLog.created_at).toLocaleString()}</div>
                    </div>

                    {selectedLog.error && (
                      <div className="audit-box warn" style={{ marginBottom: '20px' }}>
                        <strong>Logged Error:</strong> {selectedLog.error}
                      </div>
                    )}

                    <div className="form-group">
                      <label className="form-label">Prompt Supplied to LLM</label>
                      <textarea
                        rows={10}
                        readOnly
                        value={selectedLog.prompt}
                        style={{ fontFamily: 'monospace', fontSize: '0.85rem' }}
                      />
                    </div>

                    <div className="form-group">
                      <label className="form-label">Raw LLM Response Received</label>
                      <textarea
                        rows={10}
                        readOnly
                        value={selectedLog.response || 'None'}
                        style={{ fontFamily: 'monospace', fontSize: '0.85rem' }}
                      />
                    </div>
                  </div>
                )}
              </div>
            )}
          </div>
        )}
      </main>
    </div>
  );
}
