import sys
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
    QSpinBox,
)
from PySide6.QtCore import Qt, QDate
from PySide6.QtGui import QDoubleValidator, QColor

# Assume db_connector.py exists and is correct
from db_connector import Database


class TransactionDialog(QDialog):
    """A unified dialog for creating/editing Purchases and Returns."""

    def __init__(self, db, user_data, transaction_id=None, parent=None):
        super().__init__(parent)
        self.db = db
        self.user_data = user_data
        self.transaction_id = transaction_id
        self.is_edit_mode = self.transaction_id is not None

        title = "Edit Transaction" if self.is_edit_mode else "Add New Transaction"
        self.setWindowTitle(title)
        self.setMinimumSize(800, 600)

        self.layout = QVBoxLayout(self)
        self.form_layout = QFormLayout()
        self.type_input = QComboBox()
        self.type_input.addItems(["Purchase", "Return"])
        self.supplier_input = QComboBox()
        self.date_input = QDateEdit(QDate.currentDate(), calendarPopup=True)

        self.form_layout.addRow("Transaction Type:", self.type_input)
        self.form_layout.addRow("Supplier:", self.supplier_input)
        self.form_layout.addRow("Date:", self.date_input)
        self.layout.addLayout(self.form_layout)

        self.items_table = QTableWidget()
        self.items_table.setColumnCount(5)
        self.items_table.setHorizontalHeaderLabels(
            ["Medicine", "Quantity", "Price per Unit", "Sub-Total", "Action"]
        )
        self.items_table.verticalHeader().setVisible(False)
        self.items_table.verticalHeader().setDefaultSectionSize(35)

        header = self.items_table.horizontalHeader()
        header.setSectionResizeMode(0, QHeaderView.Stretch)
        header.setSectionResizeMode(1, QHeaderView.ResizeToContents)
        header.setSectionResizeMode(2, QHeaderView.ResizeToContents)
        header.setSectionResizeMode(3, QHeaderView.ResizeToContents)
        header.setSectionResizeMode(4, QHeaderView.ResizeToContents)

        self.items_table.setStyleSheet(
            """
            QLineEdit, QComboBox, QSpinBox {
                font-size: 14px;
                padding: 4px;
            }
            QSpinBox::up-button, QSpinBox::down-button {
                width: 20px;
            }
        """
        )

        self.layout.addWidget(QLabel("<h3>Transaction Items:</h3>"))
        self.layout.addWidget(self.items_table)

        items_ctrl_layout = QHBoxLayout()
        add_item_btn = QPushButton("Add Item")
        add_item_btn.setToolTip("Add a new item to the transaction")
        add_item_btn.clicked.connect(lambda: self._add_item_row())

        self.total_label = QLabel("Grand Total: 0.00 PKR")
        self.total_label.setStyleSheet(
            "font-size: 16px; font-weight: bold; color: #1E3A8A;"
        )
        items_ctrl_layout.addWidget(add_item_btn)
        items_ctrl_layout.addStretch()
        items_ctrl_layout.addWidget(self.total_label)
        self.layout.addLayout(items_ctrl_layout)

        save_cancel_layout = QHBoxLayout()
        save_btn = QPushButton("Save Transaction")
        save_btn.setToolTip("Save the transaction to the database")
        save_btn.clicked.connect(self.save_transaction)

        cancel_btn = QPushButton("Cancel")
        cancel_btn.setToolTip("Cancel and close dialog")
        cancel_btn.clicked.connect(self.reject)

        save_cancel_layout.addStretch()
        save_cancel_layout.addWidget(cancel_btn)
        save_cancel_layout.addWidget(save_btn)
        self.layout.addLayout(save_cancel_layout)

        self._load_combos()

        self.type_input.currentTextChanged.connect(self._on_transaction_type_change)

        if self.is_edit_mode:
            self.type_input.setEnabled(False)
            self._load_transaction_data()

    def _load_combos(self):
        try:
            suppliers = self.db.cursor.execute(
                "SELECT SupplierID, Name FROM Suppliers ORDER BY Name"
            ).fetchall()
            for sup in suppliers:
                self.supplier_input.addItem(sup["Name"], sup["SupplierID"])

            self.medicines_data = self.db.cursor.execute(
                "SELECT MedicineID, Name, QuantityInStock FROM Inventory ORDER BY Name"
            ).fetchall()
            self.medicine_stock_lookup = {
                med["MedicineID"]: med["QuantityInStock"] for med in self.medicines_data
            }
        except Exception as e:
            QMessageBox.critical(self, "Error", f"Could not load required data: {e}")

    def _add_item_row(self, item_data=None):
        row = self.items_table.rowCount()
        self.items_table.insertRow(row)

        med_combo = QComboBox()
        for med in self.medicines_data:
            display_text = f"{med['Name']} (Stock: {med['QuantityInStock']})"
            med_combo.addItem(display_text, med["MedicineID"])
        med_combo.setMinimumHeight(40)

        qty_spin = QSpinBox(minimum=1, maximum=9999)
        qty_spin.setMinimumHeight(40)
        price_edit = QLineEdit("0.00")
        price_edit.setValidator(QDoubleValidator(0.0, 99999.99, 2))
        price_edit.setMinimumHeight(40)

        subtotal_display = QLineEdit("0.00")
        subtotal_display.setReadOnly(True)
        subtotal_display.setAlignment(Qt.AlignRight | Qt.AlignVCenter)
        subtotal_display.setMinimumHeight(40)

        del_btn = QPushButton("X")
        del_btn.setToolTip("Remove this item from transaction")
        del_btn.setStyleSheet(
            """
            QPushButton {
                background-color: #FECACA; /* Light Red */
                color: #B91C1C; /* Dark Red Text */
                font-size: 14px;
                font-weight: bold;
                border-radius: 15px;
                border: 1px solid #F87171;
            }
            QPushButton:hover { background-color: #F87171; color: white; }
            QPushButton:pressed { background-color: #EF4444; }
        """
        )
        del_btn.setFixedSize(30, 30)

        del_btn.clicked.connect(
            lambda: self.items_table.removeRow(
                self.items_table.indexAt(del_btn.pos()).row()
            )
        )
        del_btn.clicked.connect(self._update_totals)
        qty_spin.valueChanged.connect(self._update_totals)
        price_edit.textChanged.connect(self._update_totals)
        med_combo.currentIndexChanged.connect(
            lambda index, r=row: self._update_row_quantity_limit(r)
        )

        self.items_table.setCellWidget(row, 0, med_combo)
        self.items_table.setCellWidget(row, 1, qty_spin)
        self.items_table.setCellWidget(row, 2, price_edit)
        self.items_table.setCellWidget(row, 3, subtotal_display)
        self.items_table.setCellWidget(row, 4, del_btn)

        if item_data:
            med_combo.setCurrentIndex(med_combo.findData(item_data["MedicineID"]))
            qty_spin.setValue(abs(item_data["Quantity"]))
            price_edit.setText(str(item_data["CostPerUnit"]))

        self._update_row_quantity_limit(row)
        self._update_totals()

    def _update_row_quantity_limit(self, row):
        is_return = self.type_input.currentText() == "Return"
        qty_spin = self.items_table.cellWidget(row, 1)
        med_combo = self.items_table.cellWidget(row, 0)

        if not qty_spin or not med_combo:
            return

        if is_return:
            med_id = med_combo.currentData()
            stock = self.medicine_stock_lookup.get(med_id, 0)
            qty_spin.setMaximum(stock if stock > 0 else 1)
            qty_spin.setEnabled(stock > 0)
        else:
            qty_spin.setMaximum(9999)
            qty_spin.setEnabled(True)

    def _on_transaction_type_change(self, trans_type):
        for row in range(self.items_table.rowCount()):
            self._update_row_quantity_limit(row)

    def _update_totals(self):
        grand_total = 0.0
        for row in range(self.items_table.rowCount()):
            try:
                qty = self.items_table.cellWidget(row, 1).value()
                price_text = self.items_table.cellWidget(row, 2).text()
                price = float(price_text) if price_text else 0.0
                subtotal = qty * price
                self.items_table.cellWidget(row, 3).setText(f"{subtotal:.2f}")
                grand_total += subtotal
            except (ValueError, AttributeError):
                continue
        self.total_label.setText(f"Grand Total: {grand_total:.2f} PKR")

    def _load_transaction_data(self):
        purchase = self.db.cursor.execute(
            "SELECT * FROM Purchases WHERE PurchaseID=?", (self.transaction_id,)
        ).fetchone()
        if purchase["TotalCost"] < 0:
            self.type_input.setCurrentText("Return")
        else:
            self.type_input.setCurrentText("Purchase")
        self.supplier_input.setCurrentIndex(
            self.supplier_input.findData(purchase["SupplierID"])
        )
        self.date_input.setDate(QDate.fromString(purchase["OrderDate"], "yyyy-MM-dd"))
        items = self.db.cursor.execute(
            "SELECT * FROM PurchaseItems WHERE PurchaseID=?", (self.transaction_id,)
        ).fetchall()
        for item in items:
            self._add_item_row(item)

    def save_transaction(self):
        if self.items_table.rowCount() == 0:
            QMessageBox.warning(
                self, "Input Error", "Transaction must contain at least one item."
            )
            return

        is_return = self.type_input.currentText() == "Return"

        for row in range(self.items_table.rowCount()):
            price_widget = self.items_table.cellWidget(row, 2)
            price = 0.0
            try:
                price = float(price_widget.text())
            except (ValueError, AttributeError):
                pass
            if price <= 0:
                QMessageBox.warning(
                    self,
                    "Invalid Price",
                    f"Price for item in row {row + 1} must be greater than zero.",
                )
                return
            if is_return:
                qty_widget, med_combo = self.items_table.cellWidget(
                    row, 1
                ), self.items_table.cellWidget(row, 0)
                med_id = med_combo.currentData()
                stock = self.medicine_stock_lookup.get(med_id, 0)
                if qty_widget.value() > stock:
                    med_name = med_combo.currentText().split(" (")[0]
                    QMessageBox.warning(
                        self,
                        "Invalid Quantity",
                        f"Return quantity for '{med_name}' cannot exceed current stock ({stock}).",
                    )
                    return

        multiplier = -1 if is_return else 1
        supplier_id = self.supplier_input.currentData()
        order_date = self.date_input.date().toString("yyyy-MM-dd")
        total_cost = (
            float(self.total_label.text().split(":")[1].strip().split(" ")[0])
            * multiplier
        )

        try:
            self.db.conn.execute("BEGIN TRANSACTION")
            if self.is_edit_mode:
                old_items = self.db.cursor.execute(
                    "SELECT MedicineID, Quantity FROM PurchaseItems WHERE PurchaseID = ?",
                    (self.transaction_id,),
                ).fetchall()
                for item in old_items:
                    self.db.conn.execute(
                        "UPDATE Inventory SET QuantityInStock = QuantityInStock - ? WHERE MedicineID = ?",
                        (item["Quantity"], item["MedicineID"]),
                    )
                self.db.conn.execute(
                    "UPDATE Purchases SET SupplierID=?, OrderDate=?, TotalCost=?, Status='Completed' WHERE PurchaseID=?",
                    (supplier_id, order_date, total_cost, self.transaction_id),
                )
                self.db.conn.execute(
                    "DELETE FROM PurchaseItems WHERE PurchaseID=?",
                    (self.transaction_id,),
                )
                purchase_id = self.transaction_id
            else:
                cursor = self.db.conn.execute(
                    "INSERT INTO Purchases (SupplierID, OrderDate, TotalCost, Status) VALUES (?, ?, ?, 'Completed')",
                    (supplier_id, order_date, total_cost),
                )
                purchase_id = cursor.lastrowid
            for row in range(self.items_table.rowCount()):
                med_id, qty, cost = (
                    self.items_table.cellWidget(row, 0).currentData(),
                    self.items_table.cellWidget(row, 1).value() * multiplier,
                    float(self.items_table.cellWidget(row, 2).text()),
                )
                self.db.conn.execute(
                    "INSERT INTO PurchaseItems (PurchaseID, MedicineID, Quantity, CostPerUnit) VALUES (?, ?, ?, ?)",
                    (purchase_id, med_id, qty, cost),
                )
                self.db.conn.execute(
                    "UPDATE Inventory SET QuantityInStock = QuantityInStock + ? WHERE MedicineID = ?",
                    (qty, med_id),
                )
            self.db.conn.commit()
            action, trans_type = ("Updated" if self.is_edit_mode else "Created"), (
                "Return" if is_return else "Purchase"
            )
            details = f"{trans_type} | ID: {purchase_id}, Total: {abs(total_cost):.2f}"
            self.db.log_activity(
                self.user_data["Username"], action, "Purchases", details
            )
            QMessageBox.information(
                self, "Success", "Transaction saved and inventory updated."
            )
            self.accept()
        except Exception as e:
            self.db.conn.rollback()
            QMessageBox.critical(
                self, "Database Error", f"Could not save transaction: {e}"
            )


