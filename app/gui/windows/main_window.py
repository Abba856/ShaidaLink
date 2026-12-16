"""
DigitalPersona Bridge - Main Application Window Shell
"""
from PySide6.QtWidgets import (
    QMainWindow, QWidget, QHBoxLayout, QVBoxLayout, QFrame,
    QToolButton, QStackedWidget, QLabel, QPushButton, QButtonGroup,
    QSizePolicy
)
from PySide6.QtCore import Qt, QSize

from app.core.config import config
from app.gui.styles.theme import DARK_THEME, LIGHT_THEME
from app.gui.components.status_badge import StatusBadge
from app.hardware.device_manager import DeviceManager
from app.database.connection import DatabaseConnection
from app.database.repositories import (
    StudentRepository,
    TemplateRepository,
    AttendanceQueueRepository,
    EnrollmentHistoryRepository,
    SyncLogRepository,
    SettingsRepository,
    AuditLogRepository,
)
from app.services.biometric_services import (
    FingerprintCaptureService,
    EnrollmentService,
    VerificationService,
    IdentificationService,
)
from app.services.sync_service import SynchronizationService

from app.gui.views.dashboard_view import DashboardView
from app.gui.views.device_view import DeviceView
from app.gui.views.enrollment_view import EnrollmentView
from app.gui.views.verification_view import VerificationView
from app.gui.views.identification_view import IdentificationView
from app.gui.views.students_view import StudentBiometricsView
from app.gui.views.sync_view import SynchronizationView
from app.gui.views.logs_view import ActivityLogsView
from app.gui.views.settings_view import SettingsView
from app.gui.views.about_view import AboutView


