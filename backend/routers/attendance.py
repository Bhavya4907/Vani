from fastapi import APIRouter, Query
from sqlalchemy import select, func
from database import get_database, attendance_records, speakers
from typing import Optional

router = APIRouter(prefix="/api/attendance")

@router.get("/")
async def get_attendance(
    event_name: Optional[str] = None,
    date: Optional[str] = None
):
    db = get_database()
    
    query = (
        select(
            attendance_records.c.id,
            speakers.c.name.label("speaker_name"),
            attendance_records.c.event_name,
            attendance_records.c.confidence,
            attendance_records.c.timestamp
        )
        .select_from(attendance_records.join(speakers, attendance_records.c.speaker_id == speakers.c.id))
    )
    
    if event_name:
        query = query.where(attendance_records.c.event_name == event_name)
    
    if date:
        query = query.where(func.date(attendance_records.c.timestamp) == date)
        
    rows = await db.fetch_all(query)
    
    return {
        "records": [
            {
                "id": row.id,
                "speaker_name": row.speaker_name,
                "event_name": row.event_name,
                "confidence": row.confidence,
                "timestamp": row.timestamp
            }
            for row in rows
        ]
    }

@router.get("/summary")
async def get_summary():
    db = get_database()
    
    query = select(
        attendance_records.c.event_name,
        func.count(attendance_records.c.id).label("total_attendees"),
        func.count(func.distinct(attendance_records.c.speaker_id)).label("unique_speakers")
    ).group_by(attendance_records.c.event_name)
    
    rows = await db.fetch_all(query)
    
    return {
        "summary": [
            {
                "event_name": row.event_name,
                "total_attendees": row.total_attendees,
                "unique_speakers": row.unique_speakers
            }
            for row in rows
        ]
    }

@router.delete("/{record_id}")
async def delete_record(record_id: int):
    db = get_database()
    query = attendance_records.delete().where(attendance_records.c.id == record_id)
    await db.execute(query)
    return {"message": "Attendance record deleted successfully"}
