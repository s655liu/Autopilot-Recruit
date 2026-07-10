import React, { useState } from 'react';
import type { Job } from '../services/api';
import { createJob } from '../services/api';

interface JobOpeningsProps {
  jobs: Job[];
  onJobCreated: () => void;
}

export const JobOpenings: React.FC<JobOpeningsProps> = ({ jobs, onJobCreated }) => {
  const [title, setTitle] = useState('');
  const [description, setDescription] = useState('');
  const [loading, setLoading] = useState(false);
  const [expandedJobId, setExpandedJobId] = useState<number | null>(null);

  const handleTxtFileUpload = (e: React.ChangeEvent<HTMLInputElement>) => {
    const file = e.target.files?.[0];
    if (!file) return;

    const reader = new FileReader();
    reader.onload = (event) => {
      const text = event.target?.result as string;
      setDescription(text);
      // Automatically infer a title from the filename if empty
      if (!title) {
        const baseName = file.name.replace(/\.[^/.]+$/, "").replace(/[_-]/g, " ");
        setTitle(baseName.charAt(0).toUpperCase() + baseName.slice(1));
      }
    };
    reader.readAsText(file);
    // Clear input
    e.target.value = '';
  };

  const handleSubmit = (e: React.FormEvent) => {
    e.preventDefault();
    if (!title.trim() || !description.trim()) return;

    setLoading(true);
    createJob(title, description)
      .then((newJob) => {
        alert(`Successfully created job opening: ${newJob.title}`);
        setTitle('');
        setDescription('');
        onJobCreated();
      })
      .catch(err => {
        alert("Error creating job opening: " + err.message);
      })
      .finally(() => {
        setLoading(false);
      });
  };

  const toggleExpand = (id: number) => {
    setExpandedJobId(prev => (prev === id ? null : id));
  };

  return (
    <div>
      <div className="card">
        <h3>➕ Add New Job Opening</h3>
        <p style={{ color: 'var(--text-secondary)', marginBottom: '15px', fontSize: '0.88rem' }}>
          Enter details or upload a text file description to parse it using Qwen Job Extractor Agent.
        </p>

        <form onSubmit={handleSubmit}>
          <div className="form-group">
            <label className="form-label">Job Title / Role Name</label>
            <input
              type="text"
              placeholder="e.g. Lead Devops Engineer, React Developer"
              value={title}
              required
              onChange={e => setTitle(e.target.value)}
            />
          </div>

          <div className="form-group">
            <label className="form-label">Upload Description File (.txt)</label>
            <input
              type="file"
              accept=".txt"
              onChange={handleTxtFileUpload}
              style={{ fontSize: '0.85rem' }}
            />
          </div>

          <div className="form-group">
            <label className="form-label">Or Paste Job Description Text</label>
            <textarea
              rows={6}
              placeholder="Paste responsibilities, stack requirements, and years of experience details..."
              value={description}
              required
              onChange={e => setDescription(e.target.value)}
            />
          </div>

          <button
            type="submit"
            className="btn btn-primary"
            disabled={loading || !title.trim() || !description.trim()}
          >
            {loading ? "⚡ Running Job Extractor Agent..." : "Create Job Opening"}
          </button>
        </form>
      </div>

      <div className="card">
        <h3>💼 Active Job Openings ({jobs.length})</h3>
        <p style={{ color: 'var(--text-secondary)', marginBottom: '20px', fontSize: '0.88rem' }}>
          Future candidate resumes uploaded under these roles will be scored dynamically against these criteria.
        </p>

        {jobs.length === 0 ? (
          <p style={{ color: 'var(--text-muted)' }}>No active job openings listed. Use the form above to add a role.</p>
        ) : (
          <div style={{ display: 'flex', flexDirection: 'column', gap: '15px' }}>
            {jobs.map(job => {
              const reqs = job.requirements || {};
              const isExpanded = expandedJobId === job.id;

              return (
                <div key={job.id} className="expander" style={{ borderColor: 'rgba(255,255,255,0.05)' }}>
                  <div className="expander-header" onClick={() => toggleExpand(job.id)} style={{ padding: '16px' }}>
                    <div style={{ display: 'flex', flexDirection: 'column', gap: '4px', textAlign: 'left' }}>
                      <span style={{ fontSize: '1.05rem', fontWeight: 600, color: 'var(--text-primary)' }}>
                        {job.title} <span style={{ color: 'var(--text-muted)', fontSize: '0.8rem' }}>(ID: {job.id})</span>
                      </span>
                      <span style={{ fontSize: '0.78rem', color: 'var(--text-muted)' }}>
                        Created at: {new Date(job.created_at).toLocaleDateString()}
                      </span>
                    </div>
                    <span>{isExpanded ? '▲' : '▼'}</span>
                  </div>

                  {isExpanded && (
                    <div className="expander-content" style={{ padding: '20px' }}>
                      <div className="info-row">
                        <div className="info-label">Extracted Role:</div>
                        <div className="info-val" style={{ fontWeight: 600, color: 'var(--color-accent)' }}>
                          {reqs.role_name || 'N/A'}
                        </div>
                      </div>
                      <div className="info-row">
                        <div className="info-label">Min Experience:</div>
                        <div className="info-val">{reqs.min_years_experience !== undefined ? `${reqs.min_years_experience} years` : 'N/A'}</div>
                      </div>
                      <div className="info-row">
                        <div className="info-label">Education Pref:</div>
                        <div className="info-val">{reqs.required_education || 'N/A'}</div>
                      </div>
                      <div style={{ marginTop: '10px' }}>
                        <div className="info-label" style={{ marginBottom: '6px' }}>Preferred Skills:</div>
                        <div className="tag-container">
                          {reqs.required_skills && reqs.required_skills.length > 0 ? (
                            reqs.required_skills.map((s, idx) => (
                              <span key={idx} className="tag-skill" style={{ backgroundColor: 'rgba(99,102,241,0.08)', color: '#818cf8', borderColor: 'rgba(99,102,241,0.15)' }}>
                                {s}
                              </span>
                            ))
                          ) : (
                            <span style={{ color: 'var(--text-muted)' }}>None extracted</span>
                          )}
                        </div>
                      </div>

                      <hr className="divider" />

                      <div>
                        <strong style={{ fontSize: '0.85rem', color: 'var(--text-secondary)' }}>Raw Job Description Text:</strong>
                        <pre style={{
                          whiteSpace: 'pre-wrap',
                          fontFamily: 'inherit',
                          fontSize: '0.85rem',
                          color: 'var(--text-secondary)',
                          background: 'rgba(0,0,0,0.15)',
                          padding: '12px',
                          borderRadius: '6px',
                          marginTop: '6px',
                          border: '1px solid var(--border-color)'
                        }}>
                          {job.raw_description}
                        </pre>
                      </div>
                    </div>
                  )}
                </div>
              );
            })}
          </div>
        )}
      </div>
    </div>
  );
};
