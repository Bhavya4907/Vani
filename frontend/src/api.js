import axios from 'axios';

const api = axios.create({
  baseURL: '/api'
});

export const enrollSpeaker = async (name, audioBlob) => {
  const formData = new FormData();
  formData.append('name', name);
  formData.append('audio', audioBlob, 'enrollment.webm');
  const res = await api.post('/enroll/', formData, {
    headers: { 'Content-Type': 'multipart/form-data' }
  });
  return res.data;
};

export const listSpeakers = async () => {
  const res = await api.get('/enroll/speakers');
  return res.data;
};

export const deleteSpeaker = async (id) => {
  const res = await api.delete(`/enroll/speakers/${id}`);
  return res.data;
};

export const identifySpeaker = async (audioBlob, eventName) => {
  const formData = new FormData();
  formData.append('audio', audioBlob, 'identification.webm');
  formData.append('event_name', eventName);
  const res = await api.post('/identify/', formData, {
    headers: { 'Content-Type': 'multipart/form-data' }
  });
  return res.data;
};

export const getAttendance = async (eventName = '', date = '') => {
  const params = {};
  if (eventName) params.event_name = eventName;
  if (date) params.date = date;
  const res = await api.get('/attendance/', { params });
  return res.data;
};

export const getAttendanceSummary = async () => {
  const res = await api.get('/attendance/summary');
  return res.data;
};

export const deleteAttendance = async (id) => {
  const res = await api.delete(`/attendance/${id}`);
  return res.data;
};

export const processSession = async (audioBlob, eventName) => {
  const formData = new FormData();
  formData.append('audio', audioBlob, 'session.webm');
  formData.append('event_name', eventName);
  const res = await api.post('/session/process', formData, {
    headers: { 'Content-Type': 'multipart/form-data' }
  });
  return res.data;
};

export const quickMood = async (audioBlob) => {
  const formData = new FormData();
  formData.append('audio', audioBlob, 'mood.webm');
  const res = await api.post('/session/quick-mood', formData, {
    headers: { 'Content-Type': 'multipart/form-data' }
  });
  return res.data;
};

export const listTtsVoices = async () => {
  const res = await api.get('/tts/voices');
  return res.data;
};

export const synthesizeSpeech = async ({
  text,
  voiceId,
  speed = 1.0,
  blendVoiceId = null,
  blendRatio = 0.5,
}) => {
  const payload = {
    text,
    voice_id: voiceId,
    speed,
    blend_voice_id: blendVoiceId || null,
    blend_ratio: blendRatio,
  };
  const res = await api.post('/tts/synthesize', payload, {
    responseType: 'blob',
  });
  return {
    blob: res.data,
    duration: res.headers['x-audio-duration'] || null,
    generationTime: res.headers['x-generation-time'] || null,
  };
};
