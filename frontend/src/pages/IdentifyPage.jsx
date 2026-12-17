import React, { useState } from 'react';
import { identifySpeaker } from '../api';
import AudioRecorder from '../components/AudioRecorder';
import { FaCheckCircle, FaTimesCircle, FaSpinner } from 'react-icons/fa';

export default function IdentifyPage() {
  const [eventName, setEventName] = useState('General');
  const [loading, setLoading] = useState(false);
  const [result, setResult] = useState(null);
  const [error, setError] = useState('');

  const handleIdentify = async (blob) => {
    setLoading(true);
    setResult(null);
    setError('');

    try {
      const data = await identifySpeaker(blob, eventName || 'General');
      setResult({
        match: data.identified,
        speaker_name: data.speaker,
        confidence: data.confidence
      });
    } catch (err) {
      setError(err.response?.data?.detail || 'An error occurred during identification.');
    } finally {
      setLoading(false);
    }
  };

  return (
    <div>
      <h1 className="page-title">Identify Speaker</h1>
      
      <div className="card">
        <div className="input-group">
          <label>Event Name</label>
          <input 
            type="text" 
            className="input-field" 
            value={eventName} 
            onChange={(e) => setEventName(e.target.value)} 
            placeholder="e.g. Weekly Sync"
          />
        </div>
        
        <div style={{ marginTop: '2rem' }}>
          <AudioRecorder onRecordingComplete={handleIdentify} />
        </div>
      </div>

      {loading && (
        <div className="card result-card">
          <FaSpinner className="result-icon" style={{ animation: 'spin 1s linear infinite', color: 'var(--primary-color)' }} />
          <h2>Analyzing Voice...</h2>
          <style>{`@keyframes spin { 100% { transform: rotate(360deg); } }`}</style>
        </div>
      )}

      {error && (
        <div className="card result-card" style={{ borderColor: 'var(--danger-color)' }}>
          <FaTimesCircle className="result-icon result-error" />
          <h2>Error</h2>
          <p>{error}</p>
        </div>
      )}

      {result && (
        <div className={`card result-card ${result.match ? '' : 'error-card'}`} style={{ borderColor: result.match ? 'var(--success-color)' : 'var(--danger-color)' }}>
          {result.match ? (
            <>
              <FaCheckCircle className="result-icon result-success" />
              <h2>{result.speaker_name}</h2>
              <p style={{ color: 'var(--text-muted)', fontSize: '1.2rem' }}>
                Confidence: {(result.confidence * 100).toFixed(1)}%
              </p>
              <div style={{ marginTop: '1rem', padding: '0.5rem 1rem', backgroundColor: 'rgba(46, 213, 115, 0.1)', color: 'var(--success-color)', display: 'inline-block', borderRadius: '20px', fontWeight: 'bold' }}>
                Attendance Marked!
              </div>
            </>
          ) : (
            <>
              <FaTimesCircle className="result-icon result-error" />
              <h2>Unknown Speaker</h2>
              <p style={{ color: 'var(--text-muted)' }}>Could not securely match voice to an enrolled profile.</p>
            </>
          )}
        </div>
      )}
    </div>
  );
}
