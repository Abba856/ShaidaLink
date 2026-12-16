"""
DigitalPersona Bridge - External REST API Client
Communicates with the centralized Student Attendance and Management System (PHP/MySQL).
"""
import logging
import httpx
from typing import List, Dict, Optional, Tuple, Any

from app.api.models import (
    StudentSyncItem,
    AttendanceEventItem,
    AttendanceBatchSubmission,
    DeviceHeartbeat,
    APIResponse,
)
from app.core.exceptions import APIConnectionError, APIAuthenticationError

logger = logging.getLogger("DPBridge.APIClient")


class AttendanceAPIClient:
    """
    HTTP REST Client for remote synchronization.
    Supports secure headers, bearer tokens, timeouts, and network checks.
    """

    def __init__(
        self,
        base_url: str,
        device_id: str,
        api_token: Optional[str] = None,
        timeout: int = 30,
        verify_ssl: bool = True,
    ):
        self.base_url = base_url.rstrip("/")
        self.device_id = device_id
        self.api_token = api_token
        self.timeout = timeout
        self.verify_ssl = verify_ssl

    def _get_headers(self) -> Dict[str, str]:
        headers = {
            "Accept": "application/json",
            "Content-Type": "application/json",
            "X-Device-ID": self.device_id,
            "User-Agent": f"DigitalPersonaBridge/1.0.0 ({self.device_id})",
        }
        if self.api_token:
            headers["Authorization"] = f"Bearer {self.api_token}"
        return headers

    def ping(self) -> Tuple[bool, str]:
        """Tests network reachability and API status."""
        url = f"{self.base_url}/health"
        try:
            with httpx.Client(timeout=5.0, verify=self.verify_ssl) as client:
                resp = client.get(url, headers=self._get_headers())
                if resp.status_code == 200:
                    return True, "API Online (HTTP 200)"
                elif resp.status_code in (401, 403):
                    return False, f"Authentication Failed (HTTP {resp.status_code})"
                return False, f"API returned status {resp.status_code}"
        except httpx.ConnectError:
            return False, "Server unreachable (Connection Refused / Offline)"
        except httpx.TimeoutException:
            return False, "Server response timed out"
        except Exception as e:
            return False, f"Network error: {str(e)}"

    def send_heartbeat(self, heartbeat: DeviceHeartbeat) -> bool:
        """Sends device telemetry and health status to backend."""
        url = f"{self.base_url}/device/heartbeat"
        try:
            with httpx.Client(timeout=self.timeout, verify=self.verify_ssl) as client:
                resp = client.post(url, json=heartbeat.model_dump(), headers=self._get_headers())
                return resp.status_code in (200, 201)
        except Exception as e:
            logger.warning(f"Heartbeat dispatch failed: {e}")
            return False

    def fetch_students(self, since_timestamp: Optional[str] = None) -> List[StudentSyncItem]:
        """Pulls enrolled student registry updates from remote PHP server."""
        url = f"{self.base_url}/students"
        params = {}
        if since_timestamp:
            params["since"] = since_timestamp

        try:
            with httpx.Client(timeout=self.timeout, verify=self.verify_ssl) as client:
                resp = client.get(url, params=params, headers=self._get_headers())
                if resp.status_code in (401, 403):
                    raise APIAuthenticationError("Invalid API token or unauthorized device ID.")
                if resp.status_code != 200:
                    raise APIConnectionError(f"Failed to fetch students. HTTP {resp.status_code}: {resp.text}")

                data = resp.json()
                students_data = data.get("data", data) if isinstance(data, dict) else data
                items = []
                for s in students_data:
                    items.append(StudentSyncItem(**s))
                return items
        except httpx.RequestError as e:
            raise APIConnectionError(f"HTTP connection failed: {e}")

    def submit_attendance_batch(self, events: List[AttendanceEventItem]) -> List[str]:
        """
        Submits queued attendance records in a single transactional batch.
        Returns the list of confirmed synced event IDs.
        """
        if not events:
            return []

        import datetime
        submission = AttendanceBatchSubmission(
            device_id=self.device_id,
            sent_at=datetime.datetime.now(datetime.timezone.utc).isoformat(),
            events=events,
        )

        url = f"{self.base_url}/attendance/batch"
        try:
            with httpx.Client(timeout=self.timeout, verify=self.verify_ssl) as client:
                resp = client.post(url, json=submission.model_dump(), headers=self._get_headers())
                if resp.status_code in (401, 403):
                    raise APIAuthenticationError("Device unauthorized for attendance submission.")
                if resp.status_code not in (200, 201):
                    raise APIConnectionError(f"Batch submission rejected. HTTP {resp.status_code}: {resp.text}")

                body = resp.json()
                # Backend returns array of accepted event_ids
                synced_ids = body.get("synced_ids")
                if synced_ids is None:
                    # If backend simply returns {success: true}, assume all submitted are accepted
                    synced_ids = [e.event_id for e in events]
                return synced_ids
        except httpx.RequestError as e:
            raise APIConnectionError(f"Attendance batch upload failed: {e}")
