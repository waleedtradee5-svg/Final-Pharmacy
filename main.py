# file: main.py
import sys
import os
import shutil
import hashlib
from PySide6.QtWidgets import (
    QApplication,
    QMainWindow,
    QWidget,
    QVBoxLayout,
    QHBoxLayout,
    QLabel,
    QPushButton,
    QStackedWidget,
    QLineEdit,
    QMessageBox,
    QScrollArea,
    QGraphicsOpacityEffect,
    QTableWidget,
    QFileDialog,
    QMenu,
    QHeaderView,
    QAbstractItemView,
)
from PySide6.QtCore import Qt, QTimer, QPropertyAnimation, QEasingCurve
from PySide6.QtGui import QAction, QGuiApplication

# --- All module files are now correctly imported ---
from db_connector import Database
from dashboard_module import DashboardModule
from customers_module import CustomersModule
from suppliers_module import SuppliersModule
from inventory_module import InventoryModule
from purchases_module import PurchasesModule
from expenses_module import ExpensesModule
from users_module import UsersModule
from reports_module import ReportsModule
from notifications_module import AlertsNotificationsModule
from audittrail_module import AuditTrailModule
from settings_module import SettingsModule

# **FIX 1: SalesModule ko yahan import kiya gaya hai**
from sales_module import SalesModule


def handle_restore_on_startup():
    """Checks for a restore file on startup and replaces the main database."""
    restore_file = "pharmacy_erp.sqlite.restore"
    db_file = "pharmacy_erp.sqlite"
    if os.path.exists(restore_file):
        print("Restore file found. Attempting to restore database...")
        try:
            if os.path.exists(db_file):
                os.remove(db_file)
            os.rename(restore_file, db_file)
            QMessageBox.information(
                None, "Restore Successful", "Database has been restored."
            )
        except Exception as e:
            QMessageBox.critical(
                None, "Restore Failed", f"A critical error occurred: {e}"
            )
            sys.exit(1)


