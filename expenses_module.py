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
    QComboBox,
    QDateEdit,
    QDoubleSpinBox,
    QTextEdit,
)
from PySide6.QtCore import Qt, QDate

# Assume db_connector.py exists and is correct
from db_connector import Database


class ExpenseDialog(QDialog):
    """A dialog window for adding or editing an expense record."""

    def __init__(self, db, user_data, expense_id=None, parent=None):
        super().__init__(parent)
        self.db = db
        self.user_data = user_data
        self.expense_id = expense_id
        self.is_edit_mode = self.expense_id is not None

        self.setWindowTitle("Edit Expense" if self.is_edit_mode else "Add New Expense")
        self.setMinimumWidth(450)

        # --- Form Widgets ---
        self.category_input = QComboBox()
        self.category_input.setEditable(True)
        self.category_input.addItems(
            ["Salary", "Rent", "Utilities", "Marketing", "Supplies", "Miscellaneous"]
        )

        self.amount_input = QDoubleSpinBox(maximum=999999.99, minimum=0.01)
        self.amount_input.setPrefix("PKR ")

        self.date_input = QDateEdit(QDate.currentDate(), calendarPopup=True)
        self.description_input = QTextEdit()

        # --- Layout ---
        form_layout = QFormLayout(self)
        form_layout.addRow("Category:", self.category_input)
        form_layout.addRow("Amount:", self.amount_input)
        form_layout.addRow("Expense Date:", self.date_input)
        form_layout.addRow("Description:", self.description_input)

        # --- Buttons ---
        save_button = QPushButton("Save Expense")
        cancel_button = QPushButton("Cancel")
        save_button.clicked.connect(self.save_expense)
        cancel_button.clicked.connect(self.reject)

        button_layout = QHBoxLayout()
        button_layout.addStretch()
        button_layout.addWidget(cancel_button)
        button_layout.addWidget(save_button)
        form_layout.addRow(button_layout)

        if self.is_edit_mode:
            self.load_expense_data()

    def load_expense_data(self):
        """Loads existing expense data into the form for editing."""
        expense = self.db.cursor.execute(
            "SELECT * FROM Expenses WHERE ExpenseID = ?", (self.expense_id,)
        ).fetchone()
        if expense:
            self.category_input.setCurrentText(expense["Category"])
            self.amount_input.setValue(expense["Amount"])
            self.date_input.setDate(
                QDate.fromString(expense["ExpenseDate"], "yyyy-MM-dd")
            )
            self.description_input.setText(expense["Description"])

    def save_expense(self):
        """Validates input and saves expense data to the database."""
        category = self.category_input.currentText().strip()
        amount = self.amount_input.value()
        expense_date = self.date_input.date().toString("yyyy-MM-dd")
        description = self.description_input.toPlainText().strip()
        user_id = self.user_data.get("UserID")  # Default to 1 if not found
        if not user_id:
            QMessageBox.critical(
                self , "Error", "Invalid user . Cannot save expense."
            )
            return
        if not category or amount <= 0:
            QMessageBox.warning(
                self, "Input Error", "A valid Category and Amount are required."
            )
            return

        try:
            if self.is_edit_mode:
                # FIX: Removed stray comma before WHERE clause
                query = "UPDATE Expenses SET Category=?, Amount=?, ExpenseDate=?, Description=? WHERE ExpenseID=?"
                params = (category, amount, expense_date, description, self.expense_id)
                self.db.cursor.execute(query, params)
            else:
                # FIX: Added UserID to the insert statement
                query = "INSERT INTO Expenses (Category, Amount, ExpenseDate, Description, UserID) VALUES (?, ?, ?, ?, ?)"
                params = (category, amount, expense_date, description, user_id)
                self.db.cursor.execute(query, params)

            self.db.conn.commit()

            # --- AUDIT TRAIL LOGGING ---
            action = "Updated" if self.is_edit_mode else "Created"
            expense_id = (
                self.expense_id if self.is_edit_mode else self.db.cursor.lastrowid
            )
            details = (
                f"ExpenseID: {expense_id}, Category: {category}, Amount: {amount:.2f}"
            )
            self.db.log_activity(
                self.user_data["Username"], action, "Expenses", details
            )

            QMessageBox.information(self, "Success", "Expense saved successfully.")
            self.accept()
        except Exception as e:
            self.db.conn.rollback()
            QMessageBox.critical(self, "Database Error", f"Could not save expense: {e}")


