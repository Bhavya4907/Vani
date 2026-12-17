import React, { useState } from 'react';
import AudioRecorder from '../components/AudioRecorder';
import { quickMood } from '../api';

const MoodDetectorPage = () => {
  const [loading, setLoading] = useState(false);
  const [result, setResult] = useState(null);
  const [history, setHistory] = useState([]);

  const handleRecordingComplete = async (audioBlob) => {
    setLoading(true);
    try {
      const data = await quickMood(audioBlob);
      setResult(data);
      setHistory(prev => [{...data, id: Date.now(), time: new Date().toLocaleTimeString()}, ...prev]);
    } catch (err) {
      console.error(err);
      alert('Failed to detect mood');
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

  return (
    <div className="page mood-detector-page">
      <div className="page-header" style={{marginBottom: '2rem'}}>
        <h2>Mood Detector 🎭</h2>
        <p>Speak and we'll detect your mood</p>
      </div>

      <div className="card" style={{
        boxShadow: result ? `0 0 40px ${getEmotionColor(result.emotion)}40` : 'none',
        transition: 'box-shadow 0.5s ease',
        padding: '2rem'
      }}>
        {loading ? (
          <div className="loading-state" style={{padding: '3rem', textAlign: 'center'}}>
            <div className="spinner" style={{margin: '0 auto'}}></div>
            <p style={{marginTop: '1rem'}}>Listening to your voice...</p>
          </div>
        ) : (
          <>
            {!result ? (
              <div style={{padding: '2rem', display: 'flex', justifyContent: 'center'}}>
                <AudioRecorder onRecordingComplete={handleRecordingComplete} maxDuration={10} />
              </div>
            ) : (
              <div className="mood-result">
                <div className="mood-emoji">{result.emoji}</div>
                <div className="mood-label" style={{color: getEmotionColor(result.emotion)}}>
                  {result.emotion}
                </div>
                
                <div className="mood-scores emotion-bar-container" style={{textAlign: 'left'}}>
                  {Object.entries(result.scores).map(([emotion, score]) => {
                    const percentage = Math.round(score * 100);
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
                
                <div style={{marginTop: '2rem'}}>
                  <button style={{padding: '0.75rem 2rem', fontSize: '1rem', backgroundColor: '#444', color: '#fff', border: 'none', borderRadius: '8px', cursor: 'pointer'}} onClick={() => setResult(null)}>
                    Try Again
                  </button>
                </div>
              </div>
            )}
          </>
        )}
      </div>

      {history.length > 0 && (
        <div className="card" style={{marginTop: '2rem', padding: '1.5rem'}}>
          <h3 style={{marginBottom: '1rem'}}>Session History</h3>
          <div className="mood-history">
            {history.map(item => (
              <div key={item.id} className="mood-history-item" style={{borderColor: `${getEmotionColor(item.emotion)}40`}}>
                <div className="mood-history-emoji">{item.emoji}</div>
                <div style={{color: getEmotionColor(item.emotion), fontWeight: 'bold', fontSize: '0.85rem', textTransform: 'capitalize'}}>
                  {item.emotion}
                </div>
                <div className="mood-history-time">{item.time}</div>
              </div>
            ))}
          </div>
        </div>
      )}
    </div>
  );
};

export default MoodDetectorPage;
