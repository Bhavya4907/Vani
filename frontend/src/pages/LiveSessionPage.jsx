import React, { useState } from 'react';
import AudioRecorder from '../components/AudioRecorder';
import { processSession } from '../api';
import { FaChartBar, FaUsers, FaClock, FaCheckCircle, FaSpinner, FaComments, FaExclamationTriangle } from 'react-icons/fa';

const LiveSessionPage = () => {
  const [eventName, setEventName] = useState('Meeting Session');
  const [audioBlob, setAudioBlob] = useState(null);
  const [loading, setLoading] = useState(false);
  const [step, setStep] = useState(0);
  const [result, setResult] = useState(null);
  const [errorMessage, setErrorMessage] = useState('');
  
  const handleProcess = async (blobToProcess) => {
    const blob = blobToProcess || audioBlob;
    if (!blob) {
      alert('Please record audio first');
      return;
    }
    
    const activeEventName = eventName.trim() || 'Meeting Session';
    setLoading(true);
    setErrorMessage('');
    setStep(1); // Transcribing
    
    // Step progression animation
    const stepInterval = setInterval(() => {
      setStep(prev => prev < 3 ? prev + 1 : prev);
    }, 2500);

    try {
      const data = await processSession(blob, activeEventName);
      clearInterval(stepInterval);
      setStep(4); // Done
      setResult(data);
    } catch (err) {
      clearInterval(stepInterval);
      console.error(err);
      const detail = err.response?.data?.detail || err.message || 'Failed to process session';
      setErrorMessage(detail);
    } finally {
      setLoading(false);
    }
  };

  const getEmotionColor = (emotion) => {
    switch (emotion) {
      case 'happy': return '#2ed573';
      case 'angry': return '#ff4757';
      case 'sad': return '#3742fa';
      default: return '#a0a0b0';
    }
  };

  const getSpeakerColor = (speaker) => {
    if (speaker === 'Unknown') return '#a0a0b0';
    // Simple hash to assign consistent color
    let hash = 0;
    for (let i = 0; i < speaker.length; i++) {
      hash = speaker.charCodeAt(i) + ((hash << 5) - hash);
    }
    const hue = Math.abs(hash % 360);
    return `hsl(${hue}, 70%, 60%)`;
  };

  const formatTime = (seconds) => {
    const mins = Math.floor(seconds / 60);
    const secs = Math.floor(seconds % 60);
    return `${mins.toString().padStart(2, '0')}:${secs.toString().padStart(2, '0')}`;
  };

  return (
    <div className="page live-session-page">
      <div className="page-header" style={{ marginBottom: '2rem' }}>
        <h1 className="page-title">Live Session <FaComments style={{ verticalAlign: 'middle', marginLeft: '8px' }} /></h1>
        <p style={{ color: 'var(--text-muted)' }}>Record a conversation and get a diarized transcript with mood analysis</p>
      </div>

      {!loading && !result && (
        <div className="card">
          <div className="input-group">
            <label>Event Name</label>
            <input 
              type="text" 
              className="input-field"
              value={eventName} 
              onChange={(e) => setEventName(e.target.value)} 
              placeholder="e.g. Weekly Standup" 
            />
          </div>
          
          <div style={{ marginTop: '1.5rem', marginBottom: '1.5rem' }}>
            <AudioRecorder 
              onRecordingComplete={(blob) => {
                setAudioBlob(blob);
              }} 
              maxDuration={120} 
            />
          </div>

          {audioBlob && (
            <div style={{ textAlign: 'center', marginTop: '1rem' }}>
              <button 
                type="button" 
                className="btn btn-primary" 
                style={{ width: '100%', padding: '0.9rem', fontSize: '1.1rem' }}
                onClick={() => handleProcess(audioBlob)}
              >
                Analyze & Transcribe Session
              </button>
            </div>
          )}

          {errorMessage && (
            <div style={{ marginTop: '1rem', padding: '1rem', borderRadius: '8px', backgroundColor: 'rgba(255, 71, 87, 0.1)', color: 'var(--danger-color)', display: 'flex', alignItems: 'center', gap: '8px' }}>
              <FaExclamationTriangle /> {errorMessage}
            </div>
          )}
        </div>
      )}

      {loading && (
        <div className="card processing-steps">
          <div className={`processing-step ${step >= 1 ? 'done' : 'active'}`}>
            {step >= 1 ? <FaCheckCircle /> : <FaSpinner className="spin" />}
            Transcribing audio with Whisper...
          </div>
          <div className={`processing-step ${step >= 2 ? 'done' : step === 1 ? 'active' : ''}`}>
            {step >= 2 ? <FaCheckCircle /> : step === 1 ? <FaSpinner className="spin" /> : <div className="circle" />}
            Identifying enrolled speakers...
          </div>
          <div className={`processing-step ${step >= 3 ? 'done' : step === 2 ? 'active' : ''}`}>
            {step >= 3 ? <FaCheckCircle /> : step === 2 ? <FaSpinner className="spin" /> : <div className="circle" />}
            Detecting emotion and mood...
          </div>
        </div>
      )}

      {result && (
        <div className="session-results animate-fade-in" style={{display: 'flex', flexDirection: 'column', gap: '1rem'}}>
          <div className="results-grid" style={{display: 'flex', gap: '1rem', flexWrap: 'wrap'}}>
            <div className="card stat-card" style={{flex: 1, padding: '1.5rem', textAlign: 'center'}}>
              <FaClock className="stat-icon" style={{fontSize: '2rem', marginBottom: '1rem', color: '#6c63ff'}}/>
              <div className="stat-value" style={{fontSize: '1.5rem', fontWeight: 'bold'}}>{(result.summary?.duration ?? 0).toFixed(1)}s</div>
              <div className="stat-label" style={{color: '#aaa', fontSize: '0.9rem'}}>Duration</div>
            </div>
            <div className="card stat-card" style={{flex: 1, padding: '1.5rem', textAlign: 'center'}}>
              <FaUsers className="stat-icon" style={{fontSize: '2rem', marginBottom: '1rem', color: '#6c63ff'}}/>
              <div className="stat-value" style={{fontSize: '1.5rem', fontWeight: 'bold'}}>{result.summary?.num_speakers ?? 0}</div>
              <div className="stat-label" style={{color: '#aaa', fontSize: '0.9rem'}}>Speakers</div>
            </div>
            <div className="card stat-card" style={{flex: 1, padding: '1.5rem', textAlign: 'center'}}>
              <FaChartBar className="stat-icon" style={{fontSize: '2rem', marginBottom: '1rem', color: '#6c63ff'}}/>
              <div className="stat-value" style={{fontSize: '1.5rem', fontWeight: 'bold'}}>{result.summary?.total_segments ?? 0}</div>
              <div className="stat-label" style={{color: '#aaa', fontSize: '0.9rem'}}>Segments</div>
            </div>
            <div className="card stat-card mood-card" style={{flex: 1, padding: '1.5rem', textAlign: 'center', borderColor: getEmotionColor(result.summary?.overall_mood || 'neutral'), borderWidth: '2px', borderStyle: 'solid'}}>
              <div className="stat-value" style={{fontSize: '3rem'}}>{result.summary?.overall_mood_emoji || '😐'}</div>
              <div className="stat-label" style={{textTransform: 'capitalize', fontWeight: 'bold', marginTop: '0.5rem', color: getEmotionColor(result.summary?.overall_mood || 'neutral')}}>
                {result.summary?.overall_mood || 'Neutral'}
              </div>
            </div>
          </div>

          {result.summary?.emotion_distribution && Object.keys(result.summary.emotion_distribution).length > 0 && (
            <div className="card emotion-distribution" style={{padding: '1.5rem'}}>
              <h3 style={{marginBottom: '1rem'}}>Emotion Distribution</h3>
              <div className="emotion-bar-container">
                {Object.entries(result.summary.emotion_distribution).map(([emotion, count]) => {
                  const total = result.summary.total_segments || 1;
                  const percentage = Math.round((count / total) * 100);
                  return (
                    <div key={emotion} className="emotion-bar-row">
                      <div className="emotion-bar-label">{emotion}</div>
                      <div className="emotion-bar-track">
                        <div 
                          className="emotion-bar-fill" 
                          style={{
                            width: `${percentage}%`, 
                            backgroundColor: getEmotionColor(emotion)
                          }}
                        >
                          {percentage > 0 ? `${percentage}%` : ''}
                        </div>
                      </div>
                    </div>
                  );
                })}
              </div>
            </div>
          )}

          <div className="card" style={{padding: '1.5rem'}}>
            <h3 style={{marginBottom: '1rem'}}>Transcript</h3>
            {result.transcript.length === 0 ? (
              <p style={{ color: 'var(--text-muted)', textAlign: 'center', padding: '1.5rem' }}>
                {result.summary?.message || 'No speech was detected in this recording. Speak clearly into the microphone and try again.'}
              </p>
            ) : (
              <div className="transcript-container">
                {result.transcript.map((segment, idx) => {
                  const speakerList = result.summary?.speakers_detected || [];
                  const speakerIdx = speakerList.indexOf(segment.speaker);
                  const sideClass = speakerIdx % 2 === 0 ? 'left' : 'right';
                  
                  return (
                    <div key={idx} className={`transcript-segment ${sideClass}`}>
                      <div className="segment-header">
                        <span className="speaker-name" style={{color: getSpeakerColor(segment.speaker)}}>
                          {segment.speaker}
                        </span>
                        <span className="segment-time">
                          {formatTime(segment.start)} - {formatTime(segment.end)}
                        </span>
                        <span className="emotion-badge" style={{
                          backgroundColor: `${getEmotionColor(segment.emotion)}20`,
                          color: getEmotionColor(segment.emotion)
                        }}>
                          {segment.emotion_emoji} {segment.emotion} ({((segment.emotion_scores?.[segment.emotion] ?? 0.5) * 100).toFixed(0)}%)
                        </span>
                      </div>
                      <div className="segment-text">{segment.text}</div>
                    </div>
                  );
                })}
              </div>
            )}
          </div>
          
          <button 
            className="btn btn-primary" 
            style={{alignSelf: 'center', marginTop: '1rem', padding: '0.75rem 2rem', fontSize: '1.1rem'}} 
            onClick={() => {
              setResult(null); 
              setStep(0); 
              setAudioBlob(null);
            }}
          >
            Start New Session
          </button>
        </div>
      )}
    </div>
  );
};

export default LiveSessionPage;
