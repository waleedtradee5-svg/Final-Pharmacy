# file: settings_module.py
import sys
import os
import shutil
from datetime import date
from PySide6.QtWidgets import (
    QApplication,
    QMainWindow,
    QWidget,
    QVBoxLayout,
    QHBoxLayout,
    QLabel,
    QPushButton,
    QMessageBox,
    QFormLayout,
    QGroupBox,
    QLineEdit,
    QSpinBox,
    QFileDialog,
)
from PySide6.QtCore import Qt, Signal
from db_connector import Database


class SettingsModule(QWidget):
    """A module for managing application-wide settings and database operations."""

    settings_saved = Signal()

    def __init__(self, db_connector: Database, user_data: dict):
        super().__init__()
        self.db = db_connector
        self.user_data = user_data

        main_layout = QVBoxLayout(self)
        main_layout.setContentsMargins(25, 25, 25, 25)
        main_layout.setSpacing(20)

        title_label = QLabel("🏥 Application Settings")
        title_label.setObjectName("SectionHeader")
        title_label.setStyleSheet("""
            QLabel {
                font-size: 24px;
                font-weight: 800;
                color: #1f3c88;
                padding: 15px;
                margin-bottom: 20px;
            }
        """)
        main_layout.addWidget(title_label)

        details_group = QGroupBox("🏥 Pharmacy Information")
        details_group.setStyleSheet("""
            QGroupBox {
                font-size: 16px;
                font-weight: 700;
                color: #1f3c88;
                border: 2px solid #e5e7eb;
                border-radius: 12px;
                padding-top: 15px;
                margin-top: 15px;
            }
            QGroupBox::title {
                subcontrol-origin: margin;
                left: 15px;
                padding: 0 10px;
                background-color: #ffffff;
            }
        """)
        details_layout = QFormLayout(details_group)
        details_layout.setLabelAlignment(Qt.AlignLeft)
        details_layout.setFormAlignment(Qt.AlignLeft)
        details_layout.setVerticalSpacing(15)
        
        # Pharmacy input fields with better styling
        self.pharmacy_name_input = QLineEdit()
        self.pharmacy_name_input.setPlaceholderText("Enter pharmacy name...")
        self.pharmacy_address_input = QLineEdit()
        self.pharmacy_address_input.setPlaceholderText("Enter complete address...")
        self.pharmacy_contact_input = QLineEdit()
        self.pharmacy_contact_input.setPlaceholderText("Enter contact number...")
        
        # Style all input fields
        input_style = """
            QLineEdit {
                font-size: 14px;
                font-weight: 500;
                padding: 12px 16px;
                border: 2px solid #e5e7eb;
                border-radius: 8px;
                background-color: #ffffff;
                color: #1a1a1a;
                min-height: 20px;
            }
            QLineEdit:focus {
                border-color: #2851a3;
                background-color: #f0f4ff;
            }
        """
        for input_field in [self.pharmacy_name_input, self.pharmacy_address_input, self.pharmacy_contact_input]:
            input_field.setStyleSheet(input_style)
        
        # Create labels with better styling
        name_label = QLabel("📝 Pharmacy Name:")
        address_label = QLabel("📍 Address:")
        contact_label = QLabel("📞 Contact Number:")
        
        label_style = """
            QLabel {
                font-size: 14px;
                font-weight: 600;
                color: #374151;
                padding: 5px 0;
            }
        """
        for label in [name_label, address_label, contact_label]:
            label.setStyleSheet(label_style)
        
        details_layout.addRow(name_label, self.pharmacy_name_input)
        details_layout.addRow(address_label, self.pharmacy_address_input)
        details_layout.addRow(contact_label, self.pharmacy_contact_input)
        main_layout.addWidget(details_group)

        alerts_group = QGroupBox("🔔 Alert & Threshold Settings")
        alerts_group.setStyleSheet(details_group.styleSheet())  # Use same style
        alerts_layout = QFormLayout(alerts_group)
        alerts_layout.setLabelAlignment(Qt.AlignLeft)
        alerts_layout.setFormAlignment(Qt.AlignLeft)
        alerts_layout.setVerticalSpacing(15)
        
        # Spinbox styling
        spinbox_style = """
            QSpinBox {
                font-size: 14px;
                font-weight: 500;
                padding: 12px 16px;
                border: 2px solid #e5e7eb;
                border-radius: 8px;
                background-color: #ffffff;
                color: #1a1a1a;
                min-height: 20px;
            }
            QSpinBox:focus {
                border-color: #2851a3;
                background-color: #f0f4ff;
            }
        """
        
        self.low_stock_input = QSpinBox(minimum=1, maximum=500)
        self.low_stock_input.setStyleSheet(spinbox_style)
        self.low_stock_input.setSuffix(" units")
        
        self.expiry_days_input = QSpinBox(minimum=7, maximum=365)
        self.expiry_days_input.setStyleSheet(spinbox_style)
        self.expiry_days_input.setSuffix(" days")
        
        # Labels for alerts
        stock_label = QLabel("⚠️ Low Stock Warning Quantity:")
        expiry_label = QLabel("📅 Expiry Warning (Days Before):")
        for label in [stock_label, expiry_label]:
            label.setStyleSheet(label_style)
        
        alerts_layout.addRow(stock_label, self.low_stock_input)
        alerts_layout.addRow(expiry_label, self.expiry_days_input)
        main_layout.addWidget(alerts_group)

        # Save button with better styling
        save_btn = QPushButton("💾 Save All Settings")
        save_btn.setObjectName("SuccessButton")
        save_btn.setToolTip("Save all settings to the database")
        save_btn.clicked.connect(self._save_settings)
        button_layout = QHBoxLayout()
        button_layout.addStretch()
        button_layout.addWidget(save_btn)
        main_layout.addLayout(button_layout)
        main_layout.addStretch(1)

        db_group = QGroupBox("💾 Database Management")
        db_group.setStyleSheet(details_group.styleSheet())  # Use same style
        db_layout = QHBoxLayout(db_group)
        db_layout.setSpacing(15)
        db_layout.setContentsMargins(20, 20, 20, 20)
        
        # Database management buttons with proper styling
        backup_btn = QPushButton("📋 Create Backup")
        backup_btn.setObjectName("SecondaryButton")
        backup_btn.setToolTip("Create a backup copy of the database")
        
        restore_btn = QPushButton("🔄 Restore Database")
        restore_btn.setObjectName("DangerButton")
        restore_btn.setToolTip("Restore database from backup (WARNING: This will overwrite all current data!)")
        
        backup_btn.clicked.connect(self._backup_database)
        restore_btn.clicked.connect(self._restore_database)
        db_layout.addWidget(backup_btn)
        db_layout.addWidget(restore_btn)
        db_layout.addStretch()
        main_layout.addWidget(db_group)

        self._load_settings()

    def _load_settings(self):
        try:
            settings_raw = self.db.cursor.execute(
                "SELECT Key, Value FROM Settings"
            ).fetchall()
            settings = {row["Key"]: row["Value"] for row in settings_raw}
            self.pharmacy_name_input.setText(settings.get("pharmacy_name", ""))
            self.pharmacy_address_input.setText(settings.get("pharmacy_address", ""))
            self.pharmacy_contact_input.setText(settings.get("pharmacy_contact", ""))
            self.low_stock_input.setValue(int(settings.get("low_stock_threshold", 20)))
            self.expiry_days_input.setValue(
                int(settings.get("expiry_warning_days", 90))
            )
        except Exception as e:
            QMessageBox.critical(self, "Error", f"Could not load settings: {e}")

    def _save_settings(self):
        try:
            settings_to_save = [
                ("pharmacy_name", self.pharmacy_name_input.text().strip()),
                ("pharmacy_address", self.pharmacy_address_input.text().strip()),
                ("pharmacy_contact", self.pharmacy_contact_input.text().strip()),
                ("low_stock_threshold", str(self.low_stock_input.value())),
                ("expiry_warning_days", str(self.expiry_days_input.value())),
            ]
            self.db.cursor.executemany(
                "INSERT OR REPLACE INTO Settings (Key, Value) VALUES (?, ?)",
                settings_to_save,
            )
            self.db.conn.commit()
            details = "Application settings were updated."
            self.db.log_activity(
                self.user_data["Username"], "Updated", "Settings", details
            )
            QMessageBox.information(
                self, "Success", "Settings have been saved successfully."
            )
            self.settings_saved.emit()
        except Exception as e:
            self.db.conn.rollback()
            QMessageBox.critical(self, "Error", f"Could not save settings: {e}")

    def _backup_database(self):
        db_path = self.db.db_name
        default_filename = f"pharmacy_backup_{date.today().strftime('%Y_%m_%d')}.sqlite"
        save_path, _ = QFileDialog.getSaveFileName(
            self, "Save Database Backup", default_filename, "SQLite Files (*.sqlite)"
        )
        if save_path:
            try:
                shutil.copy(db_path, save_path)
                QMessageBox.information(
                    self,
                    "Backup Successful",
                    f"Database backed up successfully to:\n{save_path}",
                )
            except Exception as e:
                QMessageBox.critical(self, "Backup Failed", f"An error occurred: {e}")

    def _restore_database(self):
        warning_msg = (
            "<b>CRITICAL WARNING!</b><br><br>"
            "Restoring from a backup will <b>permanently overwrite ALL current data</b>. This action cannot be undone.<br><br>"
            "The application must be restarted to complete the process.<br><br>"
            "Are you absolutely sure you want to proceed?"
        )
        reply = QMessageBox.warning(
            self,
            "Confirm Restore",
            warning_msg,
            QMessageBox.Yes | QMessageBox.No,
            QMessageBox.No,
        )
        if reply == QMessageBox.No:
            return

        open_path, _ = QFileDialog.getOpenFileName(
            self, "Select Database Backup to Restore", "", "SQLite Files (*.sqlite)"
        )
        if open_path:
            try:
                self.db.close()
                shutil.copy(open_path, "pharmacy_erp.sqlite.restore")
                QMessageBox.information(
                    self,
                    "Restart Required",
                    "Restore file has been prepared. Please close and restart the application to complete the process.",
                )
                QApplication.instance().quit()
            except Exception as e:
                QMessageBox.critical(self, "Restore Failed", f"An error occurred: {e}")
