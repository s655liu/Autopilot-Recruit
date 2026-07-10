import React from 'react';
import type { Candidate } from '../services/api';

interface PipelineTableProps {
  candidates: Candidate[];
}

export const PipelineTable: React.FC<PipelineTableProps> = ({ candidates }) => {
  const getStatusBadge = (status: string) => {
    switch (status) {
      case 'auto_advanced':
        return <span className="badge badge-auto-advanced">Auto Advanced</span>;
      case 'auto_rejected':
        return <span className="badge badge-auto-rejected">Auto Rejected</span>;
      case 'needs_review':
        return <span className="badge badge-needs-review">Needs Review</span>;
      case 'approved':
        return <span className="badge badge-approved">Approved</span>;
      case 'rejected':
        return <span className="badge badge-auto-rejected">Rejected</span>;
      case 'scheduled':
        return <span className="badge badge-scheduled">Scheduled</span>;
      default:
        return <span className="badge">{status.toUpperCase()}</span>;
    }
  };

  const formatDate = (isoStr: string) => {
    try {
      const d = new Date(isoStr);
      return d.toLocaleDateString() + ' ' + d.toLocaleTimeString([], { hour: '2-digit', minute: '2-digit' });
    } catch {
      return isoStr;
    }
  };

  if (candidates.length === 0) {
    return (
      <div className="card">
        <p style={{ color: 'var(--text-secondary)' }}>No candidates processed yet. Upload a PDF resume in the sidebar to begin.</p>
      </div>
    );
  }

  return (
    <div className="card">
      <div className="card-title-row">
        <h3>Intake Pipeline Tracking</h3>
      </div>
      <div className="table-container">
        <table className="custom-table">
          <thead>
            <tr>
              <th>ID</th>
              <th>Name</th>
              <th>Role Applied</th>
              <th>Status</th>
              <th>Experience</th>
              <th>Score</th>
              <th>Confidence</th>
              <th>Processed At</th>
            </tr>
          </thead>
          <tbody>
            {candidates.map((cand) => (
              <tr key={cand.id}>
                <td>{cand.id}</td>
                <td><strong>{cand.name || 'Processing...'}</strong></td>
                <td><span style={{ color: 'var(--color-accent)' }}>{cand.job_title || 'Backend Engineer'}</span></td>
                <td>{getStatusBadge(cand.status)}</td>
                <td>{cand.years_experience !== null ? `${cand.years_experience} yrs` : '-'}</td>
                <td>{cand.score !== null ? `🎯 ${cand.score}/100` : '-'}</td>
                <td>{cand.confidence !== null ? `🛡️ ${cand.confidence}%` : '-'}</td>
                <td>{formatDate(cand.created_at)}</td>
              </tr>
            ))}
          </tbody>
        </table>
      </div>
    </div>
  );
};
