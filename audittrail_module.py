# file: audittrail_module.py
import sys
import os
from PySide6.QtWidgets import (
    QApplication,
    QMainWindow,
    QWidget,
    QVBoxLayout,
    QHBoxLayout,
    QLabel,
    QPushButton,
    QTableWidget,
    QTableWidgetItem,
    QHeaderView,
    QLineEdit,
    QMessageBox,
    QComboBox,
    QDateEdit,
)
from PySide6.QtCore import Qt, QDate

from db_connector import Database


class AuditTrailModule(QWidget):
    """A module to view the audit trail of user actions."""

    def __init__(self, db_connector: Database, user_data: dict):
        super().__init__()
        self.db = db_connector
        self.user_data = user_data

        main_layout = QVBoxLayout(self)
        main_layout.setContentsMargins(25, 25, 25, 25)
        main_layout.setSpacing(15)

        title_label = QLabel("System Audit Trail")
        title_label.setObjectName("TitleLabel")

        # --- Top Bar with Filters ---
        filter_layout = QHBoxLayout()
        self.user_filter = QLineEdit()
        self.user_filter.setPlaceholderText("Filter by Username...")
        self.module_filter = QComboBox()
        self.start_date_filter = QDateEdit(
            QDate.currentDate().addMonths(-1), calendarPopup=True
        )
        self.end_date_filter = QDateEdit(QDate.currentDate(), calendarPopup=True)
        apply_filter_btn = QPushButton("Apply Filters")
        apply_filter_btn.clicked.connect(self.load_logs)

        filter_layout.addWidget(QLabel("Username:"))
        filter_layout.addWidget(self.user_filter)
        filter_layout.addSpacing(15)
        filter_layout.addWidget(QLabel("Module:"))
        filter_layout.addWidget(self.module_filter)
        filter_layout.addSpacing(15)
        filter_layout.addWidget(QLabel("From:"))
        filter_layout.addWidget(self.start_date_filter)
        filter_layout.addWidget(QLabel("To:"))
        filter_layout.addWidget(self.end_date_filter)
        filter_layout.addStretch()
        filter_layout.addWidget(apply_filter_btn)

        # --- Audit Trail Table ---
        self.table = QTableWidget()
        self.table.setColumnCount(6)
        self.table.setHorizontalHeaderLabels(
            ["Log ID", "Timestamp", "Username", "Action", "Module", "Details"]
        )
        self.table.setEditTriggers(QTableWidget.NoEditTriggers)
        self.table.setAlternatingRowColors(True)
        self.table.verticalHeader().setVisible(False)
        self.table.verticalHeader().setDefaultSectionSize(40)

        header = self.table.horizontalHeader()
        header.setSectionResizeMode(QHeaderView.Stretch)
        header.setSectionResizeMode(0, QHeaderView.ResizeToContents)
        header.setSectionResizeMode(1, QHeaderView.ResizeToContents)
        header.setSectionResizeMode(2, QHeaderView.ResizeToContents)
        header.setSectionResizeMode(3, QHeaderView.ResizeToContents)
        header.setSectionResizeMode(4, QHeaderView.ResizeToContents)

        main_layout.addWidget(title_label)
        main_layout.addLayout(filter_layout)
        main_layout.addWidget(self.table)

        self._populate_filters()
        self.load_logs()

    def _populate_filters(self):
        """Populates the module filter combo box."""
        try:
            self.module_filter.addItem("All Modules")
            modules = self.db.cursor.execute(
                "SELECT DISTINCT Module FROM AuditTrail ORDER BY Module"
            ).fetchall()
            for mod in modules:
                self.module_filter.addItem(mod["Module"])
        except Exception as e:
            print(f"Could not populate module filter: {e}")

    def load_logs(self):
        """Loads and displays audit logs from the database based on filters."""
        username = self.user_filter.text()
        module = self.module_filter.currentText()
        start_date = self.start_date_filter.date().toString("yyyy-MM-dd 00:00:00")
        end_date = self.end_date_filter.date().toString("yyyy-MM-dd 23:59:59")

        query = "SELECT * FROM AuditTrail WHERE Timestamp BETWEEN ? AND ?"
        params = [start_date, end_date]

        if username:
            query += " AND Username LIKE ?"
            params.append(f"%{username}%")

        if module != "All Modules":
            query += " AND Module = ?"
            params.append(module)

        query += " ORDER BY Timestamp DESC"

        try:
            logs = self.db.cursor.execute(query, params).fetchall()
            self.table.setRowCount(0)

            for row_idx, log in enumerate(logs):
                self.table.insertRow(row_idx)
                self.table.setItem(row_idx, 0, QTableWidgetItem(str(log["LogID"])))
                self.table.setItem(row_idx, 1, QTableWidgetItem(log["Timestamp"]))
                self.table.setItem(row_idx, 2, QTableWidgetItem(log["Username"]))
                self.table.setItem(row_idx, 3, QTableWidgetItem(log["Action"]))
                self.table.setItem(row_idx, 4, QTableWidgetItem(log["Module"]))
                self.table.setItem(row_idx, 5, QTableWidgetItem(log["Details"]))

        except Exception as e:
            QMessageBox.critical(
                self, "Database Error", f"Failed to load audit trail: {e}"
            )


# This block allows you to run and test this module independently
if __name__ == "__main__":
    app = QApplication(sys.argv)

    try:
        with open("style.css", "r") as f:
            app.setStyleSheet(f.read())
    except FileNotFoundError:
        print("Warning: style.css not found.")

    db_connection = Database()
    main_window = QMainWindow()
    # For testing, we pass a dummy user_data dictionary
    audit_widget = AuditTrailModule(
        db_connection, {"Username": "test_admin", "Role": "Admin"}
    )
    main_window.setCentralWidget(audit_widget)
    main_window.setWindowTitle("Audit Trail Module Test")
    main_window.resize(1200, 700)
    main_window.show()

    sys.exit(app.exec())
