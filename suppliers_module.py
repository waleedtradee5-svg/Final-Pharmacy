# file: suppliers_module.py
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
    QDialog,
    QFormLayout,
)
from PySide6.QtCore import Qt

# Boilerplate to ensure db_connector is found
from db_connector import Database


class SupplierDialog(QDialog):
    """A dialog window for adding or editing supplier details."""

    def __init__(self, db, supplier_id=None, parent=None):
        super().__init__(parent)
        self.db = db
        self.supplier_id = supplier_id
        self.is_edit_mode = self.supplier_id is not None

        self.setWindowTitle(
            "Edit Supplier" if self.is_edit_mode else "Add New Supplier"
        )
        self.setMinimumWidth(450)

        # Form Widgets
        self.name_input = QLineEdit()
        self.contact_person_input = QLineEdit()
        self.phone_input = QLineEdit()
        self.email_input = QLineEdit()
        self.address_input = QLineEdit()

        # Layout
        form_layout = QFormLayout(self)
        form_layout.addRow("Supplier Name:", self.name_input)
        form_layout.addRow("Contact Person:", self.contact_person_input)
        form_layout.addRow("Phone Number:", self.phone_input)
        form_layout.addRow("Email:", self.email_input)
        form_layout.addRow("Address:", self.address_input)

        # Buttons
        save_button = QPushButton("💾 Save Supplier")
        save_button.setObjectName("PrimaryButton")
        save_button.setToolTip("Save supplier information")
        
        cancel_button = QPushButton("❌ Cancel")
        cancel_button.setObjectName("SecondaryButton")
        cancel_button.setToolTip("Cancel and close dialog")
        
        save_button.clicked.connect(self.save_supplier)
        cancel_button.clicked.connect(self.reject)

        button_layout = QHBoxLayout()
        button_layout.addStretch()
        button_layout.addWidget(cancel_button)
        button_layout.addWidget(save_button)
        form_layout.addRow(button_layout)

        if self.is_edit_mode:
            self.load_supplier_data()

    def load_supplier_data(self):
        """Loads existing supplier data into the form for editing."""
        supplier = self.db.cursor.execute(
            "SELECT * FROM Suppliers WHERE SupplierID = ?", (self.supplier_id,)
        ).fetchone()
        if supplier:
            self.name_input.setText(supplier["Name"])
            self.contact_person_input.setText(supplier["ContactPerson"])
            self.phone_input.setText(supplier["PhoneNumber"])
            self.email_input.setText(supplier["Email"])
            self.address_input.setText(supplier["Address"])

    def save_supplier(self):
        """Validates input and saves supplier data to the database."""
        name = self.name_input.text().strip()
        contact_person = self.contact_person_input.text().strip()
        phone = self.phone_input.text().strip()
        email = self.email_input.text().strip()
        address = self.address_input.text().strip()

        if not name:
            QMessageBox.warning(
                self, "Input Error", "Supplier Name is a required field."
            )
            return

        try:
            if self.is_edit_mode:
                self.db.cursor.execute(
                    """
                    UPDATE Suppliers SET Name=?, ContactPerson=?, PhoneNumber=?, Email=?, Address=?
                    WHERE SupplierID=?
                    """,
                    (name, contact_person, phone, email, address, self.supplier_id),
                )
            else:
                self.db.cursor.execute(
                    """
                    INSERT INTO Suppliers (Name, ContactPerson, PhoneNumber, Email, Address)
                    VALUES (?, ?, ?, ?, ?)
                    """,
                    (name, contact_person, phone, email, address),
                )

            self.db.conn.commit()
            QMessageBox.information(
                self, "Success", "Supplier details saved successfully."
            )
            self.accept()
        except self.db.conn.IntegrityError:
            QMessageBox.critical(
                self, "Error", f"A supplier with the name '{name}' already exists."
            )
        except Exception as e:
            QMessageBox.critical(
                self, "Database Error", f"Could not save supplier: {e}"
            )


