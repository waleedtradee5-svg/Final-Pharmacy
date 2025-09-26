# file: users_module.py
import sys
import os
import hashlib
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
    QMessageBox,
    QDialog,
    QFormLayout,
    QComboBox,
    QLineEdit,
)
from PySide6.QtCore import Qt
from PySide6.QtGui import QColor

from db_connector import Database


class UserDialog(QDialog):
    """A dialog for adding or editing user accounts."""

    def __init__(self, db, user_id=None, parent=None):
        super().__init__(parent)
        self.db = db
        self.user_id = user_id
        self.is_edit_mode = self.user_id is not None

        self.setWindowTitle(
            "Edit User Account" if self.is_edit_mode else "Add New User Account"
        )
        self.setMinimumWidth(450)

        # --- Form Widgets ---
        self.username_input = QLineEdit()
        self.role_input = QComboBox()
        self.role_input.addItems(["Admin", "Manager", "Pharmacist", "Cashier"])
        self.password_input = QLineEdit()
        self.password_input.setEchoMode(QLineEdit.Password)
        self.confirm_password_input = QLineEdit()
        self.confirm_password_input.setEchoMode(QLineEdit.Password)

        if self.is_edit_mode:
            self.username_input.setReadOnly(True)  # Cannot change username
            self.password_input.setPlaceholderText(
                "Leave empty to keep current password"
            )
            self.confirm_password_input.setPlaceholderText(
                "Leave empty to keep current password"
            )

        # --- Layout ---
        form_layout = QFormLayout(self)
        form_layout.addRow("Username:", self.username_input)
        form_layout.addRow("Role:", self.role_input)
        form_layout.addRow("Password:", self.password_input)
        form_layout.addRow("Confirm Password:", self.confirm_password_input)

        # --- Buttons ---
        save_button = QPushButton("Save User")
        cancel_button = QPushButton("Cancel")
        save_button.clicked.connect(self.save_user)
        cancel_button.clicked.connect(self.reject)

        button_layout = QHBoxLayout()
        button_layout.addStretch()
        button_layout.addWidget(cancel_button)
        button_layout.addWidget(save_button)
        form_layout.addRow(button_layout)

        if self.is_edit_mode:
            self._load_user_data()

    def _load_user_data(self):
        user = self.db.cursor.execute(
            "SELECT Username, Role FROM Users WHERE UserID=?", (self.user_id,)
        ).fetchone()
        if user:
            self.username_input.setText(user["Username"])
            self.role_input.setCurrentText(user["Role"])

    def save_user(self):
        username = self.username_input.text().strip()
        role = self.role_input.currentText()
        password = self.password_input.text()
        confirm_password = self.confirm_password_input.text()

        if not username:
            QMessageBox.warning(self, "Input Error", "Username cannot be empty.")
            return

        if password != confirm_password:
            QMessageBox.warning(self, "Input Error", "Passwords do not match.")
            return

        # For new users, a password is required
        if not self.is_edit_mode and not password:
            QMessageBox.warning(
                self, "Input Error", "Password is required for new users."
            )
            return

        try:
            if self.is_edit_mode:
                if password:  # If a new password is provided, update it
                    password_hash = hashlib.sha256(password.encode()).hexdigest()
                    self.db.cursor.execute(
                        "UPDATE Users SET Role=?, PasswordHash=? WHERE UserID=?",
                        (role, password_hash, self.user_id),
                    )
                else:  # Otherwise, only update the role
                    self.db.cursor.execute(
                        "UPDATE Users SET Role=? WHERE UserID=?", (role, self.user_id)
                    )
            else:  # For new users
                password_hash = hashlib.sha256(password.encode()).hexdigest()
                self.db.cursor.execute(
                    "INSERT INTO Users (Username, PasswordHash, Role) VALUES (?, ?, ?)",
                    (username, password_hash, role),
                )

            self.db.conn.commit()
            QMessageBox.information(self, "Success", "User account saved successfully.")
            self.accept()
        except self.db.conn.IntegrityError:
            QMessageBox.critical(
                self, "Error", f"A user with the username '{username}' already exists."
            )
        except Exception as e:
            QMessageBox.critical(self, "Database Error", f"Could not save user: {e}")


