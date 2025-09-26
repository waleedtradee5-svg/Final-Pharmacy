# file: db_connector.py
import sqlite3
import hashlib
import os
from datetime import date


class Database:
    """
    Handles the core database connection, schema creation,
    and all data queries for the Pharmacy Management System.
    """

    def __init__(self, db_name="pharmacy_erp.sqlite"):
        self.db_name = db_name
        self.conn = sqlite3.connect(self.db_name)
        self.conn.row_factory = sqlite3.Row
        self.cursor = self.conn.cursor()
        self.cursor.execute("PRAGMA foreign_keys = ON;")
        self._create_all_tables()
        self._populate_initial_data()
        print("Database connection established and schema verified.")

    def _create_all_tables(self):
        """Creates all necessary tables and adds missing columns if needed."""
        try:
            # --- Tables creation ---
            self.cursor.execute(
                """
                CREATE TABLE IF NOT EXISTS Users (
                    UserID INTEGER PRIMARY KEY AUTOINCREMENT,
                    Username TEXT NOT NULL UNIQUE,
                    PasswordHash TEXT NOT NULL,
                    Role TEXT NOT NULL,
                    IsActive INTEGER NOT NULL DEFAULT 1
                );
            """
            )
            self.cursor.execute(
                """
                CREATE TABLE IF NOT EXISTS Suppliers (
                    SupplierID INTEGER PRIMARY KEY AUTOINCREMENT,
                    Name TEXT NOT NULL UNIQUE,
                    ContactPerson TEXT,
                    PhoneNumber TEXT,
                    Email TEXT,
                    Address TEXT
                );
            """
            )
            self.cursor.execute(
                """
                CREATE TABLE IF NOT EXISTS Customers (
                    CustomerID INTEGER PRIMARY KEY AUTOINCREMENT,
                    FullName TEXT NOT NULL,
                    PhoneNumber TEXT,
                    Email TEXT,
                    Address TEXT,
                    JoinDate DATE NOT NULL
                );
            """
            )
            self.cursor.execute(
                """
                CREATE TABLE IF NOT EXISTS Inventory (
                    MedicineID INTEGER PRIMARY KEY AUTOINCREMENT,
                    Name TEXT NOT NULL,
                    Description TEXT,
                    Category TEXT,
                    PurchasePrice REAL NOT NULL DEFAULT 0.0,
                    UnitPrice REAL NOT NULL,
                    QuantityInStock INTEGER NOT NULL DEFAULT 0,
                    ExpiryDate DATE NOT NULL,
                    SupplierID INTEGER,
                    FOREIGN KEY (SupplierID) REFERENCES Suppliers (SupplierID) ON DELETE SET NULL
                );
            """
            )
            self.cursor.execute(
                """
                CREATE TABLE IF NOT EXISTS Purchases (
                    PurchaseID INTEGER PRIMARY KEY AUTOINCREMENT,
                    SupplierID INTEGER NOT NULL,
                    OrderDate DATE NOT NULL,
                    DeliveryDate DATE,
                    TotalCost REAL NOT NULL,
                    Status TEXT NOT NULL,
                    FOREIGN KEY (SupplierID) REFERENCES Suppliers (SupplierID)
                );
            """
            )
            self.cursor.execute(
                """
                CREATE TABLE IF NOT EXISTS Sales (
                    SaleID INTEGER PRIMARY KEY AUTOINCREMENT,
                    CustomerName TEXT NOT NULL,
                    UserID INTEGER,
                    SaleDate TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP,
                    TotalAmount REAL NOT NULL,
                    FOREIGN KEY (UserID) REFERENCES Users (UserID) ON DELETE SET NULL
                );
            """
            )
            self.cursor.execute(
                """
                CREATE TABLE IF NOT EXISTS SaleItems (
                    SaleItemID INTEGER PRIMARY KEY AUTOINCREMENT,
                    SaleID INTEGER NOT NULL,
                    MedicineID INTEGER NOT NULL,
                    Quantity INTEGER NOT NULL,
                    PriceAtSale REAL NOT NULL,
                    FOREIGN KEY (SaleID) REFERENCES Sales (SaleID) ON DELETE CASCADE,
                    FOREIGN KEY (MedicineID) REFERENCES Inventory (MedicineID)
                );
            """
            )
            self.cursor.execute(
                """
                CREATE TABLE IF NOT EXISTS Expenses (
                    ExpenseID INTEGER PRIMARY KEY AUTOINCREMENT,
                    Category TEXT NOT NULL,
                    Amount REAL NOT NULL,
                    ExpenseDate DATE NOT NULL,
                    Description TEXT,
                    UserID INTEGER,
                    FOREIGN KEY (UserID) REFERENCES Users (UserID) ON DELETE SET NULL
                );
            """
            )
            self.cursor.execute(
                """
                CREATE TABLE IF NOT EXISTS SavedReports (
                    ReportID INTEGER PRIMARY KEY AUTOINCREMENT,
                    ReportType TEXT NOT NULL,
                    GenerationDate TEXT NOT NULL,
                    Parameters TEXT NOT NULL,
                    ReportData TEXT NOT NULL
                );
            """
            )
            self.cursor.execute(
                """
                CREATE TABLE IF NOT EXISTS Settings (
                    Key TEXT PRIMARY KEY,
                    Value TEXT
                );
            """
            )
            self.cursor.execute(
                """
                CREATE TABLE IF NOT EXISTS AuditTrail (
                    LogID INTEGER PRIMARY KEY AUTOINCREMENT,
                    Timestamp DATETIME DEFAULT CURRENT_TIMESTAMP,
                    Username TEXT NOT NULL,
                    Action TEXT NOT NULL,
                    Module TEXT NOT NULL,
                    Details TEXT
                );
            """
            )

            # --- Add missing columns in Sales ---
            self.cursor.execute("PRAGMA table_info(Sales);")
            sales_columns = [col["name"] for col in self.cursor.fetchall()]
            if "Status" not in sales_columns:
                self.cursor.execute(
                    "ALTER TABLE Sales ADD COLUMN Status TEXT DEFAULT 'Unpaid';"
                )
            if "PaymentMethod" not in sales_columns:
                self.cursor.execute("ALTER TABLE Sales ADD COLUMN PaymentMethod TEXT;")

            # --- Add missing columns in SaleItems ---
            self.cursor.execute("PRAGMA table_info(SaleItems);")
            saleitems_columns = [col["name"] for col in self.cursor.fetchall()]
            if "DiscountPercentage" not in saleitems_columns:
                self.cursor.execute(
                    "ALTER TABLE SaleItems ADD COLUMN DiscountPercentage REAL DEFAULT 0.0;"
                )
            if "TaxPercentage" not in saleitems_columns:
                self.cursor.execute(
                    "ALTER TABLE SaleItems ADD COLUMN TaxPercentage REAL DEFAULT 0.0;"
                )

            self.conn.commit()

        except sqlite3.Error as e:
            print(f"Database schema creation failed: {e}")
            self.conn.rollback()

    def _populate_initial_data(self):
        """Adds default data for users and settings if the tables are empty."""
        try:
            # Default admin
            self.cursor.execute("SELECT COUNT(*) FROM Users")
            if self.cursor.fetchone()[0] == 0:
                default_password_hash = hashlib.sha256("admin123".encode()).hexdigest()
                self.cursor.execute(
                    "INSERT INTO Users (Username, PasswordHash, Role) VALUES (?, ?, ?)",
                    ("admin", default_password_hash, "Admin"),
                )

            # Default settings
            self.cursor.execute("SELECT COUNT(*) FROM Settings")
            if self.cursor.fetchone()[0] == 0:
                default_settings = [
                    ("pharmacy_name", "My Pharmacy"),
                    ("pharmacy_address", "123 Main Street, City"),
                    ("pharmacy_contact", "0123-4567890"),
                    ("low_stock_threshold", "20"),
                    ("expiry_warning_days", "90"),
                ]
                self.cursor.executemany(
                    "INSERT INTO Settings (Key, Value) VALUES (?, ?)", default_settings
                )

            self.conn.commit()
        except sqlite3.Error as e:
            print(f"Error populating initial data: {e}")

    def log_activity(self, username, action, module, details=""):
        """Logs a user's action into the AuditTrail table."""
        try:
            self.cursor.execute(
                "INSERT INTO AuditTrail (Username, Action, Module, Details) VALUES (?, ?, ?, ?)",
                (username, action, module, details),
            )
            self.conn.commit()
        except Exception as e:
            print(f"Failed to log activity: {e}")

    def close(self):
        """Closes the database connection gracefully."""
        if self.conn:
            self.conn.close()
            print("Database connection closed.")


if __name__ == "__main__":
    db_file = "pharmacy_erp.sqlite"
    if not os.path.exists(db_file):
        print(f"Database file '{db_file}' not found. Creating a new one.")
    else:
        print(f"Database file '{db_file}' already exists. Verifying schema...")

    db = Database(db_name=db_file)
    db.close()
