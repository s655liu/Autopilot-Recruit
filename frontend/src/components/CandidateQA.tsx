import React, { useState, useEffect } from 'react';
import type { Candidate, Inquiry } from '../services/api';
import { fetchInquiries, askAgentQuestion } from '../services/api';

interface CandidateQAProps {
  candidates: Candidate[];
}

export const CandidateQA: React.FC<CandidateQAProps> = ({ candidates }) => {
  const [selectedCandId, setSelectedCandId] = useState<number | ''>('');
  const [inquiries, setInquiries] = useState<Inquiry[]>([]);
  const [question, setQuestion] = useState('');
  const [loading, setLoading] = useState(false);

  const namedCandidates = candidates.filter(c => c.name);

  // Auto-select the first candidate
  useEffect(() => {
    if (namedCandidates.length > 0 && selectedCandId === '') {
      setSelectedCandId(namedCandidates[0].id);
    }
  }, [namedCandidates, selectedCandId]);

  // Fetch Q&A history when selected candidate changes
  useEffect(() => {
    if (selectedCandId !== '') {
      fetchInquiries(selectedCandId)
        .then(history => setInquiries(history))
        .catch(err => console.error("Error fetching inquiries:", err));
    } else {
      setInquiries([]);
    }
  }, [selectedCandId]);

  const handleSubmit = (e: React.FormEvent) => {
    e.preventDefault();
    if (!question.trim() || selectedCandId === '') return;

    setLoading(true);
    
    askAgentQuestion(selectedCandId, question)
      .then(newInq => {
        setInquiries(prev => [...prev, newInq]);
        setQuestion('');
      })
      .catch(err => {
        alert("Error answering question: " + err.message);
      })
      .finally(() => {
        setLoading(false);
      });
  };

  if (namedCandidates.length === 0) {
    return (
      <div className="card">
        <p style={{ color: 'var(--text-secondary)' }}>No candidates processed yet. Intake a candidate to test the Q&A portal.</p>
      </div>
    );
  }

  return (
    <div className="card">
      <div style={{ marginBottom: '20px' }}>
        <label className="form-label">Select Candidate Profile (Mock Candidate Session):</label>
        <select
          value={selectedCandId}
          onChange={e => setSelectedCandId(Number(e.target.value))}
        >
          {namedCandidates.map(c => (
            <option key={c.id} value={c.id}>
              {c.name} (ID: {c.id})
            </option>
          ))}
        </select>
      </div>

      <div className="chat-container">
        <div className="chat-history">
          {inquiries.length === 0 ? (
            <div style={{ margin: 'auto', textAlign: 'center', color: 'var(--text-muted)' }}>
              <p style={{ fontSize: '2.5rem', marginBottom: '10px' }}>💬</p>
              <p>No questions asked yet. Ask a question below to get an instant AI response from Recruiting Coordinator.</p>
            </div>
          ) : (
            inquiries.map(inq => (
              <React.Fragment key={inq.id}>
                {/* User Message */}
                <div className="chat-message user">
                  <div className="chat-message-meta">Candidate</div>
                  <div>{inq.question}</div>
                </div>
                {/* Assistant Message */}
                <div className="chat-message assistant">
                  <div className="chat-message-meta" style={{ color: 'var(--color-accent)' }}>🤖 Recruiting Support</div>
                  <div>{inq.answer}</div>
                </div>
              </React.Fragment>
            ))
          )}
          {loading && (
            <div className="chat-message assistant" style={{ opacity: 0.6 }}>
              <div className="chat-message-meta" style={{ color: 'var(--color-accent)' }}>🤖 Recruiting Support</div>
              <div>Recruiting Coordinator is typing...</div>
            </div>
          )}
        </div>

        <form onSubmit={handleSubmit} className="chat-input-row">
          <input
            type="text"
            placeholder="Ask about remote work, the 4-day work week, interview process, or benefits..."
            value={question}
            disabled={loading || selectedCandId === ''}
            onChange={e => setQuestion(e.target.value)}
          />
          <button
            type="submit"
            className="btn btn-primary"
            disabled={loading || !question.trim() || selectedCandId === ''}
          >
            Submit Question
          </button>
        </form>
      </div>
    </div>
  );
};