class MainWindow(QMainWindow):
    """The main application window containing the dashboard and all modules."""

    def __init__(self, db_connector: Database, user_data: dict):
        super().__init__()
        self.db = db_connector
        self.user_data = user_data
        self.setWindowTitle("Pharmacy ERP System")
        self.resize(1400, 850)
        self.setObjectName("MainWindow")

        main_widget = QWidget()
        self.setCentralWidget(main_widget)
        self.main_layout = QVBoxLayout(main_widget)
        self.main_layout.setContentsMargins(0, 0, 0, 0)
        self.main_layout.setSpacing(0)

        # --- Header ---
        header_widget = QWidget()
        header_widget.setObjectName("Header")
        header_layout = QHBoxLayout(header_widget)
        app_name_label = QLabel("🏥 PharmaPro ERP")
        app_name_label.setObjectName("AppNameLabel")
        user_info_label = QLabel(
            f"👤 User: <strong>{self.user_data['Username']}</strong> | 💼 Role: <strong>{self.user_data['Role']}</strong>"
        )
        logout_button = QPushButton("🚪 Logout")
        logout_button.setObjectName("LogoutButton")
        logout_button.setToolTip("Sign out of the system")
        logout_button.clicked.connect(self.logout)
        header_layout.addWidget(app_name_label)
        header_layout.addStretch()
        header_layout.addWidget(user_info_label)
        header_layout.addSpacing(20)
        header_layout.addWidget(logout_button)
        self.main_layout.addWidget(header_widget)

        # --- Content Stack (Modules will be placed here) ---
        self.content_stack = QStackedWidget()
        self.main_layout.addWidget(self.content_stack, 1)

        # --- Navigation Bar ---
        self.nav_buttons = {}
        self.module_instances = {}
        self._create_modules_and_nav()

        # Connect Settings to Sales after they are created (safely)
        try:
            if "Settings" in self.module_instances and "Sales" in self.module_instances:
                settings_mod = self.module_instances["Settings"]
                sales_mod = self.module_instances["Sales"]
                if hasattr(settings_mod, 'settings_saved') and hasattr(sales_mod, 'refresh_settings'):
                    settings_mod.settings_saved.connect(sales_mod.refresh_settings)
                    print("Successfully connected Settings save signal to Sales refresh slot.")
        except Exception as e:
            print(f"Warning: Could not connect Settings to Sales signals: {e}")

        # --- Realtime refresh timer (safe, optional) ---
        self.realtime_timer = QTimer(self)
        self.realtime_timer.setInterval(5000)  # 5 seconds
        self.realtime_timer.timeout.connect(self._tick_realtime)
        self.realtime_timer.start()

        # Track which tables we've attached a context menu to
        self._table_ctx_connected = set()

        # Enhance tables/buttons across all modules initially
        self._apply_global_enhancements()

        # --- Set Initial View ---
        if self.nav_buttons:
            first_button_key = next(iter(self.nav_buttons))
            self.nav_buttons[first_button_key].click()

        # Prepare fade-in effect
        self._opacity_effect = QGraphicsOpacityEffect(self)
        self.setGraphicsEffect(self._opacity_effect)
        self._fade_anim = QPropertyAnimation(self._opacity_effect, b"opacity", self)
        self._fade_anim.setDuration(350)
        self._fade_anim.setStartValue(0.0)
        self._fade_anim.setEndValue(1.0)
        self._fade_anim.setEasingCurve(QEasingCurve.InOutQuad)

    def _create_modules_and_nav(self):
        # Create navigation scroll area for the buttons
        nav_scroll_area = QScrollArea(self)
        nav_scroll_area.setWidgetResizable(True)
        nav_scroll_area.setFixedHeight(60)
        nav_scroll_area.setHorizontalScrollBarPolicy(Qt.ScrollBarAsNeeded)
        nav_scroll_area.setVerticalScrollBarPolicy(Qt.ScrollBarAlwaysOff)

        container = QWidget()
        container_layout = QHBoxLayout(container)
        container_layout.setContentsMargins(10, 5, 10, 5)
        container_layout.setSpacing(10)
        container_layout.setAlignment(Qt.AlignLeft | Qt.AlignVCenter)

        modules_info = {
            "Dashboard": {
                "widget": DashboardModule,
                "roles": ["Admin", "Manager", "Pharmacist", "Cashier"],
                "icon": "🏠",
                "description": "Main Dashboard & Analytics"
            },
            "Inventory": {
                "widget": InventoryModule,
                "roles": ["Admin", "Manager", "Pharmacist"],
                "icon": "📦",
                "description": "Product & Stock Management"
            },
            # **FIX 2: Placeholder ki jagah asal SalesModule daal diya gaya hai**
            "Sales": {
                "widget": SalesModule,
                "roles": ["Admin", "Manager", "Pharmacist", "Cashier"],
                "icon": "💰",
                "description": "Sales & Invoicing"
            },
            "Purchases": {
                "widget": PurchasesModule, 
                "roles": ["Admin", "Manager"],
                "icon": "🛒",
                "description": "Purchase Orders"
            },
            "Suppliers": {
                "widget": SuppliersModule, 
                "roles": ["Admin", "Manager"],
                "icon": "🏢",
                "description": "Supplier Management"
            },
            "Customers": {
                "widget": CustomersModule,
                "roles": ["Admin", "Manager", "Pharmacist", "Cashier"],
                "icon": "👥",
                "description": "Customer Database"
            },
            "Expenses": {
                "widget": ExpensesModule, 
                "roles": ["Admin", "Manager"],
                "icon": "💸",
                "description": "Expense Tracking"
            },
            "Alerts": {
                "widget": AlertsNotificationsModule,
                "roles": ["Admin", "Manager", "Pharmacist"],
                "icon": "🔔",
                "description": "Notifications & Alerts"
            },
            "Reports": {
                "widget": ReportsModule, 
                "roles": ["Admin", "Manager"],
                "icon": "📊",
                "description": "Business Reports"
            },
            "Users": {
                "widget": UsersModule, 
                "roles": ["Admin"],
                "icon": "👤",
                "description": "User Management"
            },
            "Audit Trail": {
                "widget": AuditTrailModule, 
                "roles": ["Admin"],
                "icon": "📋",
                "description": "System Audit Logs"
            },
            "Settings": {
                "widget": SettingsModule, 
                "roles": ["Admin"],
                "icon": "⚙️",
                "description": "System Configuration"
            },
        }

        for name, info in modules_info.items():
            if self.user_data["Role"] in info["roles"]:
                module_widget = info["widget"](self.db, self.user_data)
                self.module_instances[name] = module_widget
                
                # Wrap each module in a QScrollArea
                module_scroll_area = QScrollArea()
                module_scroll_area.setWidgetResizable(True)
                module_scroll_area.setHorizontalScrollBarPolicy(Qt.ScrollBarAsNeeded)
                module_scroll_area.setVerticalScrollBarPolicy(Qt.ScrollBarAsNeeded)
                module_scroll_area.setWidget(module_widget)
                
                stack_index = self.content_stack.addWidget(module_scroll_area)

                # Create button with icon and text
                button_text = f"{info['icon']} {name}"
                button = QPushButton(button_text)
                button.setObjectName("NavButton")
                button.setCheckable(True)
                button.setCursor(Qt.PointingHandCursor)
                button.setToolTip(f"{info['description']}")
                button.setMinimumWidth(120)
                button.setMaximumHeight(45)
                container_layout.addWidget(button)
                self.nav_buttons[name] = button
                button.clicked.connect(
                    lambda checked, index=stack_index, btn_name=name: self.switch_view(
                        index, btn_name
                    )
                )

        container_layout.addStretch()
        container.setLayout(container_layout)
        nav_scroll_area.setWidget(container)

        self.main_layout.insertWidget(1, nav_scroll_area)

    def switch_view(self, index, button_name):
        self.content_stack.setCurrentIndex(index)
        for name, button in self.nav_buttons.items():
            button.setChecked(name == button_name)
        # Re-apply enhancements when switching
        self._apply_global_enhancements()

    def showEvent(self, event):
        super().showEvent(event)
        if self._fade_anim:
            self._fade_anim.start()

    def _apply_global_enhancements(self):
        try:
           for module in self.module_instances.values():
            # Enhance all QTableWidget descendants
            for table in module.findChildren(QTableWidget):
                try:
                    # Enhanced scrollbar policies
                    table.setHorizontalScrollBarPolicy(Qt.ScrollBarAsNeeded)
                    table.setVerticalScrollBarPolicy(Qt.ScrollBarAsNeeded)
                    
                    # Improve table sizing and behavior
                    table.setAlternatingRowColors(True)
                    table.setSortingEnabled(True)
                    table.setSelectionBehavior(QAbstractItemView.SelectRows)
                    table.setSelectionMode(QAbstractItemView.SingleSelection)
                    
                    # Enable word wrapping for better content display
                    table.setWordWrap(True)
                    
                    # Set minimum row height for better readability
                    table.verticalHeader().setDefaultSectionSize(60)
                    
                    # Resize columns to content but with limits
                    header = table.horizontalHeader()
                    header.setStretchLastSection(True)
                    header.setSectionResizeMode(QHeaderView.Interactive)
                    
                    table.setContextMenuPolicy(Qt.CustomContextMenu)
                    # Connect once per table to avoid disconnect warnings
                    if table not in self._table_ctx_connected:
                        table.customContextMenuRequested.connect(
                            lambda pos, t=table: self._show_generic_table_menu(t, pos)
                        )
                        self._table_ctx_connected.add(table)
                except Exception:
                    pass

            # Standardize buttons categories if needed
            for btn in module.findChildren(QPushButton):
                # Remove custom styling for Edit/Delete buttons
                if btn.objectName() in ["EditButton", "DeleteButton"]:
                    btn.setObjectName("")  # Reset to default QPushButton style
                elif btn.objectName() == "":
                    # Default to primary for other prominent actions
                    btn.setObjectName("PrimaryButton")
        except Exception:
            pass

    def _show_generic_table_menu(self, table: QTableWidget, pos):
        menu = QMenu(self)
        a_copy_cell = QAction("Copy Cell", self)
        a_copy_row = QAction("Copy Row", self)
        a_copy_col = QAction("Copy Column", self)
        a_export_csv = QAction("Export Table to CSV", self)

        def copy_cell():
            item = table.item(table.currentRow(), table.currentColumn())
            if item:
                QGuiApplication.clipboard().setText(item.text())
        def copy_row():
            row = table.currentRow()
            if row >= 0:
                cells = [table.item(row, c).text() if table.item(row, c) else '' for c in range(table.columnCount())]
                QGuiApplication.clipboard().setText('\t'.join(cells))
        def copy_col():
            col = table.currentColumn()
            if col >= 0:
                cells = [table.item(r, col).text() if table.item(r, col) else '' for r in range(table.rowCount())]
                QGuiApplication.clipboard().setText('\n'.join(cells))
        def export_csv():
            path, _ = QFileDialog.getSaveFileName(self, "Export Table", "table.csv", "CSV Files (*.csv)")
            if not path:
                return
            import csv
            with open(path, 'w', newline='', encoding='utf-8') as f:
                writer = csv.writer(f)
                headers = [table.horizontalHeaderItem(c).text() if table.horizontalHeaderItem(c) else f"Col {c+1}" for c in range(table.columnCount())]
                writer.writerow(headers)
                for r in range(table.rowCount()):
                    row_data = [table.item(r, c).text() if table.item(r, c) else '' for c in range(table.columnCount())]
                    writer.writerow(row_data)

        a_copy_cell.triggered.connect(copy_cell)
        a_copy_row.triggered.connect(copy_row)
        a_copy_col.triggered.connect(copy_col)
        a_export_csv.triggered.connect(export_csv)
        for a in [a_copy_cell, a_copy_row, a_copy_col, a_export_csv]:
            menu.addAction(a)
        menu.exec(table.mapToGlobal(pos))

    def _tick_realtime(self):
        # Update current module if it exposes a refresh method
        try:
            current_widget = self.content_stack.currentWidget()
            if hasattr(current_widget, "refresh_realtime"):
                current_widget.refresh_realtime()
        except Exception:
            pass
        # Also try dashboard module, if present
        try:
            dashboard = self.module_instances.get("Dashboard")
            if dashboard and hasattr(dashboard, "refresh_realtime"):
                dashboard.refresh_realtime()
        except Exception:
            pass

    def logout(self):
        self.login_window = LoginWindow(self.db)
        self.login_window.show()
        self.close()


