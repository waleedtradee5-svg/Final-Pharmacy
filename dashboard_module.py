# file: dashboard_module.py
import sys
from datetime import datetime
from PySide6.QtWidgets import (
    QApplication,
    QMainWindow,
    QWidget,
    QVBoxLayout,
    QHBoxLayout,
    QLabel,
    QGridLayout,
    QDateEdit,
    QPushButton,
    QScrollArea,
)
from PySide6.QtCore import Qt, QTimer, QDate

from db_connector import Database


class KPICardWidget(QWidget):
    """A premium styled card for KPI display with emoji icon."""

    def __init__(self, icon: str, title: str):
        super().__init__()
        self.setObjectName("KPICard")

        layout = QVBoxLayout(self)
        layout.setContentsMargins(16, 16, 16, 16)
        layout.setSpacing(8)
        layout.setAlignment(Qt.AlignCenter)

        self.icon_label = QLabel(icon)
        self.icon_label.setAlignment(Qt.AlignHCenter)
        self.icon_label.setStyleSheet("font-size: 28px;")

        self.value_label = QLabel("0")
        self.value_label.setObjectName("KpiValue")
        self.value_label.setAlignment(Qt.AlignHCenter)

        self.title_label = QLabel(title)
        self.title_label.setObjectName("KpiTitle")
        self.title_label.setAlignment(Qt.AlignHCenter)

        layout.addWidget(self.icon_label)
        layout.addWidget(self.value_label)
        layout.addWidget(self.title_label)

        self.setStyleSheet(
            """
            QWidget#KPICard {
                background-color: #ffffff;
                border-radius: 14px;
                border: 1px solid #d0d0d0;
            }
            QLabel#KpiValue {
                font-size: 20px;
                font-weight: 700;
                color: #1a237e;
            }
            QLabel#KpiTitle {
                font-size: 12px;
                font-weight: 600;
                color: #424242;
            }
            """
        )

    def set_value(self, value_text):
        self.value_label.setText(str(value_text))


