import sys
import os
from datetime import date
import datetime as _dt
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
    QComboBox,
    QDateEdit,
    QDoubleSpinBox,
    QTextEdit,
    QSpinBox,
)
from PySide6.QtCore import Qt, QDate
from PySide6.QtGui import QColor

# Assume db_connector.py exists and is correct
from db_connector import Database


class InventoryDialog(QDialog):
    """A dialog window for adding or editing inventory/medicine details."""

    def __init__(self, db, user_data, medicine_id=None, parent=None):
        super().__init__(parent)
        self.db = db
        self.user_data = user_data
        self.medicine_id = medicine_id
        self.is_edit_mode = self.medicine_id is not None

        self.setWindowTitle(
            "Edit Medicine" if self.is_edit_mode else "Add New Medicine"
        )
        self.setMinimumWidth(500)

        # Form Widgets
        self.name_input = QLineEdit()
        self.description_input = QTextEdit()
        self.category_input = QLineEdit()
        self.purchase_price_input = QDoubleSpinBox(maximum=99999.99, minimum=0.0)
        self.unit_price_input = QDoubleSpinBox(maximum=99999.99, minimum=0.0)
        self.quantity_input = QSpinBox(maximum=99999, minimum=0)
        self.expiry_date_input = QDateEdit(calendarPopup=True)
        self.expiry_date_input.setDate(QDate.currentDate().addYears(1))
        self.supplier_input = QComboBox()

        # Layout
        form_layout = QFormLayout(self)
        form_layout.addRow("Medicine Name:", self.name_input)
        form_layout.addRow("Description:", self.description_input)
        form_layout.addRow("Category:", self.category_input)
        form_layout.addRow("Purchase Price:", self.purchase_price_input)
        form_layout.addRow("Unit Price (Selling):", self.unit_price_input)
        form_layout.addRow("Quantity in Stock:", self.quantity_input)
        form_layout.addRow("Expiry Date:", self.expiry_date_input)
        form_layout.addRow("Supplier:", self.supplier_input)

        # Buttons
        save_button = QPushButton("Save Medicine")
        cancel_button = QPushButton("Cancel")
        save_button.clicked.connect(self.save_item)
        cancel_button.clicked.connect(self.reject)

        button_layout = QHBoxLayout()
        button_layout.addStretch()
        button_layout.addWidget(cancel_button)
        button_layout.addWidget(save_button)
        form_layout.addRow(button_layout)

        self._load_suppliers()
        if self.is_edit_mode:
            self.load_medicine_data()

    def _load_suppliers(self):
        """Loads suppliers from the database into the combo box."""
        try:
            suppliers = self.db.cursor.execute(
                "SELECT SupplierID, Name FROM Suppliers ORDER BY Name"
            ).fetchall()
            self.supplier_input.addItem("None", None)
            for supplier in suppliers:
                self.supplier_input.addItem(supplier["Name"], supplier["SupplierID"])
        except Exception as e:
            QMessageBox.critical(self, "Error", f"Could not load suppliers: {e}")

    def load_medicine_data(self):
        """Loads existing medicine data into the form for editing."""
        item = self.db.cursor.execute(
            "SELECT * FROM Inventory WHERE MedicineID = ?", (self.medicine_id,)
        ).fetchone()
        if item:
            self.name_input.setText(item["Name"])
            self.description_input.setText(item["Description"])
            self.category_input.setText(item["Category"])
            self.purchase_price_input.setValue(item["PurchasePrice"])
            self.unit_price_input.setValue(item["UnitPrice"])
            self.quantity_input.setValue(item["QuantityInStock"])
            self.expiry_date_input.setDate(
                QDate.fromString(item["ExpiryDate"], "yyyy-MM-dd")
            )

            supplier_id = item["SupplierID"]
            if supplier_id:
                index = self.supplier_input.findData(supplier_id)
                if index >= 0:
                    self.supplier_input.setCurrentIndex(index)
            else:
                self.supplier_input.setCurrentIndex(0)

    def save_item(self):
        """Validates and saves the inventory item data."""
        name = self.name_input.text().strip()
        unit_price = self.unit_price_input.value()
        quantity = self.quantity_input.value()
        expiry_date = self.expiry_date_input.date().toString("yyyy-MM-dd")

        if not name or unit_price <= 0:
            QMessageBox.warning(
                self,
                "Input Error",
                "Medicine Name and a valid Unit Price are required.",
            )
            return

        supplier_id = self.supplier_input.currentData()

        params = (
            name,
            self.description_input.toPlainText().strip(),
            self.category_input.text().strip(),
            self.purchase_price_input.value(),
            unit_price,
            quantity,
            expiry_date,
            supplier_id,
        )

        try:
            if self.is_edit_mode:
                self.db.cursor.execute(
                    """
                    UPDATE Inventory SET Name=?, Description=?, Category=?, PurchasePrice=?, 
                    UnitPrice=?, QuantityInStock=?, ExpiryDate=?, SupplierID=?
                    WHERE MedicineID=?
                """,
                    (*params, self.medicine_id),
                )
            else:
                self.db.cursor.execute(
                    """
                    INSERT INTO Inventory (Name, Description, Category, PurchasePrice, 
                    UnitPrice, QuantityInStock, ExpiryDate, SupplierID)
                    VALUES (?, ?, ?, ?, ?, ?, ?, ?)
                """,
                    params,
                )

            self.db.conn.commit()

            # --- AUDIT TRAIL LOGGING ---
            action = "Updated" if self.is_edit_mode else "Created"
            medicine_id = (
                self.medicine_id if self.is_edit_mode else self.db.cursor.lastrowid
            )
            details = f"MedicineID: {medicine_id}, Name: {name}, Stock: {quantity}"
            self.db.log_activity(
                self.user_data["Username"], action, "Inventory", details
            )

            QMessageBox.information(
                self, "Success", "Medicine details saved successfully."
            )
            self.accept()
        except self.db.conn.IntegrityError:
            QMessageBox.critical(
                self, "Error", f"A medicine with the name '{name}' might already exist."
            )
        except Exception as e:
            self.db.conn.rollback()
            QMessageBox.critical(
                self, "Database Error", f"Could not save medicine: {e}"
            )


