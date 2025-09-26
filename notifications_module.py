import sys
import os
from datetime import date, datetime, timedelta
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
)
from PySide6.QtCore import Qt
from PySide6.QtGui import QColor

# Assume db_connector.py exists and is correct
from db_connector import Database


class AlertsNotificationsModule(QWidget):
    """
    A self-contained module to display critical system alerts regarding
    inventory status. This is a view-only module.
    """

    def __init__(self, db_connector: Database, user_data: dict):
        super().__init__()
        self.db = db_connector
        self.user_data = user_data  # Kept for consistency with other modules

        main_layout = QVBoxLayout(self)
        main_layout.setContentsMargins(25, 25, 25, 25)
        main_layout.setSpacing(15)

        # --- Top Title and Refresh Button ---
        top_layout = QHBoxLayout()
        title_label = QLabel("Alerts & Notifications")
        title_label.setObjectName("TitleLabel")

        refresh_button = QPushButton("Refresh Alerts")
        refresh_button.clicked.connect(self.load_alerts)

        top_layout.addWidget(title_label)
        top_layout.addStretch()
        top_layout.addWidget(refresh_button)
        main_layout.addLayout(top_layout)

        # --- Low Stock Alerts Section ---
        self.low_stock_title = QLabel("Low Stock Items")
        self.low_stock_title.setStyleSheet(
            "font-size: 16px; font-weight: bold; margin-top: 10px;"
        )
        self.low_stock_table = QTableWidget()
        self.setup_table(
            self.low_stock_table, ["ID", "Name", "Category", "Stock Remaining"]
        )
        # Custom resize for last column
        self.low_stock_table.horizontalHeader().setSectionResizeMode(
            3, QHeaderView.ResizeToContents
        )

        main_layout.addWidget(self.low_stock_title)
        main_layout.addWidget(self.low_stock_table)

        # --- Expiry Date Warnings Section ---
        self.expiry_title = QLabel("Expiry Date Warnings")
        self.expiry_title.setStyleSheet(
            "font-size: 16px; font-weight: bold; margin-top: 10px;"
        )
        self.expiry_table = QTableWidget()
        self.setup_table(
            self.expiry_table, ["ID", "Name", "Category", "Expiry Date", "Days Left"]
        )
        # Custom resize for last column
        self.expiry_table.horizontalHeader().setSectionResizeMode(
            4, QHeaderView.ResizeToContents
        )

        main_layout.addWidget(self.expiry_title)
        main_layout.addWidget(self.expiry_table)

        self.load_alerts()

    def setup_table(self, table: QTableWidget, headers: list):
        """A helper function to apply common styling to the tables."""
        table.setColumnCount(len(headers))
        table.setHorizontalHeaderLabels(headers)
        table.setEditTriggers(QTableWidget.NoEditTriggers)
        table.setSelectionBehavior(QTableWidget.SelectRows)
        table.verticalHeader().setVisible(False)
        table.verticalHeader().setDefaultSectionSize(40)
        table.setAlternatingRowColors(True)

        header = table.horizontalHeader()
        header.setSectionResizeMode(1, QHeaderView.Stretch)  # Stretch Name column
        header.setSectionResizeMode(2, QHeaderView.Stretch)  # Stretch Category column
        header.setSectionResizeMode(0, QHeaderView.ResizeToContents)  # ID to contents

    def load_alerts(self):
        """Fetches and displays all relevant alerts from the database."""
        try:
            settings_raw = self.db.cursor.execute(
                "SELECT Key, Value FROM Settings"
            ).fetchall()
            settings = {row["Key"]: row["Value"] for row in settings_raw}

            low_stock_threshold = int(settings.get("low_stock_threshold", 20))
            expiry_warning_days = int(settings.get("expiry_warning_days", 90))

            self.low_stock_title.setText(
                f"Low Stock Items (Less than or equal to {low_stock_threshold} units)"
            )
            self.expiry_title.setText(
                f"Expiry Date Warnings (Expiring within {expiry_warning_days} days)"
            )

            self._load_low_stock_alerts(low_stock_threshold)
            self._load_expiry_warnings(expiry_warning_days)
        except Exception as e:
            QMessageBox.critical(self, "Database Error", f"Failed to load alerts: {e}")

    def _load_low_stock_alerts(self, threshold):
        """Populates the table with items that are below the stock threshold."""
        query = "SELECT MedicineID, Name, Category, QuantityInStock FROM Inventory WHERE QuantityInStock <= ? ORDER BY QuantityInStock ASC"
        items = self.db.cursor.execute(query, (threshold,)).fetchall()
        self.low_stock_table.setRowCount(0)

        # FIX: Added tiered conditional formatting
        critical_threshold = max(
            1, threshold // 4
        )  # Critical is 25% of the warning level
        warning_color = QColor("#FFF7ED")  # Light Orange
        critical_color = QColor("#FFCCBC")  # Deeper Orange/Red

        for row_num, item in enumerate(items):
            self.low_stock_table.insertRow(row_num)

            stock_value = item["QuantityInStock"]
            # Choose color based on severity
            color = (
                critical_color if stock_value <= critical_threshold else warning_color
            )

            id_item = QTableWidgetItem(str(item["MedicineID"]))
            name_item = QTableWidgetItem(item["Name"])
            category_item = QTableWidgetItem(item["Category"])
            stock_item = QTableWidgetItem(str(stock_value))
            stock_item.setTextAlignment(Qt.AlignCenter)

            for col_item in [id_item, name_item, category_item, stock_item]:
                col_item.setBackground(color)

            self.low_stock_table.setItem(row_num, 0, id_item)
            self.low_stock_table.setItem(row_num, 1, name_item)
            self.low_stock_table.setItem(row_num, 2, category_item)
            self.low_stock_table.setItem(row_num, 3, stock_item)

    def _load_expiry_warnings(self, warning_days):
        """Populates the table with items that are nearing their expiry date."""
        today = date.today()
        warning_date = today + timedelta(days=warning_days)
        query = "SELECT MedicineID, Name, Category, ExpiryDate FROM Inventory WHERE ExpiryDate BETWEEN ? AND ? ORDER BY ExpiryDate ASC"
        items = self.db.cursor.execute(
            query, (today.isoformat(), warning_date.isoformat())
        ).fetchall()
        self.expiry_table.setRowCount(0)

        # FIX: Added tiered conditional formatting
        critical_days = max(
            7, warning_days // 4
        )  # Critical is 1 week or 25% of warning period
        warning_color = QColor("#FFEBEE")  # Light Red
        critical_color = QColor("#FFCDD2")  # Deeper Red

        for row_num, item in enumerate(items):
            self.expiry_table.insertRow(row_num)
            expiry_date_obj = datetime.strptime(item["ExpiryDate"], "%Y-%m-%d").date()
            days_left = (expiry_date_obj - today).days

            # Choose color based on severity
            color = critical_color if days_left <= critical_days else warning_color

            id_item = QTableWidgetItem(str(item["MedicineID"]))
            name_item = QTableWidgetItem(item["Name"])
            category_item = QTableWidgetItem(item["Category"])
            expiry_date_item = QTableWidgetItem(item["ExpiryDate"])
            days_left_item = QTableWidgetItem(str(days_left))
            days_left_item.setTextAlignment(Qt.AlignCenter)

            for col_item in [
                id_item,
                name_item,
                category_item,
                expiry_date_item,
                days_left_item,
            ]:
                col_item.setBackground(color)

            self.expiry_table.setItem(row_num, 0, id_item)
            self.expiry_table.setItem(row_num, 1, name_item)
            self.expiry_table.setItem(row_num, 2, category_item)
            self.expiry_table.setItem(row_num, 3, expiry_date_item)
            self.expiry_table.setItem(row_num, 4, days_left_item)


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
    notifications_widget = AlertsNotificationsModule(
        db_connection, {"Username": "test_admin", "Role": "Admin"}
    )
    main_window.setCentralWidget(notifications_widget)
    main_window.setWindowTitle("Alerts & Notifications Module Test")
    main_window.resize(1200, 700)
    main_window.show()

    sys.exit(app.exec())
