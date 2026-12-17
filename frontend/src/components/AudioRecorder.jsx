import React, { useState, useRef, useEffect } from 'react';
import { FaMicrophone, FaStop, FaRedo, FaCheck } from 'react-icons/fa';

export default function AudioRecorder({ onRecordingComplete, maxDuration = 10 }) {
  const [state, setState] = useState('idle'); // idle, recording, recorded
  const [elapsed, setElapsed] = useState(0);
  const [audioUrl, setAudioUrl] = useState(null);
  
  const mediaRecorderRef = useRef(null);
  const chunksRef = useRef([]);
  const timerRef = useRef(null);
  const blobRef = useRef(null);

  useEffect(() => {
    return () => {
      clearInterval(timerRef.current);
      if (audioUrl) URL.revokeObjectURL(audioUrl);
    };
  }, [audioUrl]);

  useEffect(() => {
    if (state === 'recording' && elapsed >= maxDuration) {
      stopRecording();
    }
  }, [elapsed, maxDuration, state]);

  const startRecording = async () => {
    try {
      const stream = await navigator.mediaDevices.getUserMedia({ audio: true });
      const mediaRecorder = new MediaRecorder(stream, { mimeType: 'audio/webm' });
      
      mediaRecorderRef.current = mediaRecorder;
      chunksRef.current = [];

      mediaRecorder.ondataavailable = (e) => {
        if (e.data.size > 0) chunksRef.current.push(e.data);
      };

      mediaRecorder.onstop = () => {
        const blob = new Blob(chunksRef.current, { type: 'audio/webm' });
        blobRef.current = blob;
        const url = URL.createObjectURL(blob);
        setAudioUrl(url);
        setState('recorded');
        
        if (onRecordingComplete) {
          onRecordingComplete(blob);
        }
        
        // Stop all tracks to release mic
        stream.getTracks().forEach(track => track.stop());
      };

      mediaRecorder.start();
      setState('recording');
      setElapsed(0);
      
      timerRef.current = setInterval(() => {
        setElapsed(prev => prev + 1);
      }, 1000);
      
    } catch (err) {
      console.error("Error accessing microphone:", err);
      alert("Microphone access is required to record audio.");
    }
  };

  const stopRecording = () => {
    if (mediaRecorderRef.current && state === 'recording') {
      mediaRecorderRef.current.stop();
      clearInterval(timerRef.current);
    }
  };

  const handleUse = () => {
    if (onRecordingComplete && blobRef.current) {
      onRecordingComplete(blobRef.current);
    }
  };

  const handleRerecord = () => {
    setState('idle');
    setAudioUrl(null);
    setElapsed(0);
    blobRef.current = null;
    if (onRecordingComplete) {
      onRecordingComplete(null);
    }
  };

  const formatTime = (seconds) => {
    const m = Math.floor(seconds / 60).toString().padStart(2, '0');
    const s = (seconds % 60).toString().padStart(2, '0');
    return `${m}:${s}`;
  };

  return (
    <div className="recorder-container">
      {state === 'idle' && (
        <>
          <button type="button" className="record-btn" onClick={startRecording} title="Start Recording">
            <FaMicrophone />
          </button>
          <p>Click to start recording (Max {maxDuration}s)</p>
        </>
      )}

      {state === 'recording' && (
        <>
          <button type="button" className="record-btn recording" onClick={stopRecording} title="Stop Recording">
            <FaStop />
          </button>
          <div className="timer">{formatTime(elapsed)} / {formatTime(maxDuration)}</div>
          <p>Recording... click to stop</p>
        </>
      )}

      {state === 'recorded' && (
        <div style={{ width: '100%', display: 'flex', flexDirection: 'column', alignItems: 'center', gap: '1rem' }}>
          <audio src={audioUrl} controls style={{ width: '100%', maxWidth: '400px' }} />
          <div style={{ display: 'flex', gap: '1rem' }}>
            <button type="button" className="btn btn-outline" onClick={handleRerecord}>
              <FaRedo /> Re-record
            </button>
            <button type="button" className="btn btn-primary" onClick={handleUse}>
              <FaCheck /> Use This
            </button>
          </div>
        </div>
      )}
    </div>
  );
}
