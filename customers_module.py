import sys
import os
from datetime import date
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

# Assume db_connector.py exists and is correct
from db_connector import Database


class CustomerDialog(QDialog):
    """A dialog window for adding or editing customer details."""

    def __init__(self, db, user_data, customer_id=None, parent=None):
        super().__init__(parent)
        self.db = db
        self.user_data = user_data
        self.customer_id = customer_id
        self.is_edit_mode = self.customer_id is not None

        self.setWindowTitle(
            "Edit Customer" if self.is_edit_mode else "Add New Customer"
        )
        self.setMinimumWidth(450)

        # Form Widgets
        self.full_name_input = QLineEdit()
        self.phone_input = QLineEdit()
        self.email_input = QLineEdit()
        self.address_input = QLineEdit()

        # Layout
        form_layout = QFormLayout(self)
        form_layout.addRow("Full Name:", self.full_name_input)
        form_layout.addRow("Phone Number:", self.phone_input)
        form_layout.addRow("Email (Optional):", self.email_input)
        form_layout.addRow("Address (Optional):", self.address_input)

        # Buttons
        save_button = QPushButton("Save Customer")
        cancel_button = QPushButton("Cancel")
        save_button.clicked.connect(self.save_customer)
        cancel_button.clicked.connect(self.reject)

        button_layout = QHBoxLayout()
        button_layout.addStretch()
        button_layout.addWidget(cancel_button)
        button_layout.addWidget(save_button)
        form_layout.addRow(button_layout)

        if self.is_edit_mode:
            self.load_customer_data()

    def load_customer_data(self):
        """Loads existing customer data into the form for editing."""
        customer = self.db.cursor.execute(
            "SELECT * FROM Customers WHERE CustomerID = ?", (self.customer_id,)
        ).fetchone()
        if customer:
            self.full_name_input.setText(customer["FullName"])
            self.phone_input.setText(customer["PhoneNumber"])
            self.email_input.setText(customer["Email"])
            self.address_input.setText(customer["Address"])

    def save_customer(self):
        """Validates input and saves customer data to the database."""
        full_name = self.full_name_input.text().strip()
        phone = self.phone_input.text().strip()
        email = self.email_input.text().strip()
        address = self.address_input.text().strip()

        if not full_name or not phone:
            QMessageBox.warning(
                self, "Input Error", "Full Name and Phone Number are required."
            )
            return

        try:
            if self.is_edit_mode:
                self.db.cursor.execute(
                    "UPDATE Customers SET FullName=?, PhoneNumber=?, Email=?, Address=? WHERE CustomerID=?",
                    (full_name, phone, email, address, self.customer_id),
                )
            else:
                self.db.cursor.execute(
                    "INSERT INTO Customers (FullName, PhoneNumber, Email, Address, JoinDate) VALUES (?, ?, ?, ?, ?)",
                    (full_name, phone, email, address, date.today().isoformat()),
                )

            self.db.conn.commit()

            # --- AUDIT TRAIL LOGGING ---
            action = "Updated" if self.is_edit_mode else "Created"
            customer_id = (
                self.customer_id if self.is_edit_mode else self.db.cursor.lastrowid
            )
            details = f"CustomerID: {customer_id}, Name: {full_name}"
            self.db.log_activity(
                self.user_data["Username"], action, "Customers", details
            )

            QMessageBox.information(
                self, "Success", "Customer details saved successfully."
            )
            self.accept()
        except Exception as e:
            self.db.conn.rollback()
            QMessageBox.critical(
                self, "Database Error", f"Could not save customer: {e}"
            )


