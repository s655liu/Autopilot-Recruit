import React, { useState } from 'react';
import type { Candidate } from '../services/api';

interface ReviewQueueProps {
  candidates: Candidate[];
  onApprove: (id: number) => void;
  onReject: (id: number) => void;
}

export const ReviewQueue: React.FC<ReviewQueueProps> = ({ candidates, onApprove, onReject }) => {
  const [expandedQuestions, setExpandedQuestions] = useState<{ [key: number]: boolean }>({});

  const toggleQuestions = (id: number) => {
    setExpandedQuestions(prev => ({ ...prev, [id]: !prev[id] }));
  };

  const reviewCandidates = candidates.filter(c => c.status === 'needs_review');

  if (reviewCandidates.length === 0) {
    return (
      <div className="card" style={{ borderLeft: '4px solid var(--color-success)' }}>
        <h3 style={{ color: 'var(--color-success)', marginBottom: '8px' }}>🎉 All caught up!</h3>
        <p style={{ color: 'var(--text-secondary)' }}>No candidates are currently waiting in the manual review queue.</p>
      </div>
    );
  }

  return (
    <div>
      <p style={{ color: 'var(--text-secondary)', marginBottom: '20px' }}>
        There are <strong>{reviewCandidates.length}</strong> candidate profiles waiting for manual audit and routing.
      </p>

      {reviewCandidates.map(cand => {
        const questions = cand.interview_questions;
        const isBiased = cand.audit_is_biased === 1;
        const biasReason = cand.audit_bias_detected || 'None';
        const adjustedScore = cand.audit_adjusted_score;

        return (
          <div key={cand.id} className="card" style={{ marginBottom: '25px', borderColor: 'var(--color-warning)' }}>
            <div className="card-title-row">
              <div style={{ display: 'flex', flexDirection: 'column', gap: '4px', textAlign: 'left' }}>
                <h3 style={{ margin: 0 }}>👤 {cand.name} <span style={{ color: 'var(--text-muted)', fontSize: '0.9rem' }}>(ID: {cand.id})</span></h3>
                <span style={{ fontSize: '0.82rem', color: 'var(--color-accent)' }}>Role Applied: {cand.job_title || 'Backend Engineer'}</span>
              </div>
              <span className="badge badge-needs-review">
                SCORE: {cand.score}/100 | CONFIDENCE: {cand.confidence}%
              </span>
            </div>
            
            <hr className="divider" />
            
            <div className="info-row"><div className="info-label">Education:</div><div className="info-val">{cand.education || 'Not specified'}</div></div>
            <div className="info-row"><div className="info-label">Experience:</div><div className="info-val">{cand.years_experience !== null ? `${cand.years_experience} years` : 'Not specified'}</div></div>
            
            {/* Skills */}
            <div style={{ marginTop: '12px' }}>
              <div className="info-label" style={{ marginBottom: '6px' }}>Extracted Skills:</div>
              <div className="tag-container">
                {cand.skills && cand.skills.length > 0 ? (
                  cand.skills.map((s, idx) => <span key={idx} className="tag-skill">{s}</span>)
                ) : (
                  <span style={{ color: 'var(--text-muted)' }}>None listed</span>
                )}
              </div>
            </div>

            {/* Red Flags */}
            {cand.red_flags && cand.red_flags.length > 0 && (
              <div style={{ marginTop: '12px' }}>
                <div className="info-label" style={{ marginBottom: '6px' }}>Red Flags / Gaps:</div>
                <div className="tag-container">
                  {cand.red_flags.map((rf, idx) => <span key={idx} className="tag-redflag">⚠️ {rf}</span>)}
                </div>
              </div>
            )}

            {/* Scorer Reasoning */}
            <div style={{
              background: 'rgba(0,0,0,0.2)',
              padding: '15px',
              borderRadius: '8px',
              marginTop: '15px',
              borderLeft: '4px solid #fb923c'
            }}>
              <strong>Scorer Agent Reasoning:</strong>
              <p style={{ fontSize: '0.92rem', color: '#d1d5db', marginTop: '6px' }}>{cand.reasoning}</p>
            </div>

            {/* Bias Auditor Section */}
            {isBiased ? (
              <div className="audit-box warn">
                <strong>⚠️ Bias Auditor Warning:</strong>
                <p style={{ marginTop: '4px' }}>{biasReason}</p>
                <div style={{ fontWeight: 600, color: 'var(--color-warning)', marginTop: '6px' }}>
                  Adjusted score is corrected to: {adjustedScore}/100
                </div>
              </div>
            ) : (
              <div className="audit-box pass">
                <strong>✅ Bias Auditor Check:</strong> Passed fairness audit (No scoring bias detected).
              </div>
            )}

            {/* Tailored Questions Expander */}
            {questions && (questions.warmup_question || (questions.technical_questions && questions.technical_questions.length > 0)) && (
              <div className="expander">
                <div className="expander-header" onClick={() => toggleQuestions(cand.id)}>
                  <span>💡 Qwen-Generated Tailored Interview Questions</span>
                  <span>{expandedQuestions[cand.id] ? '▲' : '▼'}</span>
                </div>
                {expandedQuestions[cand.id] && (
                  <div className="expander-content">
                    {questions.warmup_question && (
                      <div>
                        <strong>Warm-up / Ice-breaker:</strong>
                        <p style={{ color: 'var(--text-secondary)', marginTop: '4px' }}>{questions.warmup_question}</p>
                      </div>
                    )}
                    {questions.technical_questions && questions.technical_questions.length > 0 && (
                      <div>
                        <strong>Tailored Technical Questions:</strong>
                        <ul style={{ paddingLeft: '20px', marginTop: '4px', color: 'var(--text-secondary)' }}>
                          {questions.technical_questions.map((q: string, idx: number) => <li key={idx}>{q}</li>)}
                        </ul>
                      </div>
                    )}
                    {questions.red_flag_questions && questions.red_flag_questions.length > 0 && (
                      <div>
                        <strong>Red Flag / Experience Inquiries:</strong>
                        <ul style={{ paddingLeft: '20px', marginTop: '4px', color: 'var(--text-secondary)' }}>
                          {questions.red_flag_questions.map((q: string, idx: number) => <li key={idx}>{q}</li>)}
                        </ul>
                      </div>
                    )}
                  </div>
                )}
              </div>
            )}

            {/* Approve/Reject Buttons */}
            <div style={{ display: 'flex', gap: '12px', marginTop: '20px' }}>
              <button className="btn btn-success" onClick={() => onApprove(cand.id)}>Approve & Draft invite</button>
              <button className="btn btn-danger" onClick={() => onReject(cand.id)}>Reject</button>
            </div>
          </div>
        );
      })}
    </div>
  );
};