class MainWindow(QMainWindow):
    """Primary application shell containing sidebar navigation and view stack."""

    NAV_ITEMS = [
        ("Dashboard", "📊"),
        ("Device Management", "🔌"),
        ("Fingerprint Enrollment", "➕"),
        ("Fingerprint Verification", "🔍"),
        ("Fingerprint Identification", "⚡"),
        ("Student Biometrics", "👥"),
        ("Synchronization", "🔄"),
        ("Activity Logs", "📜"),
        ("Settings", "⚙️"),
        ("About", "ℹ️"),
    ]

    def __init__(
        self,
        device_manager: DeviceManager,
        db_conn: DatabaseConnection,
        student_repo: StudentRepository,
        template_repo: TemplateRepository,
        attendance_repo: AttendanceQueueRepository,
        history_repo: EnrollmentHistoryRepository,
        sync_log_repo: SyncLogRepository,
        settings_repo: SettingsRepository,
        audit_repo: AuditLogRepository,
        capture_service: FingerprintCaptureService,
        enrollment_service: EnrollmentService,
        verification_service: VerificationService,
        identification_service: IdentificationService,
        sync_service: SynchronizationService,
    ):
        super().__init__()
        self.setWindowTitle(f"{config.APP_NAME} v{config.APP_VERSION}")
        self.resize(1180, 760)
        self.setMinimumSize(960, 620)

        self.device_manager = device_manager
        self.db_conn = db_conn
        self.student_repo = student_repo
        self.template_repo = template_repo
        self.attendance_repo = attendance_repo
        self.history_repo = history_repo
        self.sync_log_repo = sync_log_repo
        self.settings_repo = settings_repo
        self.audit_repo = audit_repo

        self.capture_service = capture_service
        self.enrollment_service = enrollment_service
        self.verification_service = verification_service
        self.identification_service = identification_service
        self.sync_service = sync_service

        self._nav_buttons = {}
        self._setup_ui()
        self.apply_theme(config.UI_THEME)

    def _setup_ui(self):
        central = QWidget(self)
        central.setObjectName("CentralWidget")
        self.setCentralWidget(central)

        main_layout = QHBoxLayout(central)
        main_layout.setContentsMargins(0, 0, 0, 0)
        main_layout.setSpacing(0)

        # 1. Left Sidebar
        sidebar = QFrame()
        sidebar.setObjectName("Sidebar")
        sidebar.setFixedWidth(240)
        s_layout = QVBoxLayout(sidebar)
        s_layout.setContentsMargins(12, 16, 12, 16)
        s_layout.setSpacing(6)

        # App Brand Header
        brand_box = QVBoxLayout()
        lbl_brand = QLabel("DigitalPersona")
        lbl_brand.setStyleSheet("font-size: 17px; font-weight: 800; color: #f8fafc; letter-spacing: 0.5px;")
        lbl_sub = QLabel("BRIDGE TERMINAL")
        lbl_sub.setStyleSheet("font-size: 10px; font-weight: 700; color: #38bdf8; letter-spacing: 1px;")
        brand_box.addWidget(lbl_brand)
        brand_box.addWidget(lbl_sub)
        s_layout.addLayout(brand_box)
        s_layout.addSpacing(16)

        # Navigation Buttons Group
        self.btn_group = QButtonGroup(self)
        self.btn_group.setExclusive(True)

        for name, icon in self.NAV_ITEMS:
            btn = QToolButton()
            btn.setObjectName("SidebarButton")
            btn.setText(f" {icon}  {name}")
            btn.setCheckable(True)
            btn.setFixedHeight(40)
            btn.setToolButtonStyle(Qt.ToolButtonTextOnly)
            btn.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Fixed)
            btn.clicked.connect(lambda checked, n=name: self.switch_view(n))

            s_layout.addWidget(btn)
            self.btn_group.addButton(btn)
            self._nav_buttons[name] = btn

        s_layout.addStretch()

        # Hardware Indicator in Sidebar
        status_box = QFrame()
        status_box.setStyleSheet("background-color: #0f172a; border-radius: 6px; padding: 10px;")
        sb_layout = QVBoxLayout(status_box)
        sb_layout.setSpacing(4)
        lbl_hw = QLabel("HARDWARE STATUS")
        lbl_hw.setStyleSheet("color: #64748b; font-size: 10px; font-weight: 700;")
        sb_layout.addWidget(lbl_hw)

        self.badge_hw = StatusBadge("Initializing...", "neutral")
        sb_layout.addWidget(self.badge_hw)
        s_layout.addWidget(status_box)

        main_layout.addWidget(sidebar)

        # 2. Right Content Area: Top Status Header + QStackedWidget
        right_container = QWidget()
        r_layout = QVBoxLayout(right_container)
        r_layout.setContentsMargins(0, 0, 0, 0)
        r_layout.setSpacing(0)

        # Top Header Bar
        top_header = QFrame()
        top_header.setObjectName("TopHeader")
        top_header.setFixedHeight(46)
        th_layout = QHBoxLayout(top_header)
        th_layout.setContentsMargins(20, 0, 20, 0)

        self.lbl_view_title = QLabel("Dashboard")
        self.lbl_view_title.setStyleSheet("font-weight: 700; font-size: 14px; color: #f8fafc;")
        th_layout.addWidget(self.lbl_view_title)
        th_layout.addStretch()

        self.badge_mode = StatusBadge(
            "Mock Simulator Active" if self.device_manager.is_mock else "Physical Driver Active",
            "warning" if self.device_manager.is_mock else "success"
        )
        th_layout.addWidget(self.badge_mode)

        r_layout.addWidget(top_header)

        # View Stack
        self.stack = QStackedWidget()
        r_layout.addWidget(self.stack)

        main_layout.addWidget(right_container)

        # Initialize Views
        self._init_views()

        # Select Dashboard by default
        self.switch_view("Dashboard")

    def _init_views(self):
        self.view_dashboard = DashboardView(
            device_manager=self.device_manager,
            student_repo=self.student_repo,
            template_repo=self.template_repo,
            attendance_repo=self.attendance_repo,
            sync_service=self.sync_service,
            settings_repo=self.settings_repo,
        )
        self.view_dashboard.navigate_requested.connect(self.switch_view)

        self.view_device = DeviceView(device_manager=self.device_manager)

        self.view_enrollment = EnrollmentView(
            enrollment_service=self.enrollment_service,
            capture_service=self.capture_service,
            student_repo=self.student_repo,
        )

        self.view_verification = VerificationView(
            verification_service=self.verification_service,
            student_repo=self.student_repo,
        )

        self.view_identification = IdentificationView(
            identification_service=self.identification_service,
        )

        self.view_students = StudentBiometricsView(
            student_repo=self.student_repo,
            template_repo=self.template_repo,
            history_repo=self.history_repo,
            audit_repo=self.audit_repo,
        )
        self.view_students.navigate_to_enroll.connect(self._navigate_to_enroll_for_student)

        self.view_sync = SynchronizationView(
            sync_service=self.sync_service,
            attendance_repo=self.attendance_repo,
            sync_log_repo=self.sync_log_repo,
        )

        self.view_logs = ActivityLogsView(audit_repo=self.audit_repo)

        self.view_settings = SettingsView(
            settings_repo=self.settings_repo,
            db_conn=self.db_conn,
        )
        self.view_settings.theme_changed.connect(self.apply_theme)

        self.view_about = AboutView(device_manager=self.device_manager)

        self.stack.addWidget(self.view_dashboard)        # Index 0
        self.stack.addWidget(self.view_device)           # Index 1
        self.stack.addWidget(self.view_enrollment)       # Index 2
        self.stack.addWidget(self.view_verification)     # Index 3
        self.stack.addWidget(self.view_identification)   # Index 4
        self.stack.addWidget(self.view_students)         # Index 5
        self.stack.addWidget(self.view_sync)             # Index 6
        self.stack.addWidget(self.view_logs)             # Index 7
        self.stack.addWidget(self.view_settings)         # Index 8
        self.stack.addWidget(self.view_about)            # Index 9

        self._view_indices = {
            "Dashboard": 0,
            "Device Management": 1,
            "Fingerprint Enrollment": 2,
            "Fingerprint Verification": 3,
            "Fingerprint Identification": 4,
            "Student Biometrics": 5,
            "Synchronization": 6,
            "Activity Logs": 7,
            "Settings": 8,
            "About": 9,
        }

    def switch_view(self, name: str):
        if name in self._view_indices:
            idx = self._view_indices[name]
            self.stack.setCurrentIndex(idx)
            self.lbl_view_title.setText(name)
            if name in self._nav_buttons:
                self._nav_buttons[name].setChecked(True)

            # Trigger view-specific refreshes
            if name == "Dashboard":
                self.view_dashboard.refresh_metrics()
            elif name == "Device Management":
                self.view_device.refresh_devices()
            elif name == "Student Biometrics":
                self.view_students.load_students()
            elif name == "Synchronization":
                self.view_sync.refresh_data()

    def _navigate_to_enroll_for_student(self, student_id: str):
        self.view_enrollment.txt_student_id.setText(student_id)
        self.switch_view("Fingerprint Enrollment")

    def apply_theme(self, theme_name: str):
        if theme_name == "light":
            self.setStyleSheet(LIGHT_THEME)
        else:
            self.setStyleSheet(DARK_THEME)