class ExpensesModule(QWidget):
    """A widget for managing all operational expenses."""

    def __init__(self, db_connector: Database, user_data: dict):
        super().__init__()
        self.db = db_connector
        self.user_data = user_data

        main_layout = QVBoxLayout(self)
        main_layout.setContentsMargins(25, 25, 25, 25)
        main_layout.setSpacing(15)

        title_label = QLabel("Expense Management")
        title_label.setObjectName("TitleLabel")

        # Top Bar (Filter and Add Button)
        top_bar_layout = QHBoxLayout()
        self.date_filter = QComboBox()
        self.date_filter.addItems(["All Time", "Today", "This Month", "Last 30 Days"])
        self.date_filter.currentIndexChanged.connect(self.load_expenses)

        add_button = QPushButton("Add New Expense")
        add_button.clicked.connect(self.add_expense)

        top_bar_layout.addWidget(QLabel("Filter by Date:"))
        top_bar_layout.addWidget(self.date_filter)
        top_bar_layout.addStretch()
        top_bar_layout.addWidget(add_button)

        # Expenses Table
        self.table = QTableWidget()
        self.table.setColumnCount(6)
        self.table.setHorizontalHeaderLabels(
            ["ID", "Category", "Amount (PKR)", "Expense Date", "Description", "Actions"]
        )
        self.table.setEditTriggers(QTableWidget.NoEditTriggers)
        self.table.setAlternatingRowColors(True)
        self.table.verticalHeader().setVisible(False)
        self.table.verticalHeader().setDefaultSectionSize(40)

        header = self.table.horizontalHeader()
        # FIX: Adjusted column resize modes for better layout
        # Let 'Description' stretch to fill available space
        header.setSectionResizeMode(4, QHeaderView.Stretch)
        # Resize other columns to fit their content snugly
        header.setSectionResizeMode(0, QHeaderView.ResizeToContents)
        header.setSectionResizeMode(1, QHeaderView.ResizeToContents)
        header.setSectionResizeMode(2, QHeaderView.ResizeToContents)
        header.setSectionResizeMode(3, QHeaderView.ResizeToContents)
        header.setSectionResizeMode(5, QHeaderView.ResizeToContents)

        main_layout.addWidget(title_label)
        main_layout.addLayout(top_bar_layout)
        main_layout.addWidget(self.table)

        self.load_expenses()

    def load_expenses(self):
        """Loads and displays expenses from the database, with date filtering."""
        filter_option = self.date_filter.currentText()

        query = "SELECT * FROM Expenses"
        params = []

        today = date.today().isoformat()
        if filter_option == "Today":
            query += " WHERE ExpenseDate = ?"
            params.append(today)
        elif filter_option == "This Month":
            query += " WHERE strftime('%Y-%m', ExpenseDate) = strftime('%Y-%m', 'now')"
        elif filter_option == "Last 30 Days":
            query += " WHERE ExpenseDate >= date('now', '-30 days')"

        query += " ORDER BY ExpenseDate DESC"

        try:
            expenses = self.db.cursor.execute(query, params).fetchall()
            self.table.setRowCount(0)

            for row_idx, expense in enumerate(expenses):
                self.table.insertRow(row_idx)
                self.table.setItem(
                    row_idx, 0, QTableWidgetItem(str(expense["ExpenseID"]))
                )
                self.table.setItem(row_idx, 1, QTableWidgetItem(expense["Category"]))
                self.table.setItem(
                    row_idx, 2, QTableWidgetItem(f"{expense['Amount']:.2f}")
                )
                self.table.setItem(row_idx, 3, QTableWidgetItem(expense["ExpenseDate"]))
                self.table.setItem(row_idx, 4, QTableWidgetItem(expense["Description"]))
                self._add_action_buttons(row_idx, expense["ExpenseID"])

        except Exception as e:
            QMessageBox.critical(
                self, "Database Error", f"Failed to load expenses: {e}"
            )

    def _add_action_buttons(self, row_idx, expense_id):
        """Adds edit and delete buttons to a table row."""
        # FIX: Changed to standard buttons, removed custom styles and fixed size
        edit_btn = QPushButton("Edit")
        edit_btn.clicked.connect(lambda: self.edit_expense(expense_id))

        delete_btn = QPushButton("Delete")
        delete_btn.clicked.connect(lambda: self.delete_expense(expense_id))

        actions_layout = QHBoxLayout()
        actions_layout.addWidget(edit_btn)
        actions_layout.addWidget(delete_btn)
        actions_layout.setContentsMargins(5, 0, 5, 0)
        actions_layout.setSpacing(5)

        container = QWidget()
        container.setLayout(actions_layout)
        self.table.setCellWidget(row_idx, 5, container)

    def add_expense(self):
        """Opens the dialog to add a new expense."""
        dialog = ExpenseDialog(self.db, self.user_data, parent=self)
        if dialog.exec():
            self.load_expenses()

    def edit_expense(self, expense_id):
        """Opens the dialog to edit an existing expense."""
        dialog = ExpenseDialog(
            self.db, self.user_data, expense_id=expense_id, parent=self
        )
        if dialog.exec():
            self.load_expenses()

    def delete_expense(self, expense_id):
        """Confirms and deletes an expense from the database."""
        reply = QMessageBox.question(
            self,
            "Confirm Delete",
            "Are you sure you want to delete this expense record?",
            QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No,
        )
        if reply == QMessageBox.StandardButton.Yes:
            try:
                # Get details for logging before deleting
                expense = self.db.cursor.execute(
                    "SELECT Category, Amount FROM Expenses WHERE ExpenseID=?",
                    (expense_id,),
                ).fetchone()

                self.db.cursor.execute(
                    "DELETE FROM Expenses WHERE ExpenseID = ?", (expense_id,)
                )
                self.db.conn.commit()

                # --- AUDIT TRAIL LOGGING ---
                details = f"Deleted Expense | ID: {expense_id}, Category: {expense['Category']}, Amount: {expense['Amount']:.2f}"
                self.db.log_activity(
                    self.user_data["Username"], "Deleted", "Expenses", details
                )

                QMessageBox.information(
                    self, "Success", "Expense deleted successfully."
                )
                self.load_expenses()
            except Exception as e:
                self.db.conn.rollback()
                QMessageBox.critical(
                    self, "Delete Failed", f"Could not delete expense: {e}"
                )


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
    # Pass dummy user_data for testing
    expenses_widget = ExpensesModule(
        db_connection, {"UserID": 1, "Username": "test_admin", "Role": "Admin"}
    )
    main_window.setCentralWidget(expenses_widget)
    main_window.setWindowTitle("Expenses Module Test")
    main_window.resize(1200, 700)
    main_window.show()

    sys.exit(app.exec())