class UsersModule(QWidget):
    """A widget for managing user accounts."""

    def __init__(self, db_connector: Database, user_data: dict):
        super().__init__()
        self.db = db_connector
        self.user_data = user_data

        main_layout = QVBoxLayout(self)
        main_layout.setContentsMargins(25, 25, 25, 25)
        main_layout.setSpacing(15)

        title_label = QLabel("User Account Management")
        title_label.setObjectName("TitleLabel")

        # Top Bar
        top_bar_layout = QHBoxLayout()
        add_button = QPushButton("  Add New User")
        add_button.clicked.connect(self.add_user)
        top_bar_layout.addStretch()
        top_bar_layout.addWidget(add_button)

        # Users Table
        self.table = QTableWidget()
        self.table.setColumnCount(5)
        self.table.setHorizontalHeaderLabels(
            ["ID", "Username", "Role", "Status", "Actions"]
        )
        self.table.setEditTriggers(QTableWidget.NoEditTriggers)
        self.table.setAlternatingRowColors(True)
        self.table.verticalHeader().setVisible(False)
        self.table.verticalHeader().setDefaultSectionSize(40)  # Standard row height

        header = self.table.horizontalHeader()
        header.setSectionResizeMode(QHeaderView.Stretch)
        for col in [0, 4]:
            header.setSectionResizeMode(col, QHeaderView.ResizeToContents)

        main_layout.addWidget(title_label)
        main_layout.addLayout(top_bar_layout)
        main_layout.addWidget(self.table)

        self.load_users()

    def load_users(self):
        """Loads all users from the database into the table."""
        try:
            users = self.db.cursor.execute(
                "SELECT UserID, Username, Role, IsActive FROM Users ORDER BY Username"
            ).fetchall()
            self.table.setRowCount(0)

            for row_idx, user in enumerate(users):
                self.table.insertRow(row_idx)

                status_text = "Active" if user["IsActive"] == 1 else "Inactive"

                id_item = QTableWidgetItem(str(user["UserID"]))
                username_item = QTableWidgetItem(user["Username"])
                role_item = QTableWidgetItem(user["Role"])
                status_item = QTableWidgetItem(status_text)

                # Visually mark inactive users
                if user["IsActive"] == 0:
                    for item in [id_item, username_item, role_item, status_item]:
                        item.setBackground(QColor("#f2f2f2"))
                        item.setForeground(QColor("#a0a0a0"))

                self.table.setItem(row_idx, 0, id_item)
                self.table.setItem(row_idx, 1, username_item)
                self.table.setItem(row_idx, 2, role_item)
                self.table.setItem(row_idx, 3, status_item)
                self._add_action_buttons(row_idx, user["UserID"], user["IsActive"])

        except Exception as e:
            QMessageBox.critical(self, "Database Error", f"Failed to load users: {e}")

    def _add_action_buttons(self, row_idx, user_id, is_active):
        edit_btn = QPushButton("[Edit]")
        edit_btn.setObjectName("")
        edit_btn.setStyleSheet(
            """
            QPushButton {
                background-color: #ffffff;
                color: #374151;
                border: 1px solid #d1d5db;
                border-radius: 4px;
                padding: 4px 12px;
                font-size: 12px;
                font-weight: 500;
                min-height: 22px;
                max-height: 28px;
                min-width: 60px;
                max-width: 100px;
            }
            QPushButton:hover {
                background-color: #f3f4f6;
                border-color: #9ca3af;
            }
        """
        )
        edit_btn.clicked.connect(lambda: self.edit_user(user_id))

        toggle_text = "[Deactivate]" if is_active == 1 else "[Activate]"
        toggle_btn = QPushButton(toggle_text)
        toggle_btn.setObjectName("")
        if is_active == 1:
            toggle_btn.setStyleSheet(
                """
                QPushButton {
                    background-color: #ffffff;
                    color: #dc2626;
                    border: 1px solid #fca5a5;
                    border-radius: 4px;
                    padding: 4px 12px;
                    font-size: 12px;
                    font-weight: 500;
                    min-height: 22px;
                    max-height: 28px;
                    min-width: 80px;
                    max-width: 120px;
                }
                QPushButton:hover {
                    background-color: #fef2f2;
                    border-color: #f87171;
                }
            """
            )
        else:
            toggle_btn.setStyleSheet(
                """
                QPushButton {
                    background-color: #ffffff;
                    color: #16a34a;
                    border: 1px solid #86efac;
                    border-radius: 4px;
                    padding: 4px 12px;
                    font-size: 12px;
                    font-weight: 500;
                    min-height: 22px;
                    max-height: 28px;
                    min-width: 80px;
                    max-width: 120px;
                }
                QPushButton:hover {
                    background-color: #f0fdf4;
                    border-color: #4ade80;
                }
            """
            )
        toggle_btn.clicked.connect(lambda: self.toggle_user_status(user_id, is_active))

        container = QWidget()
        layout = QHBoxLayout(container)
        layout.addWidget(edit_btn)
        layout.addWidget(toggle_btn)
        layout.setContentsMargins(5, 0, 5, 0)
        layout.setSpacing(5)
        self.table.setCellWidget(row_idx, 4, container)

    def add_user(self):
        dialog = UserDialog(self.db, parent=self)
        if dialog.exec():
            self.load_users()

    def edit_user(self, user_id):
        dialog = UserDialog(self.db, user_id=user_id, parent=self)
        if dialog.exec():
            self.load_users()

    def toggle_user_status(self, user_id, is_active):
        """Activates or deactivates a user account."""
        if user_id == 1:  # Safety check for primary admin user
            QMessageBox.warning(
                self,
                "Action Prohibited",
                "The primary admin account (UserID 1) cannot be deactivated.",
            )
            return

        new_status = 0 if is_active == 1 else 1
        action_text = "deactivate" if new_status == 0 else "activate"

        reply = QMessageBox.question(
            self,
            f"Confirm {action_text.capitalize()}",
            f"Are you sure you want to {action_text} this user?",
            QMessageBox.Yes | QMessageBox.No,
        )
        if reply == QMessageBox.Yes:
            try:
                self.db.cursor.execute(
                    "UPDATE Users SET IsActive = ? WHERE UserID = ?",
                    (new_status, user_id),
                )
                self.db.conn.commit()
                QMessageBox.information(
                    self, "Success", f"User has been {action_text}d."
                )
                self.load_users()
            except Exception as e:
                self.db.conn.rollback()
                QMessageBox.critical(
                    self, "Error", f"Failed to update user status: {e}"
                )


# This block allows you to run and test this module independently
# This block allows you to run and test this module independently
if __name__ == "__main__":
    app = QApplication(sys.argv)

    try:
        with open("style.css", "r") as f:
            app.setStyleSheet(f.read())
    except FileNotFoundError:
        print("Warning: style.css not found.")

    db_connection = Database()
    user_data = {}  # ✅ Added empty user data
    main_window = QMainWindow()
    users_widget = UsersModule(db_connection, user_data)  # ✅ Pass user_data
    main_window.setCentralWidget(users_widget)
    main_window.setWindowTitle("Users Module Test")
    main_window.resize(1200, 700)
    main_window.show()

    sys.exit(app.exec())