class SuppliersModule(QWidget):
    """A widget to manage suppliers (CRUD operations)."""

    def __init__(self, db_connector: Database, user_data :dict):
        super().__init__()
        self.db = db_connector
        self.user_data = user_data

        main_layout = QVBoxLayout(self)
        main_layout.setContentsMargins(25, 25, 25, 25)
        main_layout.setSpacing(15)

        # Title
        title_label = QLabel("Supplier Management")
        title_label.setObjectName("TitleLabel")

        # Top Bar (Search and Add Button)
        top_bar_layout = QHBoxLayout()
        self.search_input = QLineEdit()
        self.search_input.setPlaceholderText("Search by name, contact, or email...")
        self.search_input.textChanged.connect(self.load_suppliers)

        add_button = QPushButton("➕ Add New Supplier")
        add_button.setObjectName("SuccessButton")
        add_button.setToolTip("Add a new supplier to the system")
        add_button.clicked.connect(self.add_supplier)

        top_bar_layout.addWidget(QLabel("Search:"))
        top_bar_layout.addWidget(self.search_input)
        top_bar_layout.addStretch()
        top_bar_layout.addWidget(add_button)

        # Supplier Table
        self.table = QTableWidget()
        self.table.setColumnCount(7)
        self.table.setHorizontalHeaderLabels(
            ["ID", "Name", "Contact Person", "Phone", "Email", "Address", "Actions"]
        )
        self.table.setEditTriggers(QTableWidget.NoEditTriggers)
        self.table.setAlternatingRowColors(True)
        self.table.verticalHeader().setVisible(False)

        # --- ROW HEIGHT INCREASED ---
        self.table.verticalHeader().setDefaultSectionSize(40)

        # --- Column Resizing Logic ---
        header = self.table.horizontalHeader()
        header.setSectionResizeMode(QHeaderView.Stretch)
        header.setSectionResizeMode(0, QHeaderView.ResizeToContents)
        header.setSectionResizeMode(6, QHeaderView.ResizeToContents)

        # Add widgets to layout
        main_layout.addWidget(title_label)
        main_layout.addLayout(top_bar_layout)
        main_layout.addWidget(self.table)

        self.load_suppliers()

    def load_suppliers(self):
        """Loads and displays suppliers from the database, with search functionality."""
        search_term = self.search_input.text()
        query = """
            SELECT * FROM Suppliers 
            WHERE Name LIKE ? OR ContactPerson LIKE ? OR Email LIKE ? OR PhoneNumber LIKE ?
            ORDER BY Name
        """
        params = (
            f"%{search_term}%",
            f"%{search_term}%",
            f"%{search_term}%",
            f"%{search_term}%",
        )

        try:
            suppliers = self.db.cursor.execute(query, params).fetchall()
            self.table.setRowCount(0)

            for row_idx, supplier in enumerate(suppliers):
                self.table.insertRow(row_idx)
                self.table.setItem(
                    row_idx, 0, QTableWidgetItem(str(supplier["SupplierID"]))
                )
                self.table.setItem(row_idx, 1, QTableWidgetItem(supplier["Name"]))
                self.table.setItem(
                    row_idx, 2, QTableWidgetItem(supplier["ContactPerson"])
                )
                self.table.setItem(
                    row_idx, 3, QTableWidgetItem(supplier["PhoneNumber"])
                )
                self.table.setItem(row_idx, 4, QTableWidgetItem(supplier["Email"]))
                self.table.setItem(row_idx, 5, QTableWidgetItem(supplier["Address"]))
                self._add_action_buttons(row_idx, supplier["SupplierID"])

        except Exception as e:
            QMessageBox.critical(
                self, "Database Error", f"Failed to load suppliers: {e}"
            )

    def _add_action_buttons(self, row_idx, supplier_id):
        """Adds edit and delete buttons to a table row."""
        edit_btn = QPushButton("[Edit]")
        edit_btn.setFixedSize(60, 24)
        edit_btn.setStyleSheet("""
            QPushButton {
                background-color: #ffffff !important;
                color: #374151 !important;
                border: 1px solid #d1d5db !important;
                border-radius: 4px !important;
                padding: 2px 8px !important;
                font-size: 11px !important;
                font-weight: normal !important;
            }
            QPushButton:hover {
                background-color: #f3f4f6 !important;
                border-color: #9ca3af !important;
            }
        """)
        edit_btn.setToolTip("Edit this supplier's details")
        edit_btn.clicked.connect(lambda: self.edit_supplier(supplier_id))

        delete_btn = QPushButton("[Delete]")
        delete_btn.setFixedSize(70, 24)
        delete_btn.setStyleSheet("""
            QPushButton {
                background-color: #ffffff !important;
                color: #dc2626 !important;
                border: 1px solid #fca5a5 !important;
                border-radius: 4px !important;
                padding: 2px 8px !important;
                font-size: 11px !important;
                font-weight: normal !important;
            }
            QPushButton:hover {
                background-color: #fef2f2 !important;
                border-color: #f87171 !important;
            }
        """)
        delete_btn.setToolTip("Delete this supplier from the system")
        delete_btn.clicked.connect(lambda: self.delete_supplier(supplier_id))

        container = QWidget()
        layout = QHBoxLayout(container)
        layout.addWidget(edit_btn)
        layout.addWidget(delete_btn)
        layout.setContentsMargins(2, 2, 2, 2)
        layout.setSpacing(4)

        self.table.setCellWidget(row_idx, 6, container)

    def add_supplier(self):
        """Opens the dialog to add a new supplier."""
        dialog = SupplierDialog(self.db, parent=self)
        if dialog.exec():
            self.load_suppliers()

    def edit_supplier(self, supplier_id):
        """Opens the dialog to edit an existing supplier."""
        dialog = SupplierDialog(self.db, supplier_id=supplier_id, parent=self)
        if dialog.exec():
            self.load_suppliers()

    def delete_supplier(self, supplier_id):
        """Confirms and deletes a supplier from the database."""
        reply = QMessageBox.question(
            self,
            "Confirm Delete",
            "Are you sure you want to delete this supplier?",
            QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No,
        )
        if reply == QMessageBox.StandardButton.Yes:
            try:
                linked_purchases = self.db.cursor.execute(
                    "SELECT 1 FROM Purchases WHERE SupplierID = ?", (supplier_id,)
                ).fetchone()
                if linked_purchases:
                    QMessageBox.warning(
                        self,
                        "Delete Failed",
                        "Cannot delete supplier. They are linked to existing purchase records.",
                    )
                    return

                self.db.cursor.execute(
                    "DELETE FROM Suppliers WHERE SupplierID = ?", (supplier_id,)
                )
                self.db.conn.commit()
                QMessageBox.information(
                    self, "Success", "Supplier deleted successfully."
                )
                self.load_suppliers()
            except Exception as e:
                self.db.conn.rollback()
                QMessageBox.critical(
                    self, "Delete Failed", f"Could not delete supplier: {e}"
                )


# This block allows you to run and test this module independently
# This block allows you to run and test this module independently
if __name__ == "__main__":
    app = QApplication(sys.argv)
    try:
        with open("style.css", "r") as f:
            app.setStyleSheet(f.read())
    except FileNotFoundError:
        print("Warning: style.css not found. Module will have default styling.")

    db_connection = Database()
    user_data = {}  # ✅ Added default user data to satisfy constructor
    main_window = QMainWindow()
    suppliers_widget = SuppliersModule(db_connection, user_data)
    main_window.setCentralWidget(suppliers_widget)
    main_window.setWindowTitle("Suppliers Module Test")
    main_window.resize(1200, 700)
    main_window.show()
    sys.exit(app.exec())
