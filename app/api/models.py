"""
DigitalPersona Bridge - REST API Models
Pydantic data models for syncing with the centralized PHP / MySQL Attendance System.
"""
from typing import List, Optional, Any, Dict
from pydantic import BaseModel, Field


class StudentSyncItem(BaseModel):
    student_id: str
    first_name: str
    last_name: str
    email: Optional[str] = None
    department: Optional[str] = None
    academic_level: Optional[str] = None
    is_active: bool = True


class AttendanceEventItem(BaseModel):
    event_id: str
    student_id: str
    device_id: str
    capture_timestamp: str
    session_id: Optional[str] = None
    verification_score: Optional[int] = None


class AttendanceBatchSubmission(BaseModel):
    device_id: str
    sent_at: str
    events: List[AttendanceEventItem]


class DeviceHeartbeat(BaseModel):
    device_id: str
    app_version: str
    os_info: str
    scanner_model: Optional[str] = None
    is_mock: bool = False
    pending_queue_count: int = 0
    enrolled_templates_count: int = 0


class APIResponse(BaseModel):
    success: bool
    message: str
    data: Optional[Any] = None
    synced_ids: Optional[List[str]] = None
    errors: Optional[List[str]] = None
