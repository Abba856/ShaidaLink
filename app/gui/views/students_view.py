"""
DigitalPersona Bridge - Student Biometrics Management View
"""
from PySide6.QtWidgets import (
    QWidget, QVBoxLayout, QHBoxLayout, QLabel, QFrame, QPushButton,
    QTableWidget, QTableWidgetItem, QHeaderView, QLineEdit, QDialog,
    QFormLayout, QMessageBox, QListWidget, QListWidgetItem
)
from PySide6.QtCore import Qt, Signal

from app.database.repositories import (
    StudentRepository,
    TemplateRepository,
    EnrollmentHistoryRepository,
    AuditLogRepository,
)


class RegisterStudentDialog(QDialog):
    """Dialog to manually register a new student record."""

    def __init__(self, parent=None):
        super().__init__(parent)
        self.setWindowTitle("Register New Student")
        self.setFixedWidth(420)

        layout = QVBoxLayout(self)
        form = QFormLayout()

        self.txt_id = QLineEdit()
        self.txt_id.setPlaceholderText("e.g. STU-2026-001")
        form.addRow("Student ID *:", self.txt_id)

        self.txt_first = QLineEdit()
        form.addRow("First Name *:", self.txt_first)

        self.txt_last = QLineEdit()
        form.addRow("Last Name *:", self.txt_last)

        self.txt_email = QLineEdit()
        form.addRow("Email Address:", self.txt_email)

        self.txt_dept = QLineEdit()
        self.txt_dept.setPlaceholderText("e.g. Computer Science")
        form.addRow("Department:", self.txt_dept)

        self.txt_level = QLineEdit()
        self.txt_level.setPlaceholderText("e.g. 300 Level")
        form.addRow("Academic Level:", self.txt_level)

        layout.addLayout(form)

        btn_box = QHBoxLayout()
        btn_cancel = QPushButton("Cancel")
        btn_cancel.setProperty("class", "SecondaryButton")
        btn_cancel.clicked.connect(self.reject)
        btn_box.addWidget(btn_cancel)

        btn_save = QPushButton("Save Student")
        btn_save.clicked.connect(self._on_save)
        btn_box.addWidget(btn_save)

        layout.addLayout(btn_box)

    def _on_save(self):
        if not self.txt_id.text().strip() or not self.txt_first.text().strip() or not self.txt_last.text().strip():
            QMessageBox.warning(self, "Validation", "Student ID, First Name, and Last Name are required.")
            return
        self.accept()

    def get_data(self):
        return {
            "student_id": self.txt_id.text().strip(),
            "first_name": self.txt_first.text().strip(),
            "last_name": self.txt_last.text().strip(),
            "email": self.txt_email.text().strip() or None,
            "department": self.txt_dept.text().strip() or None,
            "academic_level": self.txt_level.text().strip() or None,
        }