class PurchasesModule(QWidget):
    """A module for managing Purchases and Returns."""

    def __init__(self, db_connector: Database, user_data: dict):
        super().__init__()
        self.db, self.user_data = db_connector, user_data
        main_layout = QVBoxLayout(self)
        main_layout.setContentsMargins(25, 25, 25, 25)
        main_layout.setSpacing(15)
        title_label = QLabel("Purchases & Returns Management")
        title_label.setObjectName("TitleLabel")
        top_bar_layout = QHBoxLayout()
        self.search_input = QLineEdit()
        self.search_input.setPlaceholderText("Search by Supplier Name or ID...")
        self.search_input.textChanged.connect(self.load_transactions)
        self.type_filter = QComboBox()
        self.type_filter.addItems(
            ["All Transactions", "Purchases Only", "Returns Only"]
        )
        self.type_filter.currentIndexChanged.connect(self.load_transactions)
        add_button = QPushButton("Add New Transaction")
        add_button.clicked.connect(self.add_transaction)
        top_bar_layout.addWidget(QLabel("Search:"))
        top_bar_layout.addWidget(self.search_input, 1)
        top_bar_layout.addSpacing(20)
        top_bar_layout.addWidget(QLabel("Filter:"))
        top_bar_layout.addWidget(self.type_filter, 1)
        top_bar_layout.addStretch()
        top_bar_layout.addWidget(add_button)
        self.table = QTableWidget()
        self.table.setColumnCount(6)
        self.table.setHorizontalHeaderLabels(
            ["ID", "Type", "Supplier", "Date", "Total Amount", "Actions"]
        )
        self.table.setEditTriggers(QTableWidget.NoEditTriggers)
        self.table.setAlternatingRowColors(True)
        self.table.verticalHeader().setVisible(False)
        self.table.verticalHeader().setDefaultSectionSize(40)
        header = self.table.horizontalHeader()
        header.setSectionResizeMode(2, QHeaderView.Stretch)
        for i in [0, 1, 3, 4, 5]:
            header.setSectionResizeMode(i, QHeaderView.ResizeToContents)
        main_layout.addWidget(title_label)
        main_layout.addLayout(top_bar_layout)
        main_layout.addWidget(self.table)
        self.load_transactions()

    def load_transactions(self):
        search_term, filter_type = (
            self.search_input.text(),
            self.type_filter.currentText(),
        )
        query = "SELECT p.PurchaseID, p.OrderDate, p.TotalCost, s.Name as SupplierName FROM Purchases p LEFT JOIN Suppliers s ON p.SupplierID = s.SupplierID WHERE (s.Name LIKE ? OR p.PurchaseID LIKE ?)"
        params = [f"%{search_term}%", f"%{search_term}%"]
        if filter_type == "Purchases Only":
            query += " AND p.TotalCost >= 0"
        elif filter_type == "Returns Only":
            query += " AND p.TotalCost < 0"
        query += " ORDER BY p.OrderDate DESC, p.PurchaseID DESC"
        try:
            transactions = self.db.cursor.execute(query, params).fetchall()
            self.table.setRowCount(0)
            for row_idx, trans in enumerate(transactions):
                self.table.insertRow(row_idx)
                is_return = trans["TotalCost"] < 0
                trans_type, return_color = (
                    "Return" if is_return else "Purchase"
                ), QColor("#FFEBEE")
                items_to_set = [
                    str(trans["PurchaseID"]),
                    trans_type,
                    (trans["SupplierName"] or "N/A"),
                    trans["OrderDate"],
                    f"{abs(trans['TotalCost']):.2f} PKR",
                ]
                for col, text in enumerate(items_to_set):
                    item = QTableWidgetItem(text)
                    if is_return:
                        item.setBackground(return_color)
                    self.table.setItem(row_idx, col, item)
                self._add_action_buttons(row_idx, trans["PurchaseID"])
        except Exception as e:
            QMessageBox.critical(
                self, "Database Error", f"Failed to load transactions: {e}"
            )

    def _add_action_buttons(self, row_idx, transaction_id):
        # FIX: Corrected error by defining container first
        edit_btn, delete_btn = QPushButton("Edit"), QPushButton("Delete")
        edit_btn.setToolTip("Edit this transaction")
        delete_btn.setToolTip("Delete this transaction (will revert stock changes)")
        edit_btn.clicked.connect(lambda: self.edit_transaction(transaction_id))
        delete_btn.clicked.connect(lambda: self.delete_transaction(transaction_id))

        container = QWidget()
        layout = QHBoxLayout(container)
        # FIX: Changed addWidgets to multiple addWidget calls
        layout.addWidget(edit_btn)
        layout.addWidget(delete_btn)
        layout.setContentsMargins(5, 0, 5, 0)
        layout.setSpacing(5)
        self.table.setCellWidget(row_idx, 5, container)

    def add_transaction(self):
        dialog = TransactionDialog(self.db, self.user_data, parent=self)
        if dialog.exec():
            self.load_transactions()

    def edit_transaction(self, transaction_id):
        dialog = TransactionDialog(
            self.db, self.user_data, transaction_id=transaction_id, parent=self
        )
        if dialog.exec():
            self.load_transactions()

    def delete_transaction(self, transaction_id):
        reply = QMessageBox.question(
            self,
            "Confirm Delete",
            "Are you sure you want to delete this transaction? This will revert the stock changes.",
            QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No,
        )
        if reply == QMessageBox.StandardButton.No:
            return
        try:
            self.db.conn.execute("BEGIN TRANSACTION")
            trans_details = self.db.cursor.execute(
                "SELECT TotalCost FROM Purchases WHERE PurchaseID=?", (transaction_id,)
            ).fetchone()
            items = self.db.cursor.execute(
                "SELECT MedicineID, Quantity FROM PurchaseItems WHERE PurchaseID = ?",
                (transaction_id,),
            ).fetchall()
            for item in items:
                self.db.conn.execute(
                    "UPDATE Inventory SET QuantityInStock = QuantityInStock - ? WHERE MedicineID = ?",
                    (item["Quantity"], item["MedicineID"]),
                )
            self.db.conn.execute(
                "DELETE FROM Purchases WHERE PurchaseID = ?", (transaction_id,)
            )
            self.db.conn.commit()
            trans_type = "Return" if trans_details["TotalCost"] < 0 else "Purchase"
            details = f"Deleted Transaction | ID: {transaction_id}, Type: {trans_type}, Total: {abs(trans_details['TotalCost']):.2f}"
            self.db.log_activity(
                self.user_data["Username"], "Deleted", "Purchases", details
            )
            QMessageBox.information(
                self, "Success", "Transaction deleted and inventory stock updated."
            )
            self.load_transactions()
        except Exception as e:
            self.db.conn.rollback()
            QMessageBox.critical(
                self, "Delete Failed", f"Could not delete transaction: {e}"
            )


if __name__ == "__main__":
    app = QApplication(sys.argv)
    try:
        with open("style.css", "r") as f:
            app.setStyleSheet(f.read())
    except FileNotFoundError:
        print("Warning: style.css not found.")
    db_connection = Database()
    main_window = QMainWindow()
    purchases_widget = PurchasesModule(
        db_connection, {"UserID": 1, "Username": "test_admin", "Role": "Admin"}
    )
    main_window.setCentralWidget(purchases_widget)
    main_window.setWindowTitle("Purchases & Returns Module Test")
    main_window.resize(1200, 700)
    main_window.show()
    sys.exit(app.exec())
