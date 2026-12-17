import React, { useState, useEffect } from 'react';
import { getAttendance, getAttendanceSummary, deleteAttendance } from '../api';
import { FaTrash, FaSearch } from 'react-icons/fa';

export default function AttendancePage() {
  const [records, setRecords] = useState([]);
  const [summary, setSummary] = useState(null);
  const [filterEvent, setFilterEvent] = useState('');
  const [filterDate, setFilterDate] = useState('');
  const [loading, setLoading] = useState(false);

  const fetchData = async () => {
    setLoading(true);
    try {
      const [recordsData, summaryData] = await Promise.all([
        getAttendance(filterEvent, filterDate),
        getAttendanceSummary()
      ]);
      setRecords(recordsData.records || []);
      setSummary(summaryData.summary || []);
    } catch (err) {
      console.error("Error fetching attendance data:", err);
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    fetchData();
  }, []); // Initial load

  const handleSearch = (e) => {
    e.preventDefault();
    fetchData();
  };

  const handleDelete = async (id) => {
    if(window.confirm('Delete this attendance record?')) {
      try {
        await deleteAttendance(id);
        fetchData();
      } catch (err) {
        console.error("Failed to delete record:", err);
      }
    }
  };

  const formatDate = (dateString) => {
    const date = new Date(dateString);
    return new Intl.DateTimeFormat('en-US', { 
      dateStyle: 'medium', 
      timeStyle: 'short' 
    }).format(date);
  };

  return (
    <div>
      <h1 className="page-title">Attendance Records</h1>
      
      {summary && summary.length > 0 && (
        <div className="summary-cards">
          <div className="summary-card">
            <h3>Total Records</h3>
            <p>{summary.reduce((acc, s) => acc + s.total_attendees, 0)}</p>
          </div>
          <div className="summary-card">
            <h3>Total Events</h3>
            <p>{summary.length}</p>
          </div>
          <div className="summary-card">
            <h3>Unique Speakers</h3>
            <p>{summary.reduce((acc, s) => acc + s.unique_speakers, 0)}</p>
          </div>
        </div>
      )}

      <div className="card">
        <form onSubmit={handleSearch} style={{ display: 'flex', gap: '1rem', alignItems: 'flex-end' }}>
          <div className="input-group" style={{ margin: 0, flex: 1 }}>
            <label>Event Name</label>
            <input 
              type="text" 
              className="input-field" 
              value={filterEvent} 
              onChange={(e) => setFilterEvent(e.target.value)} 
              placeholder="All Events"
            />
          </div>
          <div className="input-group" style={{ margin: 0, flex: 1 }}>
            <label>Date</label>
            <input 
              type="date" 
              className="input-field" 
              value={filterDate} 
              onChange={(e) => setFilterDate(e.target.value)} 
            />
          </div>
          <button type="submit" className="btn btn-primary" style={{ height: '42px' }}>
            <FaSearch /> Filter
          </button>
        </form>
      </div>

      <div className="card" style={{ padding: 0, overflow: 'hidden' }}>
        <div className="table-container">
          <table>
            <thead>
              <tr>
                <th>Speaker Name</th>
                <th>Event</th>
                <th>Confidence</th>
                <th>Timestamp</th>
                <th style={{ width: '100px', textAlign: 'right' }}>Actions</th>
              </tr>
            </thead>
            <tbody>
              {loading ? (
                <tr><td colSpan="5" style={{ textAlign: 'center', padding: '2rem' }}>Loading...</td></tr>
              ) : records.length === 0 ? (
                <tr><td colSpan="5" style={{ textAlign: 'center', padding: '2rem', color: 'var(--text-muted)' }}>No records found.</td></tr>
              ) : (
                records.map(record => (
                  <tr key={record.id}>
                    <td style={{ fontWeight: '500' }}>{record.speaker_name}</td>
                    <td>
                      <span style={{ backgroundColor: 'rgba(108, 99, 255, 0.2)', color: 'var(--primary-color)', padding: '0.2rem 0.6rem', borderRadius: '4px', fontSize: '0.85rem' }}>
                        {record.event_name}
                      </span>
                    </td>
                    <td>{(record.confidence * 100).toFixed(1)}%</td>
                    <td style={{ color: 'var(--text-muted)', fontSize: '0.9rem' }}>{formatDate(record.timestamp)}</td>
                    <td style={{ textAlign: 'right' }}>
                      <button className="btn btn-outline" style={{ color: 'var(--danger-color)', padding: '0.4rem 0.8rem' }} onClick={() => handleDelete(record.id)}>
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