class StudentBiometricsView(QWidget):
    """View to list students, inspect enrolled fingers, and manage biometric lifecycles."""

    navigate_to_enroll = Signal(str)

    def __init__(
        self,
        student_repo: StudentRepository,
        template_repo: TemplateRepository,
        history_repo: EnrollmentHistoryRepository,
        audit_repo: AuditLogRepository,
        parent=None,
    ):
        super().__init__(parent)
        self.student_repo = student_repo
        self.template_repo = template_repo
        self.history_repo = history_repo
        self.audit_repo = audit_repo
        self._selected_student_id = None

        self._setup_ui()
        self.load_students()

    def _setup_ui(self):
        layout = QVBoxLayout(self)
        layout.setContentsMargins(24, 24, 24, 24)
        layout.setSpacing(20)

        # Header
        header = QHBoxLayout()
        title_box = QVBoxLayout()
        title = QLabel("Student Biometric Registry")
        title.setStyleSheet("font-size: 22px; font-weight: 700; color: #f8fafc;")
        subtitle = QLabel("Manage student records, audit registered biometric templates, and deactivate or delete credentials.")
        subtitle.setStyleSheet("color: #94a3b8; font-size: 13px;")
        title_box.addWidget(title)
        title_box.addWidget(subtitle)
        header.addLayout(title_box)
        header.addStretch()

        btn_add = QPushButton("➕ Register New Student")
        btn_add.clicked.connect(self._on_register_clicked)
        header.addWidget(btn_add)

        layout.addLayout(header)

        # Search Bar
        search_card = QFrame()
        search_card.setProperty("class", "Card")
        s_layout = QHBoxLayout(search_card)
        s_layout.setContentsMargins(16, 10, 16, 10)

        self.txt_search = QLineEdit()
        self.txt_search.setPlaceholderText("Filter students by ID, Name, or Department...")
        self.txt_search.textChanged.connect(self.load_students)
        s_layout.addWidget(self.txt_search)

        btn_refresh = QPushButton("↻ Refresh")
        btn_refresh.setProperty("class", "SecondaryButton")
        btn_refresh.clicked.connect(self.load_students)
        s_layout.addWidget(btn_refresh)

        layout.addWidget(search_card)

        # Main Split: Student Table + Details Panel
        split = QHBoxLayout()
        split.setSpacing(16)

        # Left Table
        tbl_card = QFrame()
        tbl_card.setProperty("class", "Card")
        t_layout = QVBoxLayout(tbl_card)

        self.table_students = QTableWidget(0, 5)
        self.table_students.setHorizontalHeaderLabels(["Student ID", "First Name", "Last Name", "Department", "Status"])
        self.table_students.horizontalHeader().setSectionResizeMode(QHeaderView.Stretch)
        self.table_students.itemSelectionChanged.connect(self._on_student_selected)
        t_layout.addWidget(self.table_students)

        split.addWidget(tbl_card, stretch=3)

        # Right Biometric Details Card
        self.detail_card = QFrame()
        self.detail_card.setProperty("class", "Card")
        d_layout = QVBoxLayout(self.detail_card)
        d_layout.setSpacing(12)

        lbl_dtl = QLabel("Enrolled Biometric Fingers")
        lbl_dtl.setStyleSheet("font-weight: 600; font-size: 14px; color: #f8fafc;")
        d_layout.addWidget(lbl_dtl)

        self.lbl_selected_title = QLabel("Select a student to inspect templates.")
        self.lbl_selected_title.setStyleSheet("color: #94a3b8; font-size: 12px;")
        d_layout.addWidget(self.lbl_selected_title)

        self.list_fingers = QListWidget()
        self.list_fingers.setStyleSheet("""
            background-color: #0f172a;
            border: 1px solid #334155;
            border-radius: 6px;
            color: #f8fafc;
            padding: 8px;
        """)
        d_layout.addWidget(self.list_fingers)

        # Finger Management Action Buttons
        btn_row = QHBoxLayout()
        self.btn_re_enroll = QPushButton("Re-Enroll")
        self.btn_re_enroll.setEnabled(False)
        self.btn_re_enroll.clicked.connect(self._on_re_enroll)
        btn_row.addWidget(self.btn_re_enroll)

        self.btn_deactivate = QPushButton("Deactivate")
        self.btn_deactivate.setProperty("class", "SecondaryButton")
        self.btn_deactivate.setEnabled(False)
        self.btn_deactivate.clicked.connect(self._on_deactivate)
        btn_row.addWidget(self.btn_deactivate)

        self.btn_delete = QPushButton("Delete")
        self.btn_delete.setProperty("class", "DangerButton")
        self.btn_delete.setEnabled(False)
        self.btn_delete.clicked.connect(self._on_delete)
        btn_row.addWidget(self.btn_delete)

        d_layout.addLayout(btn_row)
        split.addWidget(self.detail_card, stretch=2)

        layout.addLayout(split)

    def load_students(self):
        query = self.txt_search.text().strip() or None
        students = self.student_repo.list_students(active_only=False, search_query=query)
        self.table_students.setRowCount(len(students))

        for row, s in enumerate(students):
            self.table_students.setItem(row, 0, QTableWidgetItem(s["student_id"]))
            self.table_students.setItem(row, 1, QTableWidgetItem(s["first_name"]))
            self.table_students.setItem(row, 2, QTableWidgetItem(s["last_name"]))
            self.table_students.setItem(row, 3, QTableWidgetItem(s.get("department") or "-"))
            status_text = "Active" if s.get("is_active") else "Inactive"
            self.table_students.setItem(row, 4, QTableWidgetItem(status_text))

    def _on_student_selected(self):
        rows = self.table_students.selectedItems()
        if not rows:
            self._selected_student_id = None
            self.lbl_selected_title.setText("Select a student to inspect templates.")
            self.list_fingers.clear()
            self.btn_re_enroll.setEnabled(False)
            self.btn_deactivate.setEnabled(False)
            self.btn_delete.setEnabled(False)
            return

        row_idx = self.table_students.currentRow()
        student_id = self.table_students.item(row_idx, 0).text()
        self._selected_student_id = student_id
        self.lbl_selected_title.setText(f"Templates for: {student_id}")

        self.refresh_finger_list(student_id)

    def refresh_finger_list(self, student_id: str):
        self.list_fingers.clear()
        templates = self.template_repo.get_student_templates(student_id, active_only=False)

        if not templates:
            self.list_fingers.addItem("No biometric templates enrolled.")
            self.btn_re_enroll.setEnabled(False)
            self.btn_deactivate.setEnabled(False)
            self.btn_delete.setEnabled(False)
            return

        for t in templates:
            status = "ACTIVE" if t.get("is_active", 1) else "INACTIVE"
            item = QListWidgetItem(
                f"🖐 {t['finger_position']}  |  Quality: {t['quality_score']}%  |  Status: {status}  |  Enrolled: {t['created_at'][:10]}"
            )
            item.setData(Qt.UserRole, t["finger_position"])
            self.list_fingers.addItem(item)

        self.btn_re_enroll.setEnabled(True)
        self.btn_deactivate.setEnabled(True)
        self.btn_delete.setEnabled(True)

    def _on_register_clicked(self):
        dialog = RegisterStudentDialog(self)
        if dialog.exec():
            data = dialog.get_data()
            try:
                self.student_repo.create_student(**data)
                self.audit_repo.log_action("CREATE_STUDENT", "STUDENT", data["student_id"], "admin", "Student created.")
                self.load_students()
                QMessageBox.information(self, "Success", f"Student '{data['student_id']}' registered successfully.")
            except Exception as e:
                QMessageBox.critical(self, "Error", f"Could not create student: {e}")

    def _on_re_enroll(self):
        if self._selected_student_id:
            self.navigate_to_enroll.emit(self._selected_student_id)

    def _on_deactivate(self):
        cur_item = self.list_fingers.currentItem()
        if not cur_item or not self._selected_student_id:
            return
        finger = cur_item.data(Qt.UserRole)
        if not finger:
            return

        confirm = QMessageBox.question(
            self,
            "Deactivate Fingerprint",
            f"Are you sure you want to deactivate {finger} for {self._selected_student_id}?",
            QMessageBox.Yes | QMessageBox.No
        )
        if confirm == QMessageBox.Yes:
            self.template_repo.deactivate_template(self._selected_student_id, finger)
            self.audit_repo.log_action("DEACTIVATE_BIOMETRIC", "BIOMETRIC", f"{self._selected_student_id}:{finger}", "admin")
            self.refresh_finger_list(self._selected_student_id)

    def _on_delete(self):
        cur_item = self.list_fingers.currentItem()
        if not cur_item or not self._selected_student_id:
            return
        finger = cur_item.data(Qt.UserRole)
        if not finger:
            return

        confirm = QMessageBox.warning(
            self,
            "Delete Biometric Template",
            f"Permanent deletion: remove {finger} template for {self._selected_student_id} from local storage?",
            QMessageBox.Yes | QMessageBox.No
        )
        if confirm == QMessageBox.Yes:
            self.template_repo.delete_template(self._selected_student_id, finger)
            self.audit_repo.log_action("DELETE_BIOMETRIC", "BIOMETRIC", f"{self._selected_student_id}:{finger}", "admin")
            self.refresh_finger_list(self._selected_student_id)
