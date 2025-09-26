import sys
import os
import csv
import json
from datetime import datetime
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
    QFormLayout,
    QComboBox,
    QDateEdit,
    QGroupBox,
    QFileDialog,
    QMenu,
)
from PySide6.QtCore import Qt, QDate
from PySide6.QtPrintSupport import QPrintDialog, QPrinter
from PySide6.QtGui import QTextDocument, QAction

from db_connector import Database


class ReportsModule(QWidget):
    """A module for generating, saving, viewing, and printing reports."""

    def __init__(self, db_connector: Database, user_data: dict):
        super().__init__()
        self.db = db_connector
        self.user_data = user_data
        self.current_report_data = []
        self.current_report_headers = []
        self.selected_saved_report_id = None

        main_layout = QVBoxLayout(self)
        main_layout.setContentsMargins(25, 25, 25, 25)
        main_layout.setSpacing(15)

        title_label = QLabel("Reporting & Analytics")
        title_label.setObjectName("TitleLabel")
        main_layout.addWidget(title_label)

        # --- Top Section with Two Panels ---
        top_section_layout = QHBoxLayout()

        # --- Left Panel: Generate New Report ---
        generator_group = QGroupBox("Generate & Save New Report")
        gen_layout = QFormLayout(generator_group)
        self.report_type_combo = QComboBox()
        self.report_type_combo.addItems(
            [
                "Sales Report",
                "Purchases Report",
                "Inventory Stock Report",
                "Expenses Report",
            ]
        )
        self.start_date_edit = QDateEdit(
            QDate.currentDate().addMonths(-1), calendarPopup=True
        )
        self.end_date_edit = QDateEdit(QDate.currentDate(), calendarPopup=True)

        generate_btn = QPushButton("Generate & Save Report")
        generate_btn.setToolTip("Generate a new report based on selected criteria")
        generate_btn.clicked.connect(self.generate_and_save_report)

        gen_layout.addRow("Report Type:", self.report_type_combo)
        gen_layout.addRow("Start Date:", self.start_date_edit)
        gen_layout.addRow("End Date:", self.end_date_edit)
        gen_layout.addRow(generate_btn)
        top_section_layout.addWidget(generator_group, 1)

        # --- Right Panel: View Saved Reports ---
        saved_group = QGroupBox("Saved Reports")
        saved_layout = QVBoxLayout(saved_group)
        self.saved_reports_table = QTableWidget()
        self.saved_reports_table.setColumnCount(3)
        self.saved_reports_table.setHorizontalHeaderLabels(
            ["ID", "Type", "Generated On"]
        )
        self.saved_reports_table.setSelectionBehavior(QTableWidget.SelectRows)
        self.saved_reports_table.setEditTriggers(QTableWidget.NoEditTriggers)
        self.saved_reports_table.horizontalHeader().setSectionResizeMode(
            QHeaderView.Stretch
        )
        self.saved_reports_table.setContextMenuPolicy(Qt.CustomContextMenu)
        self.saved_reports_table.customContextMenuRequested.connect(
            self._show_saved_reports_menu
        )
        self.saved_reports_table.selectionModel().selectionChanged.connect(
            self._on_saved_report_selected
        )
        saved_layout.addWidget(self.saved_reports_table)
        top_section_layout.addWidget(saved_group, 2)

        main_layout.addLayout(top_section_layout)

        # --- Bottom Panel: Report Display Area ---
        display_group = QGroupBox("Report Details")
        display_layout = QVBoxLayout(display_group)

        actions_layout = QHBoxLayout()
        self.report_title_label = QLabel(
            "Select a saved report to view or generate a new one."
        )

        self.print_btn = QPushButton("Print")
        self.print_btn.setToolTip("Print the current report")

        self.export_btn = QPushButton("Export to CSV")
        self.export_btn.setToolTip("Export report data to CSV file")

        self.delete_btn = QPushButton("Delete Report")
        self.delete_btn.setToolTip("Delete the selected saved report")

        self.print_btn.clicked.connect(self._print_report)
        self.export_btn.clicked.connect(self.export_to_csv)
        self.delete_btn.clicked.connect(self._delete_report)

        actions_layout.addWidget(self.report_title_label)
        actions_layout.addStretch()
        actions_layout.addWidget(self.print_btn)
        actions_layout.addWidget(self.export_btn)
        actions_layout.addWidget(self.delete_btn)

        self.table = QTableWidget()
        self.table.setEditTriggers(QTableWidget.NoEditTriggers)
        self.table.verticalHeader().setVisible(False)
        self.table.setAlternatingRowColors(True)
        self.table.verticalHeader().setDefaultSectionSize(40)

        display_layout.addLayout(actions_layout)
        display_layout.addWidget(self.table)
        main_layout.addWidget(display_group, 1)

        self._set_action_buttons_enabled(False)
        self._load_saved_reports_list()

    def _show_saved_reports_menu(self, pos):
        if not self.saved_reports_table.indexAt(pos).isValid():
            return

        menu = QMenu(self)
        a_view = QAction("View", self)
        a_print = QAction("Print", self)
        a_export = QAction("Export CSV", self)
        a_delete = QAction("Delete", self)
        a_view.triggered.connect(self._view_selected)
        a_print.triggered.connect(self._print_report)
        a_export.triggered.connect(self.export_to_csv)
        a_delete.triggered.connect(self._delete_report)
        for a in [a_view, a_print, a_export, a_delete]:
            menu.addAction(a)
        menu.exec(self.saved_reports_table.mapToGlobal(pos))

    def _view_selected(self):
        self._on_saved_report_selected()

    def _set_action_buttons_enabled(self, enabled):
        self.print_btn.setEnabled(enabled)
        self.export_btn.setEnabled(enabled)
        self.delete_btn.setEnabled(enabled)

    def generate_and_save_report(self):
        report_type = self.report_type_combo.currentText()
        start_date = self.start_date_edit.date().toString("yyyy-MM-dd")
        end_date = self.end_date_edit.date().toString("yyyy-MM-dd")

        if start_date > end_date:
            QMessageBox.warning(
                self, "Date Error", "Start date cannot be after the end date."
            )
            return

        headers, data = [], []
        try:
            if report_type == "Sales Report":
                headers, data = self._generate_sales_report(start_date, end_date)
            elif report_type == "Purchases Report":
                headers, data = self._generate_purchases_report(start_date, end_date)
            elif report_type == "Inventory Stock Report":
                headers, data = self._generate_inventory_report()
            elif report_type == "Expenses Report":
                headers, data = self._generate_expenses_report(start_date, end_date)

            if not data:
                QMessageBox.information(
                    self, "No Data", "No data found for the selected criteria."
                )
                return

            params = json.dumps({"start_date": start_date, "end_date": end_date})
            report_data_json = json.dumps(data)
            generation_date = datetime.now().strftime("%Y-%m-%d %H:%M:%S")

            cursor = self.db.cursor.execute(
                "INSERT INTO SavedReports (ReportType, GenerationDate, Parameters, ReportData) VALUES (?, ?, ?, ?)",
                (report_type, generation_date, params, report_data_json),
            )
            self.db.conn.commit()

            new_report_id = cursor.lastrowid

            QMessageBox.information(
                self, "Success", f"'{report_type}' has been generated and saved."
            )
            self._load_saved_reports_list()

            for row in range(self.saved_reports_table.rowCount()):
                if int(self.saved_reports_table.item(row, 0).text()) == new_report_id:
                    self.saved_reports_table.selectRow(row)
                    break

        except Exception as e:
            QMessageBox.critical(self, "Generation Failed", f"An error occurred: {e}")

    def _load_saved_reports_list(self):
        try:
            reports = self.db.cursor.execute(
                "SELECT ReportID, ReportType, GenerationDate FROM SavedReports ORDER BY GenerationDate DESC"
            ).fetchall()
            self.saved_reports_table.setRowCount(0)
            for row_idx, report in enumerate(reports):
                self.saved_reports_table.insertRow(row_idx)
                self.saved_reports_table.setItem(
                    row_idx, 0, QTableWidgetItem(str(report["ReportID"]))
                )
                self.saved_reports_table.setItem(
                    row_idx, 1, QTableWidgetItem(report["ReportType"])
                )
                self.saved_reports_table.setItem(
                    row_idx, 2, QTableWidgetItem(report["GenerationDate"])
                )
        except Exception as e:
            QMessageBox.critical(self, "Error", f"Could not load saved reports: {e}")

    def _on_saved_report_selected(self):
        selected_rows = self.saved_reports_table.selectionModel().selectedRows()
        if not selected_rows:
            self._set_action_buttons_enabled(False)
            self.selected_saved_report_id = None
            return

        selected_row = selected_rows[0].row()
        report_id = int(self.saved_reports_table.item(selected_row, 0).text())
        self.selected_saved_report_id = report_id

        try:
            report = self.db.cursor.execute(
                "SELECT ReportType, ReportData FROM SavedReports WHERE ReportID = ?",
                (report_id,),
            ).fetchone()
            if report:
                headers = self._get_headers_for_type(report["ReportType"])
                data = json.loads(report["ReportData"])
                self._display_report(report["ReportType"], headers, data)
                self._set_action_buttons_enabled(True)
        except Exception as e:
            QMessageBox.critical(self, "Error", f"Could not load report data: {e}")
            self._set_action_buttons_enabled(False)

    def _display_report(self, report_type, headers, data):
        self.current_report_headers = headers
        self.current_report_data = data
        self.report_title_label.setText(f"Displaying: {report_type} ({len(data)} rows)")

        self.table.setRowCount(0)
        self.table.setColumnCount(len(headers))
        self.table.setHorizontalHeaderLabels(headers)

        # FIX: Iterate through headers to ensure correct column order
        for row_idx, row_data in enumerate(data):
            self.table.insertRow(row_idx)
            for col_idx, header in enumerate(headers):
                value = row_data.get(header, "")
                self.table.setItem(row_idx, col_idx, QTableWidgetItem(str(value)))

        for i in range(len(headers)):
            self.table.horizontalHeader().setSectionResizeMode(i, QHeaderView.Stretch)
        if len(headers) > 0:
            self.table.horizontalHeader().setSectionResizeMode(
                0, QHeaderView.ResizeToContents
            )

    def _print_report(self):
        if not self.current_report_data:
            QMessageBox.warning(self, "No Data", "There is no report data to print.")
            return

        printer = QPrinter(QPrinter.PrinterMode.HighResolution)
        dialog = QPrintDialog(printer, self)

        if dialog.exec() == QPrintDialog.DialogCode.Accepted:
            document = QTextDocument()
            html = f"<h1>{self.report_title_label.text()}</h1>"
            html += "<table border='1' cellspacing='0' cellpadding='5' width='100%' style='border-collapse: collapse;'>"
            html += "<thead style='background-color: #f2f2f2;'><tr>"
            for header in self.current_report_headers:
                html += f"<th>{header}</th>"
            html += "</tr></thead>"
            html += "<tbody>"
            for row in self.current_report_data:
                html += "<tr>"
                for header in self.current_report_headers:
                    html += f"<td style='padding: 4px;'>{row.get(header, '')}</td>"
                html += "</tr>"
            html += "</tbody></table>"
            document.setHtml(html)
            document.print_(printer)

    def _delete_report(self):
        if not self.selected_saved_report_id:
            QMessageBox.warning(
                self,
                "Selection Error",
                "Please select a saved report from the list to delete.",
            )
            return

        reply = QMessageBox.question(
            self,
            "Confirm Delete",
            f"Are you sure you want to permanently delete report #{self.selected_saved_report_id}?",
            QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No,
        )
        if reply == QMessageBox.StandardButton.Yes:
            try:
                self.db.cursor.execute(
                    "DELETE FROM SavedReports WHERE ReportID = ?",
                    (self.selected_saved_report_id,),
                )
                self.db.conn.commit()
                QMessageBox.information(self, "Success", "Report deleted successfully.")
                self._load_saved_reports_list()
                self.table.setRowCount(0)
                self.report_title_label.setText(
                    "Select a saved report to view or generate a new one."
                )
                self._set_action_buttons_enabled(False)
            except Exception as e:
                QMessageBox.critical(
                    self, "Delete Failed", f"Could not delete report: {e}"
                )

    def export_to_csv(self):
        if not self.current_report_data:
            QMessageBox.warning(self, "No Data", "There is no report data to export.")
            return

        report_type = (
            self.report_title_label.text()
            .split(":")[1]
            .split("(")[0]
            .strip()
            .replace(" ", "_")
        )
        default_filename = f"{report_type}_{datetime.now().strftime('%Y%m%d')}.csv"
        path, _ = QFileDialog.getSaveFileName(
            self, "Save Report", default_filename, "CSV Files (*.csv)"
        )

        if path:
            try:
                with open(path, "w", newline="", encoding="utf-8") as csvfile:
                    # FIX: Use self.current_report_headers for fieldnames to ensure order
                    writer = csv.DictWriter(
                        csvfile, fieldnames=self.current_report_headers
                    )
                    writer.writeheader()
                    writer.writerows(self.current_report_data)
                QMessageBox.information(
                    self, "Success", f"Report successfully exported to:\n{path}"
                )
            except Exception as e:
                QMessageBox.critical(self, "Export Failed", f"An error occurred: {e}")

    def _generate_sales_report(self, start_date, end_date):
        headers = self._get_headers_for_type("Sales Report")
        # FIX: Corrected ambiguous JOIN condition in SQL query
        query = "SELECT s.SaleID, c.FullName as Customer, s.SaleDate, s.TotalAmount, s.PaymentMethod FROM Sales s LEFT JOIN Customers c ON s.CustomerID = c.CustomerID WHERE DATE(s.SaleDate) BETWEEN ? AND ? ORDER BY s.SaleDate DESC"
        data = [
            dict(row)
            for row in self.db.cursor.execute(query, (start_date, end_date)).fetchall()
        ]
        return headers, data

    def _generate_purchases_report(self, start_date, end_date):
        headers = self._get_headers_for_type("Purchases Report")
        query = "SELECT p.PurchaseID, s.Name as Supplier, p.OrderDate, p.TotalCost, p.Status FROM Purchases p LEFT JOIN Suppliers s ON p.SupplierID = s.SupplierID WHERE p.OrderDate BETWEEN ? AND ? ORDER BY p.OrderDate DESC"
        data = [
            dict(row)
            for row in self.db.cursor.execute(query, (start_date, end_date)).fetchall()
        ]
        return headers, data

    def _generate_inventory_report(self):
        headers = self._get_headers_for_type("Inventory Stock Report")
        query = "SELECT i.MedicineID, i.Name, i.Category, i.QuantityInStock, i.UnitPrice, i.ExpiryDate, s.Name as Supplier FROM Inventory i LEFT JOIN Suppliers s ON i.SupplierID = s.SupplierID ORDER BY i.QuantityInStock ASC"
        data = [dict(row) for row in self.db.cursor.execute(query).fetchall()]
        return headers, data

    def _generate_expenses_report(self, start_date, end_date):
        headers = self._get_headers_for_type("Expenses Report")
        query = "SELECT ExpenseID, Category, Amount, ExpenseDate, Description FROM Expenses WHERE ExpenseDate BETWEEN ? AND ? ORDER BY ExpenseDate DESC"
        data = [
            dict(row)
            for row in self.db.cursor.execute(query, (start_date, end_date)).fetchall()
        ]
        return headers, data

    def _get_headers_for_type(self, report_type):
        if report_type == "Sales Report":
            return ["SaleID", "Customer", "SaleDate", "TotalAmount", "PaymentMethod"]
        if report_type == "Purchases Report":
            return ["PurchaseID", "Supplier", "OrderDate", "TotalCost", "Status"]
        if report_type == "Inventory Stock Report":
            return [
                "MedicineID",
                "Name",
                "Category",
                "QuantityInStock",
                "UnitPrice",
                "ExpiryDate",
                "Supplier",
            ]
        if report_type == "Expenses Report":
            return ["ExpenseID", "Category", "Amount", "ExpenseDate", "Description"]
        return []


if __name__ == "__main__":
    app = QApplication(sys.argv)
    try:
        with open("style.css", "r") as f:
            app.setStyleSheet(f.read())
    except FileNotFoundError:
        print("Warning: style.css not found.")
    db_connection = Database()
    main_window = QMainWindow()
    reports_widget = ReportsModule(
        db_connection, {"Username": "test_admin", "Role": "Admin"}
    )
    main_window.setCentralWidget(reports_widget)
    main_window.setWindowTitle("Reports Module Test")
    main_window.resize(1200, 800)
    main_window.show()
    sys.exit(app.exec())
