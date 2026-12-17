import React, { useEffect, useRef, useState } from 'react';
import { FaDownload, FaPlay, FaSlidersH, FaVolumeUp, FaWaveSquare } from 'react-icons/fa';
import { listTtsVoices, synthesizeSpeech } from '../api';

const SAMPLE_TEXT =
  'Welcome to your local Voice AI Studio. This speech is generated 100 percent locally on your CPU using Kokoro ONNX, with zero cloud cost.';

export default function TtsStudioPage() {
  const [voices, setVoices] = useState([]);
  const [voiceId, setVoiceId] = useState('af_heart');
  const [enableBlend, setEnableBlend] = useState(false);
  const [blendVoiceId, setBlendVoiceId] = useState('bm_george');
  const [blendRatio, setBlendRatio] = useState(0.5);
  const [speed, setSpeed] = useState(1.0);
  const [text, setText] = useState(SAMPLE_TEXT);

  const [loadingVoices, setLoadingVoices] = useState(true);
  const [generating, setGenerating] = useState(false);
  const [streaming, setStreaming] = useState(false);
  const [error, setError] = useState('');

  const [audioUrl, setAudioUrl] = useState('');
  const [stats, setStats] = useState(null);
  const audioContextRef = useRef(null);

  useEffect(() => {
    let mounted = true;
    (async () => {
      try {
        const data = await listTtsVoices();
        if (!mounted) return;
        const list = data.voices || [];
        setVoices(list);
        if (list.length > 0 && !list.some((v) => v.voice_id === voiceId)) {
          setVoiceId(list[0].voice_id);
        }
      } catch (err) {
        if (mounted) {
          setError(err.response?.data?.detail || 'Failed to load TTS voices. Is the backend running?');
        }
      } finally {
        if (mounted) setLoadingVoices(false);
      }
    })();

    return () => {
      mounted = false;
    };
  }, []);

  useEffect(() => {
    return () => {
      if (audioUrl) URL.revokeObjectURL(audioUrl);
    };
  }, [audioUrl]);

  const handleGenerate = async () => {
    if (!text.trim()) {
      setError('Enter some text to synthesize.');
      return;
    }

    setGenerating(true);
    setError('');
    setStats(null);

    try {
      const { blob, duration, generationTime } = await synthesizeSpeech({
        text,
        voiceId,
        speed,
        blendVoiceId: enableBlend ? blendVoiceId : null,
        blendRatio,
      });

      if (audioUrl) URL.revokeObjectURL(audioUrl);
      const nextUrl = URL.createObjectURL(blob);
      setAudioUrl(nextUrl);
      setStats({
        mode: 'WAV',
        duration: duration ? `${duration}s` : 'ready',
        generationTime: generationTime ? `${generationTime}s` : '-',
      });
    } catch (err) {
      setError(err.response?.data?.detail || err.message || 'Speech generation failed.');
    } finally {
      setGenerating(false);
    }
  };

  const handleStreamPlay = async () => {
    if (!text.trim()) {
      setError('Enter some text to stream.');
      return;
    }

    setStreaming(true);
    setError('');
    setStats(null);

    const startTime = performance.now();
    let firstAudioMs = null;

    try {
      const AudioCtx = window.AudioContext || window.webkitAudioContext;
      if (!audioContextRef.current) {
        audioContextRef.current = new AudioCtx({ sampleRate: 24000 });
      }
      const ctx = audioContextRef.current;
      if (ctx.state === 'suspended') {
        await ctx.resume();
      }

      const response = await fetch(`/v1/text-to-speech/${encodeURIComponent(voiceId)}/stream`, {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({
          text,
          voice_settings: { speed },
          blend_voice_id: enableBlend ? blendVoiceId : null,
          blend_ratio: blendRatio,
        }),
      });

      if (!response.ok || !response.body) {
        const msg = await response.text();
        throw new Error(msg || `HTTP ${response.status}`);
      }

      const reader = response.body.getReader();
      let leftover = new Uint8Array(0);
      let nextPlayTime = ctx.currentTime + 0.05;
      let totalSamples = 0;

      while (true) {
        const { done, value } = await reader.read();
        if (done) break;
        if (!value || value.length === 0) continue;

        if (firstAudioMs === null) {
          firstAudioMs = Math.round(performance.now() - startTime);
        }

        // Combine any odd trailing byte from the previous chunk so PCM16 stays aligned
        const combined = new Uint8Array(leftover.length + value.length);
        combined.set(leftover, 0);
        combined.set(value, leftover.length);

        const evenLength = combined.length - (combined.length % 2);
        leftover = combined.slice(evenLength);

        if (evenLength === 0) continue;

        const view = new DataView(combined.buffer, combined.byteOffset, evenLength);
        const sampleCount = evenLength / 2;
        const audioBuffer = ctx.createBuffer(1, sampleCount, 24000);
        const channel = audioBuffer.getChannelData(0);

        for (let i = 0; i < sampleCount; i++) {
          channel[i] = view.getInt16(i * 2, true) / 32768.0;
        }

        const source = ctx.createBufferSource();
        source.buffer = audioBuffer;
        source.connect(ctx.destination);

        const startAt = Math.max(nextPlayTime, ctx.currentTime + 0.02);
        source.start(startAt);
        nextPlayTime = startAt + audioBuffer.duration;
        totalSamples += sampleCount;
      }

      const totalElapsed = ((performance.now() - startTime) / 1000).toFixed(2);
      const totalDur = (totalSamples / 24000).toFixed(2);
      setStats({
        mode: 'Stream PCM',
        duration: `${totalDur}s`,
        generationTime: `${totalElapsed}s (TTFA: ${firstAudioMs ?? '-'}ms)`,
      });
    } catch (err) {
      setError(err.message || 'Streaming failed.');
    } finally {
      setStreaming(false);
    }
  };

  const curlExample = `curl -X POST http://localhost:8000/v1/text-to-speech/${voiceId} \\
  -H "Content-Type: application/json" \\
  -d '{"text": "Hello from local Kokoro!", "voice_settings": {"speed": ${speed}}}' \\
  --output output.wav`;

  return (
    <div>
      <h1 className="page-title">
        TTS Studio <FaVolumeUp style={{ verticalAlign: 'middle', marginLeft: '8px' }} />
      </h1>
      <p style={{ color: 'var(--text-muted)', marginTop: '-1rem', marginBottom: '2rem' }}>
        Local Kokoro-82M ONNX synthesis with voice blending and ElevenLabs-compatible <code>/v1</code> streaming.
      </p>

      <div className="card">
        <div style={{ display: 'grid', gridTemplateColumns: 'repeat(auto-fit, minmax(220px, 1fr))', gap: '1rem' }}>
          <div className="input-group">
            <label>Primary Voice</label>
            <select
              className="input-field"
              value={voiceId}
              onChange={(e) => setVoiceId(e.target.value)}
              disabled={loadingVoices}
            >
              {loadingVoices ? (
                <option>Loading voices...</option>
              ) : (
                voices.map((v) => (
                  <option key={v.voice_id} value={v.voice_id}>
                    {v.name} — {v.gender}
                  </option>
                ))
              )}
            </select>
          </div>

          <div className="input-group">
            <label>Speed ({speed.toFixed(2)}x)</label>
            <input
              type="range"
              min="0.5"
              max="2.0"
              step="0.05"
              value={speed}
              onChange={(e) => setSpeed(parseFloat(e.target.value))}
              style={{ width: '100%', marginTop: '0.8rem' }}
            />
          </div>
        </div>

        <div style={{ marginBottom: '1.5rem', padding: '1rem', borderRadius: '8px', border: '1px solid var(--border-color)' }}>
          <label style={{ display: 'flex', alignItems: 'center', gap: '8px', cursor: 'pointer', color: 'var(--text-main)' }}>
            <input
              type="checkbox"
              checked={enableBlend}
              onChange={(e) => setEnableBlend(e.target.checked)}
            />
            <FaSlidersH /> Blend Two Voices (mix speaker style vectors)
          </label>

          {enableBlend && (
            <div style={{ display: 'grid', gridTemplateColumns: 'repeat(auto-fit, minmax(220px, 1fr))', gap: '1rem', marginTop: '1rem' }}>
              <div className="input-group" style={{ marginBottom: 0 }}>
                <label>Second Voice</label>
                <select
                  className="input-field"
                  value={blendVoiceId}
                  onChange={(e) => setBlendVoiceId(e.target.value)}
                >
                  {voices.map((v) => (
                    <option key={v.voice_id} value={v.voice_id}>
                      {v.name} — {v.gender}
                    </option>
                  ))}
                </select>
              </div>
              <div className="input-group" style={{ marginBottom: 0 }}>
                <label>
                  Mix Ratio ({Math.round(blendRatio * 100)}% primary / {Math.round((1 - blendRatio) * 100)}% second)
                </label>
                <input
                  type="range"
                  min="0"
                  max="1"
                  step="0.05"
                  value={blendRatio}
                  onChange={(e) => setBlendRatio(parseFloat(e.target.value))}
                  style={{ width: '100%', marginTop: '0.8rem' }}
                />
              </div>
            </div>
          )}
        </div>

        <div className="input-group">
          <label>Script</label>
          <textarea
            className="input-field"
            rows={4}
            value={text}
            onChange={(e) => setText(e.target.value)}
            placeholder="Type text to speak..."
          />
        </div>

        {error && (
          <div style={{ padding: '1rem', marginBottom: '1rem', borderRadius: '8px', backgroundColor: 'rgba(255, 71, 87, 0.1)', color: 'var(--danger-color)' }}>
            {error}
          </div>
        )}

        <div style={{ display: 'flex', gap: '1rem', flexWrap: 'wrap' }}>
          <button
            className="btn btn-primary"
            onClick={handleGenerate}
            disabled={generating || streaming || loadingVoices}
          >
            <FaPlay /> {generating ? 'Synthesizing...' : 'Generate WAV'}
          </button>
          <button
            className="btn"
            style={{ backgroundColor: 'rgba(108, 99, 255, 0.15)', color: 'var(--primary-color)', border: '1px solid var(--primary-color)' }}
            onClick={handleStreamPlay}
            disabled={generating || streaming || loadingVoices}
          >
            <FaWaveSquare /> {streaming ? 'Streaming...' : 'Stream Live (PCM)'}
          </button>
        </div>

        {stats && (
          <div style={{ marginTop: '1rem', fontSize: '0.9rem', color: 'var(--text-muted)' }}>
            Mode: <strong>{stats.mode}</strong> · Audio: <strong>{stats.duration}</strong> · Time: <strong>{stats.generationTime}</strong>
          </div>
        )}

        {audioUrl && (
          <div style={{ marginTop: '1.5rem', display: 'flex', alignItems: 'center', gap: '1rem', flexWrap: 'wrap' }}>
            <audio controls src={audioUrl} style={{ flex: 1, minWidth: '250px' }} />
            <a
              href={audioUrl}
              download={`${voiceId}.wav`}
              className="btn"
              style={{ textDecoration: 'none', backgroundColor: 'rgba(46, 213, 115, 0.15)', color: 'var(--success-color)' }}
            >
              <FaDownload /> Download WAV
            </a>
          </div>
        )}
      </div>

      <div className="card">
        <h3 style={{ marginTop: 0 }}>Drop-In ElevenLabs-Compatible API</h3>
        <p style={{ color: 'var(--text-muted)', fontSize: '0.9rem' }}>
          Call your local server directly using the <code>/v1/text-to-speech/{'{voice_id}'}</code> endpoint:
        </p>
        <pre style={{ backgroundColor: 'var(--bg-color)', padding: '1rem', borderRadius: '8px', overflowX: 'auto', fontSize: '0.85rem' }}>
          <code>{curlExample}</code>
        </pre>
      </div>
    </div>
  );
}
