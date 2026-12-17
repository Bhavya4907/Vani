import React from 'react'
import { Routes, Route, NavLink } from 'react-router-dom'
import { FaMicrophone, FaUserPlus, FaClipboardList, FaComments, FaTheaterMasks, FaVolumeUp } from 'react-icons/fa'
import EnrollPage from './pages/EnrollPage'
import IdentifyPage from './pages/IdentifyPage'
import AttendancePage from './pages/AttendancePage'
import LiveSessionPage from './pages/LiveSessionPage'
import MoodDetectorPage from './pages/MoodDetectorPage'
import TtsStudioPage from './pages/TtsStudioPage'

function App() {
  return (
    <div className="app-container">
      <aside className="sidebar">
        <div className="sidebar-title">
          <FaMicrophone /> VoiceAttend
        </div>
        <nav className="nav-links">
          <NavLink to="/" className={({isActive}) => isActive ? "nav-link active" : "nav-link"}>
            <FaUserPlus /> Enroll
          </NavLink>
          <NavLink to="/identify" className={({isActive}) => isActive ? "nav-link active" : "nav-link"}>
            <FaMicrophone /> Identify
          </NavLink>
          <NavLink to="/session" className={({isActive}) => isActive ? "nav-link active" : "nav-link"}>
            <FaComments /> Live Session
          </NavLink>
          <NavLink to="/mood" className={({isActive}) => isActive ? "nav-link active" : "nav-link"}>
            <FaTheaterMasks /> Mood Detector
          </NavLink>
          <NavLink to="/attendance" className={({isActive}) => isActive ? "nav-link active" : "nav-link"}>
            <FaClipboardList /> Attendance
          </NavLink>
          <NavLink to="/tts" className={({isActive}) => isActive ? "nav-link active" : "nav-link"}>
            <FaVolumeUp /> TTS Studio
          </NavLink>
        </nav>
      </aside>
      <main className="main-content">
        <Routes>
          <Route path="/" element={<EnrollPage />} />
          <Route path="/identify" element={<IdentifyPage />} />
          <Route path="/session" element={<LiveSessionPage />} />
          <Route path="/mood" element={<MoodDetectorPage />} />
          <Route path="/attendance" element={<AttendancePage />} />
          <Route path="/tts" element={<TtsStudioPage />} />
        </Routes>
      </main>
    </div>
  )
}

export default App