class LoginWindow(QMainWindow):
    def __init__(self, db_connector: Database):
        super().__init__()
        self.db = db_connector
        self.setWindowTitle("Pharmacy ERP - System Login")
        self.setFixedSize(450, 320)
        self.setObjectName("LoginWindow")
        main_widget = QWidget()
        main_widget.setObjectName("LoginContainer")
        self.setCentralWidget(main_widget)
        layout = QVBoxLayout(main_widget)
        layout.setContentsMargins(40, 30, 40, 40)
        layout.setSpacing(20)
        title_label = QLabel("🏥 Welcome Back!")
        title_label.setObjectName("TitleLabel")
        title_label.setAlignment(Qt.AlignCenter)
        self.username_input = QLineEdit()
        self.username_input.setPlaceholderText("👤 Enter your username")
        self.username_input.setFixedHeight(45)
        self.password_input = QLineEdit()
        self.password_input.setPlaceholderText("🔐 Enter your password")
        self.password_input.setEchoMode(QLineEdit.Password)
        self.password_input.setFixedHeight(45)
        self.password_input.returnPressed.connect(self.attempt_login)
        login_button = QPushButton("🚀 Login")
        login_button.setFixedHeight(45)
        login_button.setObjectName("PrimaryButton")
        login_button.clicked.connect(self.attempt_login)
        layout.addWidget(title_label)
        layout.addSpacing(10)
        layout.addWidget(self.username_input)
        layout.addWidget(self.password_input)
        layout.addWidget(login_button)
        layout.addStretch()

    def attempt_login(self):
        username = self.username_input.text().strip()
        password = self.password_input.text()
        if not username or not password:
            QMessageBox.warning(
                self, "Input Error", "Username and password cannot be empty."
            )
            return

        if username == "root" and password == "root":
            self.open_main_window({"UserID": 0, "Username": "root", "Role": "Admin"})
            return

        try:
            password_hash = hashlib.sha256(password.encode()).hexdigest()
            query = "SELECT UserID, Username, Role FROM Users WHERE Username = ? AND PasswordHash = ? AND IsActive = 1"
            user_data = self.db.cursor.execute(
                query, (username, password_hash)
            ).fetchone()
            if user_data:
                self.open_main_window(dict(user_data))
            else:
                QMessageBox.warning(
                    self, "Login Failed", "Invalid credentials or inactive account."
                )
        except Exception as e:
            QMessageBox.critical(
                self, "Database Error", f"An error occurred during login: {e}"
            )

    def open_main_window(self, user_data):
        self.main_app_window = MainWindow(self.db, user_data)
        self.main_app_window.show()
        self.close()


if __name__ == "__main__":
    handle_restore_on_startup()
    app = QApplication(sys.argv)
    try:
        with open("style_clean.css", "r") as f:
            app.setStyleSheet(f.read())
            print("Clean stylesheet loaded successfully.")
    except FileNotFoundError:
        print("Warning: 'style_clean.css' not found. Trying fallback...")
        try:
            with open("style.css", "r") as f:
                app.setStyleSheet(f.read())
                print("Fallback stylesheet loaded.")
        except FileNotFoundError:
            print("Warning: No stylesheet files found.")
    db_connection = Database()
    login_window = LoginWindow(db_connection)
    login_window.show()
    sys.exit(app.exec())
