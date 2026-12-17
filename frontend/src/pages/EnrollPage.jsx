import React, { useState, useEffect } from 'react';
import { enrollSpeaker, listSpeakers, deleteSpeaker } from '../api';
import AudioRecorder from '../components/AudioRecorder';
import { FaTrash, FaUser } from 'react-icons/fa';

export default function EnrollPage() {
  const [name, setName] = useState('');
  const [audioBlob, setAudioBlob] = useState(null);
  const [recorderKey, setRecorderKey] = useState(0);
  const [speakers, setSpeakers] = useState([]);
  const [loading, setLoading] = useState(false);
  const [message, setMessage] = useState({ text: '', type: '' });

  const fetchSpeakers = async () => {
    try {
      const data = await listSpeakers();
      setSpeakers(data.speakers || []);
    } catch (err) {
      console.error("Failed to fetch speakers", err);
    }
  };

  useEffect(() => {
    fetchSpeakers();
  }, []);

  const handleEnroll = async () => {
    if (!name.trim() || !audioBlob) {
      setMessage({ text: 'Please provide both name and audio recording.', type: 'error' });
      return;
    }
    
    setLoading(true);
    setMessage({ text: '', type: '' });
    
    try {
      await enrollSpeaker(name, audioBlob);
      setMessage({ text: 'Speaker enrolled successfully!', type: 'success' });
      setName('');
      setAudioBlob(null);
      setRecorderKey(prev => prev + 1);
      fetchSpeakers();
    } catch (err) {
      setMessage({ text: err.response?.data?.detail || 'Enrollment failed.', type: 'error' });
    } finally {
      setLoading(false);
    }
  };

  const handleDelete = async (id) => {
    if(window.confirm('Are you sure you want to delete this speaker?')) {
      try {
        await deleteSpeaker(id);
        fetchSpeakers();
      } catch (err) {
        setMessage({ text: 'Failed to delete speaker.', type: 'error' });
      }
    }
  };

  return (
    <div>
      <h1 className="page-title">Enroll New Speaker</h1>
      
      <div className="card">
        <div className="input-group">
          <label>Speaker Name</label>
          <input 
            type="text" 
            className="input-field" 
            value={name} 
            onChange={(e) => setName(e.target.value)} 
            placeholder="Enter full name"
          />
        </div>
        
        <div style={{ marginBottom: '1.5rem' }}>
          <label style={{ display: 'block', marginBottom: '0.5rem', color: 'var(--text-muted)' }}>
            Voice Sample
          </label>
          <p style={{ fontSize: '0.9rem', color: 'var(--text-muted)', marginBottom: '1rem' }}>
            Record at least 3 seconds of clear speech.
          </p>
          <AudioRecorder 
            onRecordingComplete={setAudioBlob} 
            key={recorderKey}
          />
          {audioBlob && (
            <p style={{ color: 'var(--success-color)', fontSize: '0.9rem', marginTop: '0.8rem', fontWeight: '500' }}>
              ✓ Voice sample captured & ready to enroll
            </p>
          )}
        </div>

        {message.text && (
          <div style={{ padding: '1rem', marginBottom: '1rem', borderRadius: '8px', backgroundColor: message.type === 'error' ? 'rgba(255, 71, 87, 0.1)' : 'rgba(46, 213, 115, 0.1)', color: message.type === 'error' ? 'var(--danger-color)' : 'var(--success-color)' }}>
            {message.text}
          </div>
        )}

        <button 
          className="btn btn-primary" 
          style={{ width: '100%' }} 
          onClick={handleEnroll}
          disabled={loading || !audioBlob || !name}
        >
          {loading ? 'Enrolling...' : 'Enroll Speaker'}
        </button>
      </div>

      <h2 style={{ marginTop: '3rem', marginBottom: '1.5rem' }}>Enrolled Speakers</h2>
      <div className="card" style={{ padding: 0, overflow: 'hidden' }}>
        <div className="table-container">
          <table>
            <thead>
              <tr>
                <th>ID</th>
                <th>Name</th>
                <th style={{ width: '100px', textAlign: 'right' }}>Actions</th>
              </tr>
            </thead>
            <tbody>
              {speakers.length === 0 ? (
                <tr><td colSpan="3" style={{ textAlign: 'center', color: 'var(--text-muted)' }}>No speakers enrolled yet.</td></tr>
              ) : (
                speakers.map(s => (
                  <tr key={s.id}>
                    <td>{s.id}</td>
                    <td><FaUser style={{ marginRight: '8px', color: 'var(--text-muted)'}} /> {s.name}</td>
                    <td style={{ textAlign: 'right' }}>
                      <button className="btn btn-outline" style={{ color: 'var(--danger-color)', padding: '0.4rem 0.8rem' }} onClick={() => handleDelete(s.id)}>
                        <FaTrash />
                      </button>
                    </td>
                  </tr>
                ))
              )}
            </tbody>
          </table>
        </div>
      </div>
    </div>
  );
}