class DashboardModule(QWidget):
    """Main dashboard view with 15 KPIs, auto-refresh, and digital clock."""

    def __init__(self, db_connector: Database, user_data: dict):
        super().__init__()
        self.db = db_connector

        main_layout = QVBoxLayout(self)
        main_layout.setContentsMargins(20, 20, 20, 20)
        main_layout.setSpacing(12)

        # --- Title ---
        title = QLabel("📊 Pharmacy Overview Dashboard")
        title.setAlignment(Qt.AlignCenter)
        title.setStyleSheet(
            "font-size: 24px; font-weight: 800; color: #0d47a1; margin-bottom: 8px;"
        )
        main_layout.addWidget(title)

        # --- Top Bar (Date Pickers + Refresh + Clock) ---
        top_layout = QHBoxLayout()
        top_layout.setSpacing(10)

        self.start_date = QDateEdit()
        self.start_date.setCalendarPopup(True)
        self.start_date.setDate(QDate.currentDate().addDays(-7))

        self.end_date = QDateEdit()
        self.end_date.setCalendarPopup(True)
        self.end_date.setDate(QDate.currentDate())

        self.refresh_btn = QPushButton("🔄 Refresh")
        self.refresh_btn.setStyleSheet(
            """
            QPushButton {
                background-color: #1565c0;
                color: white;
                font-weight: 600;
                border-radius: 8px;
                padding: 6px 14px;
            }
            QPushButton:hover {
                background-color: #0d47a1;
            }
            """
        )
        self.refresh_btn.clicked.connect(self.refresh_kpis)

        # --- Digital Clock ---
        self.clock_label = QLabel()
        self.clock_label.setAlignment(Qt.AlignCenter)
        self.clock_label.setStyleSheet(
            """
            QLabel {
                background-color: #0d47a1;
                color: white;
                font-size: 18px;
                font-weight: bold;
                border-radius: 12px;
                padding: 6px 16px;
            }
            """
        )
        clock_timer = QTimer(self)
        clock_timer.timeout.connect(self.update_clock)
        clock_timer.start(1000)
        self.update_clock()

        top_layout.addWidget(QLabel("From:"))
        top_layout.addWidget(self.start_date)
        top_layout.addWidget(QLabel("To:"))
        top_layout.addWidget(self.end_date)
        top_layout.addWidget(self.refresh_btn)
        top_layout.addStretch()
        top_layout.addWidget(self.clock_label)

        main_layout.addLayout(top_layout)

        # --- Scrollable KPI Grid ---
        scroll = QScrollArea()
        scroll.setWidgetResizable(True)
        scroll.setStyleSheet("border: none;")

        container = QWidget()
        self.grid_layout = QGridLayout(container)
        self.grid_layout.setSpacing(20)

        scroll.setWidget(container)
        main_layout.addWidget(scroll)

        # --- Define 15 KPIs ---
        self.kpis = {
            "sales_total": KPICardWidget("💰", "Total Sales"),
            "profit_total": KPICardWidget("📈", "Total Profit"),
            "expenses_total": KPICardWidget("💸", "Total Expenses"),
            "net_profit": KPICardWidget("📊", "Net Profit"),
            "sales_count": KPICardWidget("🧾", "Total Invoices"),
            "low_stock": KPICardWidget("⚠️", "Low Stock Items"),
            "expiring_soon": KPICardWidget("⏳", "Expiring Soon"),
            "total_medicines": KPICardWidget("💊", "Total Medicines"),
            "total_customers": KPICardWidget("👥", "Total Customers"),
            "total_suppliers": KPICardWidget("🏢", "Total Suppliers"),
            "pending_purchases": KPICardWidget("📦", "Pending Purchases"),
            "audit_logs": KPICardWidget("📝", "System Logs"),
            # --- New KPIs ---
            "purchase_cost": KPICardWidget("🛒", "Total Purchase Cost"),
            "active_users": KPICardWidget("👤", "Active Users"),
            "top_medicine": KPICardWidget("⭐", "Top Selling Medicine"),
        }

        # Place KPIs in grid (5 columns)
        positions = [(i // 5, i % 5) for i in range(len(self.kpis))]
        for pos, key in zip(positions, self.kpis.keys()):
            self.grid_layout.addWidget(self.kpis[key], *pos)

        # First refresh
        self.refresh_kpis()

        # Auto refresh every 30s
        self.timer = QTimer(self)
        self.timer.timeout.connect(self.refresh_kpis)
        self.timer.start(30 * 1000)

    def update_clock(self):
        now = datetime.now().strftime("%H:%M:%S")
        self.clock_label.setText(now)

    def refresh_realtime(self):
        # Called by MainWindow timer; offline-safe
        self.refresh_kpis()

    def refresh_kpis(self):
        """Fetch KPI data from DB and update values."""
        try:
            c = self.db.cursor
            start = self.start_date.date().toString("yyyy-MM-dd")
            end = self.end_date.date().toString("yyyy-MM-dd")

            # --- Main KPIs ---
            sales_total = (
                c.execute(
                    "SELECT SUM(TotalAmount) FROM Sales WHERE SaleDate BETWEEN ? AND ?",
                    (start, end),
                ).fetchone()[0]
                or 0
            )
            self.kpis["sales_total"].set_value(f"{sales_total:.2f} PKR")

            profit_total = (
                c.execute(
                    "SELECT SUM((si.PriceAtSale - i.PurchasePrice) * si.Quantity) "
                    "FROM SaleItems si "
                    "JOIN Inventory i ON si.MedicineID = i.MedicineID "
                    "JOIN Sales s ON si.SaleID = s.SaleID "
                    "WHERE s.SaleDate BETWEEN ? AND ?",
                    (start, end),
                ).fetchone()[0]
                or 0
            )
            self.kpis["profit_total"].set_value(f"{profit_total:.2f} PKR")

            expenses_total = (
                c.execute(
                    "SELECT SUM(Amount) FROM Expenses WHERE ExpenseDate BETWEEN ? AND ?",
                    (start, end),
                ).fetchone()[0]
                or 0
            )
            self.kpis["expenses_total"].set_value(f"{expenses_total:.2f} PKR")

            net_profit = profit_total - expenses_total
            self.kpis["net_profit"].set_value(f"{net_profit:.2f} PKR")

            sales_count = (
                c.execute(
                    "SELECT COUNT(*) FROM Sales WHERE SaleDate BETWEEN ? AND ?",
                    (start, end),
                ).fetchone()[0]
                or 0
            )
            self.kpis["sales_count"].set_value(sales_count)

            low_stock = (
                c.execute(
                    "SELECT COUNT(*) FROM Inventory WHERE QuantityInStock < "
                    "(SELECT Value FROM Settings WHERE Key = 'low_stock_threshold')"
                ).fetchone()[0]
                or 0
            )
            self.kpis["low_stock"].set_value(low_stock)

            expiring_soon = (
                c.execute(
                    "SELECT COUNT(*) FROM Inventory WHERE ExpiryDate <= date('now', '+' || "
                    "(SELECT Value FROM Settings WHERE Key='expiry_warning_days') || ' day')"
                ).fetchone()[0]
                or 0
            )
            self.kpis["expiring_soon"].set_value(expiring_soon)

            total_meds = c.execute("SELECT COUNT(*) FROM Inventory").fetchone()[0] or 0
            self.kpis["total_medicines"].set_value(total_meds)

            total_customers = (
                c.execute("SELECT COUNT(*) FROM Customers").fetchone()[0] or 0
            )
            self.kpis["total_customers"].set_value(total_customers)

            total_suppliers = (
                c.execute("SELECT COUNT(*) FROM Suppliers").fetchone()[0] or 0
            )
            self.kpis["total_suppliers"].set_value(total_suppliers)

            pending_purchases = (
                c.execute(
                    "SELECT COUNT(*) FROM Purchases WHERE Status='Pending'"
                ).fetchone()[0]
                or 0
            )
            self.kpis["pending_purchases"].set_value(pending_purchases)

            audit_logs = (
                c.execute(
                    "SELECT COUNT(*) FROM AuditTrail WHERE DATE(Timestamp) BETWEEN ? AND ?",
                    (start, end),
                ).fetchone()[0]
                or 0
            )
            self.kpis["audit_logs"].set_value(audit_logs)

            # --- New KPIs ---
            purchase_cost = (
                c.execute(
                    "SELECT SUM(TotalCost) FROM Purchases WHERE OrderDate BETWEEN ? AND ?",
                    (start, end),
                ).fetchone()[0]
                or 0
            )
            self.kpis["purchase_cost"].set_value(f"{purchase_cost:.2f} PKR")

            active_users = (
                c.execute("SELECT COUNT(*) FROM Users WHERE IsActive=1").fetchone()[0]
                or 0
            )
            self.kpis["active_users"].set_value(active_users)

            top_medicine = c.execute(
                "SELECT i.Name FROM SaleItems si "
                "JOIN Inventory i ON si.MedicineID=i.MedicineID "
                "JOIN Sales s ON si.SaleID=s.SaleID "
                "WHERE s.SaleDate BETWEEN ? AND ? "
                "GROUP BY si.MedicineID "
                "ORDER BY SUM(si.Quantity) DESC LIMIT 1",
                (start, end),
            ).fetchone()
            self.kpis["top_medicine"].set_value(
                top_medicine[0] if top_medicine else "N/A"
            )

        except Exception as e:
            print(f"Error refreshing KPIs: {e}")


if __name__ == "__main__":
    app = QApplication(sys.argv)
    db_connection = Database()
    main_window = QMainWindow()
    dashboard_widget = DashboardModule(
        db_connection, {"Username": "admin", "Role": "Admin"}
    )
    main_window.setCentralWidget(dashboard_widget)
    main_window.setWindowTitle("Dashboard Module Test")
    main_window.resize(1300, 750)
    main_window.show()
    sys.exit(app.exec())