class InventoryModule(QWidget):
    """A widget for managing the medicine inventory."""

    def __init__(self, db_connector: Database, user_data: dict):
        super().__init__()
        self.db = db_connector
        self.user_data = user_data

        main_layout = QVBoxLayout(self)
        main_layout.setContentsMargins(25, 25, 25, 25)
        main_layout.setSpacing(15)

        title_label = QLabel("Inventory Management")
        title_label.setObjectName("TitleLabel")

        top_bar_layout = QHBoxLayout()
        self.search_input = QLineEdit()
        self.search_input.setPlaceholderText("Search by name, category...")
        self.search_input.textChanged.connect(self.load_inventory)
        self.category_filter = QComboBox()
        self.category_filter.currentIndexChanged.connect(self.load_inventory)
        add_button = QPushButton("Add New Medicine")
        add_button.clicked.connect(self.add_item)

        refresh_button = QPushButton("Refresh Inventory")
        refresh_button.setToolTip("Reload inventory table")
        refresh_button.clicked.connect(self.load_inventory)

        top_bar_layout.addWidget(QLabel("Search:"))
        top_bar_layout.addWidget(self.search_input, 1)
        top_bar_layout.addSpacing(20)
        top_bar_layout.addWidget(QLabel("Filter by Category:"))
        top_bar_layout.addWidget(self.category_filter, 1)
        top_bar_layout.addStretch()
        top_bar_layout.addWidget(refresh_button)  # Add the refresh button
        top_bar_layout.addWidget(add_button)      # Add the "Add New Medicine" button

        self.table = QTableWidget()
        self.table.setColumnCount(9)
        self.table.setHorizontalHeaderLabels(
            [
                "ID",
                "Name",
                "Category",
                "Purchase Price",
                "Unit Price",
                "Stock",
                "Expiry Date",
                "Supplier",
                "Actions",
            ]
        )
        self.table.setEditTriggers(QTableWidget.NoEditTriggers)
        self.table.setAlternatingRowColors(True)
        self.table.verticalHeader().setVisible(False)
        self.table.verticalHeader().setDefaultSectionSize(40)

        header = self.table.horizontalHeader()
        # FIX: Adjusted column resize modes for better layout
        header.setSectionResizeMode(1, QHeaderView.Stretch)  # Name
        header.setSectionResizeMode(2, QHeaderView.Stretch)  # Category
        header.setSectionResizeMode(7, QHeaderView.Stretch)  # Supplier
        header.setSectionResizeMode(0, QHeaderView.ResizeToContents)  # ID
        header.setSectionResizeMode(3, QHeaderView.ResizeToContents)  # Purchase Price
        header.setSectionResizeMode(4, QHeaderView.ResizeToContents)  # Unit Price
        header.setSectionResizeMode(5, QHeaderView.ResizeToContents)  # Stock
        header.setSectionResizeMode(6, QHeaderView.ResizeToContents)  # Expiry
        header.setSectionResizeMode(8, QHeaderView.ResizeToContents)  # Actions

        main_layout.addWidget(title_label)
        main_layout.addLayout(top_bar_layout)
        main_layout.addWidget(self.table)

        self.populate_category_filter()
        self.load_inventory()

    def populate_category_filter(self):
        """Populates the category filter combo box with distinct categories."""
        try:
            self.category_filter.blockSignals(True)
            self.category_filter.clear()
            self.category_filter.addItem("All Categories", None)
            categories = self.db.cursor.execute(
                "SELECT DISTINCT Category FROM Inventory WHERE Category IS NOT NULL AND Category != '' ORDER BY Category"
            ).fetchall()
            for category in categories:
                self.category_filter.addItem(category["Category"])
        except Exception as e:
            print(f"Could not populate categories: {e}")
        finally:
            self.category_filter.blockSignals(False)

    def load_inventory(self):
        """Loads inventory data with search and filter functionality and conditional formatting."""
        try:
            settings = {
                row["Key"]: row["Value"]
                for row in self.db.cursor.execute(
                    "SELECT Key, Value FROM Settings"
                ).fetchall()
            }
            low_stock_threshold = int(settings.get("low_stock_threshold", 20))
            expiry_warning_days = int(settings.get("expiry_warning_days", 90))
        except Exception:
            low_stock_threshold, expiry_warning_days = 20, 90

        search_term = self.search_input.text()
        category = self.category_filter.currentText()
        query = "SELECT inv.*, sup.Name as SupplierName FROM Inventory inv LEFT JOIN Suppliers sup ON inv.SupplierID = sup.SupplierID WHERE (inv.Name LIKE ? OR inv.Category LIKE ?)"
        params = [f"%{search_term}%", f"%{search_term}%"]
        if category != "All Categories":
            query += " AND inv.Category = ?"
            params.append(category)
        query += " ORDER BY inv.Name"
        try:
            items = self.db.cursor.execute(query, params).fetchall()
            self.table.setRowCount(0)
            today = _dt.date.today()
            warn_stock_color = QColor("#FFF7ED")
            warn_expiry_color = QColor("#FFEBEE")

            for row_idx, item in enumerate(items):
                self.table.insertRow(row_idx)
                self.table.setItem(
                    row_idx, 0, QTableWidgetItem(str(item["MedicineID"]))
                )
                self.table.setItem(row_idx, 1, QTableWidgetItem(item["Name"]))
                self.table.setItem(row_idx, 2, QTableWidgetItem(item["Category"]))
                self.table.setItem(
                    row_idx, 3, QTableWidgetItem(f"{item['PurchasePrice']:.2f}")
                )
                self.table.setItem(
                    row_idx, 4, QTableWidgetItem(f"{item['UnitPrice']:.2f}")
                )
                stock_item = QTableWidgetItem(str(item["QuantityInStock"]))
                self.table.setItem(row_idx, 5, stock_item)
                expiry_item = QTableWidgetItem(item["ExpiryDate"])
                self.table.setItem(row_idx, 6, expiry_item)
                self.table.setItem(
                    row_idx,
                    7,
                    QTableWidgetItem((dict(item).get("SupplierName") or "-")),
                )

                # Conditional formatting
                try:
                    stock_val = (
                        int(item["QuantityInStock"])
                        if item["QuantityInStock"] is not None
                        else 0
                    )
                    if stock_val <= low_stock_threshold:
                        stock_item.setBackground(warn_stock_color)
                    exp_str = dict(item).get("ExpiryDate")
                    if exp_str:
                        exp_date = _dt.datetime.strptime(exp_str, "%Y-%m-%d").date()
                        if (exp_date - today).days <= expiry_warning_days:
                            expiry_item.setBackground(warn_expiry_color)
                except (ValueError, TypeError):
                    pass  # Ignore formatting errors if data is invalid

                self._add_action_buttons(row_idx, item["MedicineID"])

        except Exception as e:
            QMessageBox.critical(
                self, "Database Error", f"Failed to load inventory: {e}"
            )

    def _add_action_buttons(self, row_idx, medicine_id):
        """Adds standard edit and delete buttons to a table row."""
        # FIX: Changed to standard buttons, removed custom styles and fixed size
        edit_btn = QPushButton("Edit")
        edit_btn.setToolTip("Edit this medicine's details")
        edit_btn.clicked.connect(lambda: self.edit_item(medicine_id))

        delete_btn = QPushButton("Delete")
        delete_btn.setToolTip("Delete this medicine from inventory")
        delete_btn.clicked.connect(lambda: self.delete_item(medicine_id))

        actions_layout = QHBoxLayout()
        actions_layout.addWidget(edit_btn)
        actions_layout.addWidget(delete_btn)
        actions_layout.setContentsMargins(5, 0, 5, 0)
        actions_layout.setSpacing(5)

        container = QWidget()
        container.setLayout(actions_layout)
        self.table.setCellWidget(row_idx, 8, container)

    def add_item(self):
        """Opens a dialog to add a new inventory item."""
        dialog = InventoryDialog(self.db, self.user_data, parent=self)
        if dialog.exec():
            self.populate_category_filter()
            self.load_inventory()

    def edit_item(self, medicine_id):
        """Opens a dialog to edit an existing inventory item."""
        dialog = InventoryDialog(
            self.db, self.user_data, medicine_id=medicine_id, parent=self
        )
        if dialog.exec():
            self.populate_category_filter()
            self.load_inventory()

    def delete_item(self, medicine_id):
        """Confirms and deletes a medicine from the database."""
        reply = QMessageBox.question(
            self,
            "Confirm Delete",
            "Are you sure you want to delete this medicine?",
            QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No,
        )
        if reply == QMessageBox.StandardButton.Yes:
            try:
                in_sales = self.db.cursor.execute(
                    "SELECT 1 FROM SaleItems WHERE MedicineID = ?", (medicine_id,)
                ).fetchone()
                in_purchases = self.db.cursor.execute(
                    "SELECT 1 FROM PurchaseItems WHERE MedicineID = ?", (medicine_id,)
                ).fetchone()
                if in_sales or in_purchases:
                    QMessageBox.warning(
                        self,
                        "Delete Failed",
                        "Cannot delete. Medicine is linked to sale or purchase records.",
                    )
                    return

                item_name = self.db.cursor.execute(
                    "SELECT Name FROM Inventory WHERE MedicineID=?", (medicine_id,)
                ).fetchone()["Name"]

                self.db.cursor.execute(
                    "DELETE FROM Inventory WHERE MedicineID = ?", (medicine_id,)
                )
                self.db.conn.commit()

                # --- AUDIT TRAIL LOGGING ---
                details = f"Deleted Medicine | ID: {medicine_id}, Name: {item_name}"
                self.db.log_activity(
                    self.user_data["Username"], "Deleted", "Inventory", details
                )

                QMessageBox.information(
                    self, "Success", "Medicine deleted successfully."
                )
                self.populate_category_filter()
                self.load_inventory()
            except Exception as e:
                self.db.conn.rollback()
                QMessageBox.critical(
                    self, "Delete Failed", f"Could not delete medicine: {e}"
                )


