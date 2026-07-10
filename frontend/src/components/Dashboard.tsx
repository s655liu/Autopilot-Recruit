import React from 'react';
import type { Candidate } from '../services/api';

interface DashboardProps {
  candidates: Candidate[];
}

export const Dashboard: React.FC<DashboardProps> = ({ candidates }) => {
  const total = candidates.length;
  const autoAdvanced = candidates.filter(c => c.status === 'auto_advanced').length;
  const autoRejected = candidates.filter(c => c.status === 'auto_rejected').length;
  const inReview = candidates.filter(c => c.status === 'needs_review').length;
  const scheduled = candidates.filter(c => c.status === 'scheduled').length;
  
  // 30 mins saved per automated decision
  const automatedCount = autoAdvanced + autoRejected + scheduled;
  const hoursSaved = (automatedCount * 0.5).toFixed(1);

  return (
    <div className="metrics-grid">
      <div className="metric-card">
        <div className="metric-val blue">{total}</div>
        <div className="metric-label">Total Intake</div>
      </div>
      <div className="metric-card">
        <div className="metric-val green">{autoAdvanced}</div>
        <div className="metric-label">Auto-Advanced</div>
      </div>
      <div className="metric-card">
        <div className="metric-val red">{autoRejected}</div>
        <div className="metric-label">Auto-Rejected</div>
      </div>
      <div className="metric-card">
        <div className="metric-val orange">{inReview}</div>
        <div className="metric-label">Needs Review</div>
      </div>
      <div className="metric-card">
        <div className="metric-val purple">{scheduled}</div>
        <div className="metric-label">Scheduled</div>
      </div>
      <div className="metric-card">
        <div className="metric-val green">{hoursSaved} hrs</div>
        <div className="metric-label">Est. Time Saved</div>
      </div>
    </div>
  );
};