class CustomersModule(QWidget):
    """A widget to manage customers (CRUD operations)."""

    def __init__(self, db_connector: Database, user_data: dict):
        super().__init__()
        self.db = db_connector
        self.user_data = user_data

        main_layout = QVBoxLayout(self)
        main_layout.setContentsMargins(25, 25, 25, 25)
        main_layout.setSpacing(15)

        # Title
        title_label = QLabel("Customer Management")
        title_label.setObjectName("TitleLabel")

        # Top Bar (Search and Add Button)
        top_bar_layout = QHBoxLayout()
        self.search_input = QLineEdit()
        self.search_input.setPlaceholderText("Search by name or phone...")
        self.search_input.textChanged.connect(self.load_customers)

        add_button = QPushButton("Add New Customer")
        add_button.clicked.connect(self.add_customer)

        top_bar_layout.addWidget(QLabel("Search:"))
        top_bar_layout.addWidget(self.search_input)
        top_bar_layout.addStretch()
        top_bar_layout.addWidget(add_button)

        # Customer Table
        self.table = QTableWidget()
        self.table.setColumnCount(6)
        self.table.setHorizontalHeaderLabels(
            ["ID", "Full Name", "Phone", "Email", "Join Date", "Actions"]
        )
        self.table.setEditTriggers(QTableWidget.NoEditTriggers)
        self.table.setAlternatingRowColors(True)
        self.table.verticalHeader().setVisible(False)
        self.table.verticalHeader().setDefaultSectionSize(40)

        header = self.table.horizontalHeader()
        # FIX: Adjusted column resize modes for better layout
        # Let 'Full Name' and 'Email' stretch to fill available space
        header.setSectionResizeMode(1, QHeaderView.Stretch)
        header.setSectionResizeMode(3, QHeaderView.Stretch)
        # Resize other columns to fit their content snugly
        header.setSectionResizeMode(0, QHeaderView.ResizeToContents)
        header.setSectionResizeMode(2, QHeaderView.ResizeToContents)
        header.setSectionResizeMode(4, QHeaderView.ResizeToContents)
        header.setSectionResizeMode(5, QHeaderView.ResizeToContents)

        # Add widgets to layout
        main_layout.addWidget(title_label)
        main_layout.addLayout(top_bar_layout)
        main_layout.addWidget(self.table)

        self.load_customers()

    def load_customers(self):
        """Loads and displays customers from the database."""
        search_term = self.search_input.text()
        query = "SELECT * FROM Customers WHERE FullName LIKE ? OR PhoneNumber LIKE ? ORDER BY FullName"
        params = (f"%{search_term}%", f"%{search_term}%")

        try:
            customers = self.db.cursor.execute(query, params).fetchall()
            self.table.setRowCount(0)

            for row_idx, customer in enumerate(customers):
                self.table.insertRow(row_idx)
                self.table.setItem(
                    row_idx, 0, QTableWidgetItem(str(customer["CustomerID"]))
                )
                self.table.setItem(row_idx, 1, QTableWidgetItem(customer["FullName"]))
                self.table.setItem(
                    row_idx, 2, QTableWidgetItem(customer["PhoneNumber"])
                )
                self.table.setItem(row_idx, 3, QTableWidgetItem(customer["Email"]))
                self.table.setItem(row_idx, 4, QTableWidgetItem(customer["JoinDate"]))
                self._add_action_buttons(row_idx, customer["CustomerID"])

        except Exception as e:
            QMessageBox.critical(
                self, "Database Error", f"Failed to load customers: {e}"
            )

    def _add_action_buttons(self, row_idx, customer_id):
        """Adds edit and delete buttons to a table row."""
        # FIX: Removed brackets from text to make them look like standard buttons
        edit_btn = QPushButton("Edit")
        # FIX: Removed setFixedSize and setStyleSheet to use default button appearance
        edit_btn.clicked.connect(lambda: self.edit_customer(customer_id))

        delete_btn = QPushButton("Delete")
        # FIX: Removed setFixedSize and setStyleSheet to use default button appearance
        delete_btn.clicked.connect(lambda: self.delete_customer(customer_id))

        actions_layout = QHBoxLayout()
        actions_layout.addWidget(edit_btn)
        actions_layout.addWidget(delete_btn)
        actions_layout.setContentsMargins(5, 0, 5, 0)
        actions_layout.setSpacing(5)

        # Container widget is necessary to hold the layout in a table cell
        container = QWidget()
        container.setLayout(actions_layout)
        self.table.setCellWidget(row_idx, 5, container)

    def add_customer(self):
        """Opens the dialog to add a new customer."""
        dialog = CustomerDialog(self.db, self.user_data, parent=self)
        if dialog.exec():
            self.load_customers()

    def edit_customer(self, customer_id):
        """Opens the dialog to edit an existing customer."""
        dialog = CustomerDialog(
            self.db, self.user_data, customer_id=customer_id, parent=self
        )
        if dialog.exec():
            self.load_customers()

    def delete_customer(self, customer_id):
        """Confirms and deletes a customer from the database."""
        reply = QMessageBox.question(
            self,
            "Confirm Delete",
            "Are you sure you want to delete this customer?",
            QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No,
        )
        if reply == QMessageBox.StandardButton.Yes:
            try:
                linked_sales = self.db.cursor.execute(
                    "SELECT 1 FROM Sales WHERE CustomerID = ?", (customer_id,)
                ).fetchone()
                if linked_sales:
                    QMessageBox.warning(
                        self,
                        "Delete Failed",
                        "Cannot delete. Customer is linked to existing sales records.",
                    )
                    return

                # Get customer details before deleting for logging
                customer_name = self.db.cursor.execute(
                    "SELECT FullName FROM Customers WHERE CustomerID=?", (customer_id,)
                ).fetchone()["FullName"]

                self.db.cursor.execute(
                    "DELETE FROM Customers WHERE CustomerID = ?", (customer_id,)
                )
                self.db.conn.commit()

                # --- AUDIT TRAIL LOGGING ---
                details = f"Deleted Customer | ID: {customer_id}, Name: {customer_name}"
                self.db.log_activity(
                    self.user_data["Username"], "Deleted", "Customers", details
                )

                QMessageBox.information(
                    self, "Success", "Customer deleted successfully."
                )
                self.load_customers()
            except Exception as e:
                self.db.conn.rollback()
                QMessageBox.critical(
                    self, "Delete Failed", f"Could not delete customer: {e}"
                )


# This block allows you to run and test this module independently
if __name__ == "__main__":
    app = QApplication(sys.argv)
    # It's better to handle potential missing style.css gracefully
    try:
        with open("style.css", "r") as f:
            app.setStyleSheet(f.read())
    except FileNotFoundError:
        print("Warning: style.css not found. Using default application style.")

    db_connection = Database()
    main_window = QMainWindow()
    # Dummy user_data for testing purposes
    customers_widget = CustomersModule(
        db_connection, {"Username": "test_admin", "Role": "Admin"}
    )
    main_window.setCentralWidget(customers_widget)
    main_window.setWindowTitle("Customers Module Test")
    main_window.resize(1200, 700)
    main_window.show()
    sys.exit(app.exec())