def update_stock(
    self, medicine_id: int, quantity_change: int, operation: str = "Sale"
) -> bool:
    """
    Updates inventory stock for a given medicine.

    Args:
        medicine_id (int): ID of the medicine.
        quantity_change (int): Quantity to add (purchase) or subtract (sale).
        operation (str): Either "Sale" or "Purchase" for logging purposes.

    Returns:
        bool: True if stock updated successfully, False otherwise.
    """
    try:
        # Validate operation
        if operation not in ["Sale", "Purchase"]:
            raise ValueError("Operation must be 'Sale' or 'Purchase'")

        # Get current stock
        current_stock = self.db.cursor.execute(
            "SELECT QuantityInStock FROM Inventory WHERE MedicineID = ?",
            (medicine_id,),
        ).fetchone()

        if current_stock is None:
            raise ValueError("Medicine not found in inventory")

        new_stock = current_stock["QuantityInStock"]

        if operation == "Sale":
            # Decrease stock
            new_stock -= quantity_change
            if new_stock < 0:
                raise ValueError("Not enough stock available")
        else:
            # Increase stock for purchase
            new_stock += quantity_change

        # Update Inventory
        self.db.cursor.execute(
            "UPDATE Inventory SET QuantityInStock = ? WHERE MedicineID = ?",
            (new_stock, medicine_id),
        )
        self.db.conn.commit()

        # Audit trail
        self.db.log_activity(
            self.user_data["Username"],
            operation,
            "Inventory",
            f"MedicineID: {medicine_id}, Quantity {operation}: {quantity_change}, New Stock: {new_stock}",
        )

        # Refresh table in real-time
        self.load_inventory()

        return True

    except Exception as e:
        self.db.conn.rollback()
        QMessageBox.critical(None, "Inventory Update Failed", str(e))
        return False


# This block allows you to run and test this module independently
if __name__ == "__main__":
    app = QApplication(sys.argv)
    try:
        with open("style.css", "r") as f:
            app.setStyleSheet(f.read())
    except FileNotFoundError:
        print("Warning: style.css not found. Using default application style.")

    db_connection = Database()
    main_window = QMainWindow()
    inventory_widget = InventoryModule(
        db_connection, {"Username": "test_admin", "Role": "Admin"}
    )
    main_window.setCentralWidget(inventory_widget)
    main_window.setWindowTitle("Inventory Module Test")
    main_window.resize(1200, 700)
    main_window.show()
    sys.exit(app.exec())
