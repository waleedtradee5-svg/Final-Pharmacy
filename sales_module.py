import sys
import os
import base64
import csv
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
    QComboBox,
    QLineEdit,
    QSpinBox,
    QDoubleSpinBox,
    QTabWidget,
    QHeaderView,
    QMessageBox,
    QDialog,
    QFormLayout,
    QScrollArea,
    QTextEdit,
    QMenu,
    QDialogButtonBox,
    QTextBrowser,
    QFileDialog,
    QCompleter,
    QFrame,
    QGroupBox,
    QSplitter,
    QCheckBox,
)
from PySide6.QtCore import Qt, QDate, QSize, QRectF, QSizeF, QMarginsF
import math
from PySide6.QtGui import QPainter, QPixmap, QTextDocument, QAction, QIcon, QPageSize, QPageLayout
from PySide6.QtPrintSupport import QPrintPreviewDialog, QPrinter, QPrintDialog
from db_connector import Database
from docx import Document
from docx.shared import Inches
# Try to import settings from settings module
try:
    from settings_module import get_pharmacy_settings
    EXTERNAL_SETTINGS_AVAILABLE = True
except ImportError:
    EXTERNAL_SETTINGS_AVAILABLE = False

# Try to connect to external dashboard KPIs updater (optional)
try:
    from dashboard import update_invoice_kpis  # expected function
    DASHBOARD_AVAILABLE = True
except Exception:
    DASHBOARD_AVAILABLE = False

# --- Global Settings & Icons ---
LOGO_FILE = "logo1.png"
# Resolve logo path relative to this file for reliability
LOGO_PATH = os.path.join(os.path.dirname(__file__), LOGO_FILE)

# --- Base64 encoded SVG icons for a professional look without extra files ---
ICON_PRINT = "data:image/svg+xml;base64,PHN2ZyB4bWxucz0iaHR0cDovL3d3dy53My5vcmcvMjAwMC9zdmciIHdpZHRoPSIyNCIgaGVpZ2h0PSIyNCIgdmlld0JveD0iMCAwIDI0IDI0IiBmaWxsPSJub25lIiBzdHJva2U9IndoaXRlIiBzdHJva2Utd2lkdGg9IjIiIHN0cm9rZS1saW5lY2FwPSJyb3VuZCIgc3Ryb2tlLWxpbmVqb2luPSJyb3VuZCI+PHBvbHlsaW5lIHBvaW50cz0iNiA5IDYgMiAxOCAyIDE4IDkiLz48cGF0aCBkPSJNNiAxNUg0YTEgMSAwIDAgMC0xIDFoMWExIDEgMCAwIDAgMSAxSDZ2NGExIDEgMCAwIDAgMSAxSDVhMSAxIDAgMCAwIDEtMXYtNEg2YTkgOSAwIDAgMCA5LTloMGExIDEgMCAwIDAgMS0xdi0xaC0yIi8+PHJlY3QgeD0iNiIgeT0iMTQiIHdpZHRoPSIxMiIgaGVpZ2h0PSI4Ii8+PC9zdmc+"
ICON_SAVE = "data:image/svg+xml;base64,PHN2ZyB4bWxucz0iaHR0cDovL3d3dy53My5vcmcvMjAwMC9zdmciIHdpZHRoPSIyNCIgaGVpZ2h0PSIyNCIgdmlld0JveD0iMCAwIDI0IDI0IiBmaWxsPSJub25lIiBzdHJva2U9IndoaXRlIiBzdHJva2Utd2lkdGg9IjIiIHN0cm9rZS1saW5lY2FwPSJyb3VuZCIgc3Ryb2tlLWxpbmVqb2luPSJyb3VuZCI+PHBhdGggZD0iTTE5IDIxSDRhMiAyIDAgMCAxLTItMlY1YTIgMiAwIDAgMSAyLTJoMTFsNSA1djExYTIgMiAwIDAgMS0yIDJaIi8+PHBvbHlsaW5lIHBvaW50cz0iMTcgMjEgMTcgMTMiIDcgMTMiIDcgMjEiLz48cG9seWxpbmUgcG9pbnRzPSI3IDMgNyA5IDE3IDkiLz48L3N2Zz4="
ICON_NEW = "data:image/svg+xml;base64,PHN2ZyB4bWxucz0iaHR0cDovL3d3dy53My5vcmcvMjAwMC9zdmciIHdpZHRoPSIyNCIgaGVpZ2h0PSIyNCIgdmlld0JveD0iMCAwIDI0IDI0IiBmaWxsPSJub25lIiBzdHJva2U9ImN1currentColorIiBzdHJva2Utd2lkdGg9IjIiIHN0cm9rZS1saW5lY2FwPSJyb3VuZCIgc3Ryb2tlLWxpbmVqb2luPSJyb3VuZCI+PHBhdGggZD0iTTE0IDJINmEyIDIgMCAwIDAtMiAydjE2YTIgMiAwIDAgMCAyIDJoMTJhMiAyIDAgMCAwIDItMlY4eiIvPjxwb2x5bGluZSBwb2ludHM9IjE0IDIgMTQgOCAyMCA4Ii8+PGxpbmUgeDE9IjEyIiB5MT0iMTgiIHgyPSIxMiIgeTI9IjEyIi8+PGxpbmUgeDE9IjkiIHkxPSIxNSIgeDI9IjE1IiB5Mj0iMTUiLz48L3N2Zz4="
ICON_PREVIEW = "data:image/svg+xml;base64,PHN2ZyB4bWxucz0iaHR0cDovL3d3dy53My5vcmcvMjAwMC9zdmciIHdpZHRoPSIyNCIgaGVpZ2h0PSIyNCIgdmlld0JveD0iMCAwIDI0IDI0IiBmaWxsPSJub25lIiBzdHJva2U9ImN1currentColorIiBzdHJva2Utd2lkdGg9IjIiIHN0cm9rZS1saW5lY2FwPSJyb3VuZCIgc3Ryb2tlLWxpbmVqb2luPSJyb3VuZCI+PHBhdGggZD0iTTEgMTJzNC04IDExLTggMTEgOCAxMSA4LTMgOC0xMSA4LTExLTgtMTEtOFoiLz48Y2lyY2xlIGN4PSIxMiIgY3k9IjEyIiByPSIzIi8+PC9zdmc+"
ICON_EXPORT = "data:image/svg+xml;base64,PHN2ZyB4bWxucz0iaHR0cDovL3d3dy53My5vcmcvMjAwMC9zdmciIHdpZHRoPSIyNCIgaGVpZ2h0PSIyNCIgdmlld0JveD0iMCAwIDI0IDI0IiBmaWxsPSJub25lIiBzdHJva2U9ImN1currentColorIiBzdHJva2Utd2lkdGg9IjIiIHN0cm9rZS1saW5lY2FwPSJyb3VuZCIgc3Ryb2tlLWxpbmVqb2luPSJyb3VuZCI+PHBhdGggZD0iTTIxIDE1djRhMiAyIDAgMCAxLTIgMkg1YTIgMiAwIDAgMS0yLTJ2LTRNODIgNiAxMiAyIDE2IDYiLz48bGluZSB4MT0iMTIiIHkxPSIxNSIgeDI9IjEyIiB5Mj0iMiIvPjwvc3ZnPg=="

# --- Premium Stylesheet for Professional Look - Updated Design System ---
STYLE_SHEET = """
    /* 🎨 PHARMA PRO ERP - PREMIUM DESIGN SYSTEM (Sales Module) */
    /* Primary Color Palette: Dark Blue (#1f3c88), Light Blue (#f0f4ff), Accent Blue (#2851a3) */
    
    /* Main Application Styling */
    QMainWindow {
        background-color: #ffffff;
        color: #1a1a1a;
    }
    
    /* Premium Pill-Shaped Button Styles */
    QPushButton {
        background-color: #1f3c88;
        color: #ffffff;
        font-weight: 700;
        font-size: 14px;
        border: 2px solid #1f3c88;
        border-radius: 25px;
        padding: 12px 24px;
        min-height: 20px;
        min-width: 80px;
    }
    QPushButton:hover {
        background-color: #2851a3;
        border-color: #2851a3;
    }
    QPushButton:pressed {
        background-color: #1a3570;
        border-color: #1a3570;
    }
    QPushButton:disabled {
        background-color: #e5e7eb;
        color: #9ca3af;
        border-color: #e5e7eb;
    }
    
    /* Button Variants */
    QPushButton#SaveButton {
        background-color: #16a34a;
        border-color: #16a34a;
        color: #ffffff;
    }
    QPushButton#SaveButton:hover {
        background-color: #15803d;
        border-color: #15803d;
    }
    QPushButton#PrintButton {
        background-color: #2851a3;
        border-color: #2851a3;
        color: #ffffff;
    }
    QPushButton#PrintButton:hover {
        background-color: #1f3c88;
        border-color: #1f3c88;
    }
    QPushButton#CustomerButton {
        background-color: #1f3c88;
        border-color: #1f3c88;
        color: #ffffff;
    }
    QPushButton#CustomerButton:hover {
        background-color: #2851a3;
        border-color: #2851a3;
    }
    
    /* Secondary Button Styles */
    QPushButton#SecondaryButton {
        background-color: #f0f4ff;
        color: #1f3c88;
        border: 2px solid #2851a3;
    }
    QPushButton#SecondaryButton:hover {
        background-color: #e0e9ff;
    }
    
    /* Warning/Danger Button Styles */
    QPushButton#WarningButton {
        background-color: #f59e0b;
        border-color: #f59e0b;
        color: #1a1a1a;
    }
    QPushButton#WarningButton:hover {
        background-color: #d97706;
    }
    QPushButton#DangerButton {
        background-color: #dc2626;
        border-color: #dc2626;
        color: #ffffff;
    }
    QPushButton#DangerButton:hover {
        background-color: #b91c1c;
    }
    
    /* Action buttons - smaller compact style */
    QPushButton#ActionView, QPushButton#ActionEdit, QPushButton#ActionDelete {
        border-radius: 15px;
        padding: 6px 12px;
        font-size: 12px;
        min-width: 50px;
        min-height: 16px;
    }
    QPushButton#ActionView {
        background-color: #1f3c88;
        border-color: #1f3c88;
    }
    QPushButton#ActionEdit {
        background-color: #f59e0b;
        border-color: #f59e0b;
        color: #1a1a1a;
    }
    QPushButton#ActionDelete {
        background-color: #dc2626;
        border-color: #dc2626;
    }
    
    /* Premium Input Styles */
    QLineEdit, QTextEdit, QPlainTextEdit {
        background-color: #ffffff;
        border: 2px solid #e5e7eb;
        border-radius: 12px;
        padding: 12px 16px;
        font-size: 14px;
        color: #1a1a1a;
        selection-background-color: #2851a3;
    }
    QLineEdit:focus, QTextEdit:focus, QPlainTextEdit:focus {
        border: 2px solid #2851a3;
        background-color: #ffffff;
    }
    QLineEdit:hover, QTextEdit:hover, QPlainTextEdit:hover {
        border-color: #9ca3af;
    }
    
    /* ComboBox and SpinBox Styles */
    QComboBox, QSpinBox, QDoubleSpinBox {
        background-color: #ffffff;
        border: 2px solid #e5e7eb;
        border-radius: 12px;
        padding: 12px 16px;
        font-size: 14px;
        color: #1a1a1a;
        min-height: 20px;
    }
    QComboBox:hover, QSpinBox:hover, QDoubleSpinBox:hover {
        border-color: #9ca3af;
    }
    QComboBox:focus, QSpinBox:focus, QDoubleSpinBox:focus {
        border: 2px solid #2851a3;
    }
    
    /* Custom Input Styling */
    QLineEdit#CustomerInput {
        border: 2px solid #2851a3;
        background-color: #f0f4ff;
        font-weight: 600;
    }
    QLineEdit#SearchBar {
        border: 2px solid #6b7280;
        background-color: #ffffff;
    }
    
    /* Premium Table Styles */
    QTableWidget {
        background-color: #ffffff;
        border: 1px solid #e5e7eb;
        border-radius: 12px;
        gridline-color: #f3f4f6;
        selection-background-color: #f0f4ff;
        alternate-background-color: #f8fafc;
        font-size: 14px;
    }
    QTableWidget::item {
        padding: 12px 16px;
        border: none;
        color: #1a1a1a;
    }
    QTableWidget::item:selected {
        background-color: #f0f4ff;
        color: #1f3c88;
    }
    QTableWidget::item:hover {
        background-color: #f0f9ff;
    }
    
    /* Table Headers */
    QHeaderView::section {
        background-color: #1f3c88;
        color: #ffffff;
        font-weight: 700;
        font-size: 14px;
        padding: 16px 12px;
        border: none;
        border-right: 1px solid #2851a3;
    }
    QHeaderView::section:first {
        border-top-left-radius: 12px;
    }
    QHeaderView::section:last {
        border-top-right-radius: 12px;
        border-right: none;
    }
    QHeaderView::section:hover {
        background-color: #2851a3;
    }
    
    /* Premium Labels */
    QLabel#TotalLabel {
        font-size: 28px;
        color: #1f3c88;
        font-weight: 800;
        background-color: #f0f4ff;
        padding: 20px;
        border-radius: 16px;
        border: 2px solid #2851a3;
    }
    QLabel#SectionHeader {
        font-size: 20px;
        font-weight: 700;
        color: #1f3c88;
        padding: 12px 0;
        border-bottom: 3px solid #2851a3;
        margin-bottom: 16px;
    }
    
    /* Premium Group Boxes */
    QGroupBox {
        background-color: #ffffff;
        border: 2px solid #e5e7eb;
        border-radius: 16px;
        margin-top: 12px;
        padding-top: 16px;
        font-weight: 700;
        font-size: 16px;
        color: #1f3c88;
    }
    QGroupBox::title {
        subcontrol-origin: margin;
        left: 16px;
        padding: 0 12px;
        background-color: #ffffff;
        color: #1f3c88;
        font-weight: 700;
    }
    
    /* Premium Tabs */
    QTabWidget::pane {
        background-color: #ffffff;
        border: 2px solid #e5e7eb;
        border-radius: 12px;
        padding: 8px;
    }
    QTabBar::tab {
        background-color: #f8fafc;
        color: #6b7280;
        border: 2px solid #e5e7eb;
        border-bottom: none;
        border-top-left-radius: 8px;
        border-top-right-radius: 8px;
        padding: 12px 20px;
        margin-right: 2px;
        font-weight: 600;
    }
    QTabBar::tab:selected {
        background-color: #ffffff;
        color: #1f3c88;
        border-color: #2851a3;
        font-weight: 700;
    }
    QTabBar::tab:hover {
        background-color: #f0f4ff;
        color: #1f3c88;
        border-color: #2851a3;
    }
    
    /* Modern Scrollbars */
    QScrollBar:vertical {
        background-color: #f8fafc;
        width: 12px;
        border-radius: 6px;
        margin: 0;
    }
    QScrollBar::handle:vertical {
        background-color: #1f3c88;
        border-radius: 6px;
        margin: 2px;
        min-height: 30px;
    }
    QScrollBar::handle:vertical:hover {
        background-color: #2851a3;
    }
    
    /* Modern Checkboxes with Visible Tick Marks - Using image approach */
    QCheckBox {
        font-size: 14px;
        color: #1a1a1a;
        spacing: 8px;
        font-weight: 500;
    }
    QCheckBox::indicator {
        width: 24px;
        height: 24px;
        border: 2px solid #2851a3;
        border-radius: 6px;
        background-color: #ffffff;
    }
    QCheckBox::indicator:hover {
        background-color: #f0f4ff;
        border-color: #1f3c88;
    }
    QCheckBox::indicator:checked {
        background-color: #1f3c88;
        border-color: #1f3c88;
        image: url(data:image/svg+xml;utf8,<svg xmlns='http://www.w3.org/2000/svg' viewBox='0 0 24 24' fill='none'><path stroke='white' stroke-width='3' stroke-linecap='round' stroke-linejoin='round' d='M20 6L9 17l-5-5'/></svg>);
    }
    QCheckBox::indicator:checked:hover {
        background-color: #2851a3;
    }
    
    /* Progress Bars */
    QProgressBar {
        background-color: #e5e7eb;
        border: none;
        border-radius: 8px;
        height: 16px;
        text-align: center;
        font-weight: 600;
        color: #1a1a1a;
    }
    QProgressBar::chunk {
        background-color: #1f3c88;
        border-radius: 8px;
    }
"""


class InvoiceWidget(QWidget):
    # ... (No changes here, it's perfect) ...
    """A custom widget to handle drawing a watermark image."""

    def __init__(self, parent=None):
        super().__init__(parent)
        self.watermark_pixmap = QPixmap(LOGO_PATH)

    def paintEvent(self, event):
        painter = QPainter(self)
        if not self.watermark_pixmap.isNull():
            painter.setOpacity(0.06)
            # Center the watermark
            x = (self.width() - self.watermark_pixmap.width()) // 2
            y = (self.height() - self.watermark_pixmap.height()) // 2
            painter.drawPixmap(x, y, self.watermark_pixmap)
        painter.setOpacity(1.0)
        super().paintEvent(event)


class InvoiceViewerDialog(QDialog):
    """A beautiful dialog to show a saved invoice's details."""
    
    def __init__(self, html_content, parent=None):
        super().__init__(parent)
        self.setWindowTitle("Invoice Viewer")
        self.setMinimumSize(850, 700)
        self._html = html_content
        
        layout = QVBoxLayout(self)
        self.browser = QTextBrowser()
        self.browser.setHtml(html_content)
        layout.addWidget(self.browser)
        
        buttons = QDialogButtonBox()
        self.print_btn = QPushButton("Print")
        self.close_btn = QPushButton("Close")
        buttons.addButton(self.print_btn, QDialogButtonBox.ActionRole)
        buttons.addButton(self.close_btn, QDialogButtonBox.RejectRole)
        self.print_btn.clicked.connect(self._print_current)
        self.close_btn.clicked.connect(self.reject)
        layout.addWidget(buttons)
    
    def _print_current(self):
        parent = self.parent()
        if hasattr(parent, 'render_invoice_with_watermark_paginated'):
            printer = QPrinter(QPrinter.HighResolution)
            dialog = QPrintDialog(printer, self)
            if dialog.exec() == QDialog.Accepted:
                parent.render_invoice_with_watermark_paginated(printer, self._html)
        else:
            # Fallback simple print
            doc = QTextDocument()
            doc.setHtml(self._html)
            printer = QPrinter(QPrinter.HighResolution)
            dialog = QPrintDialog(printer, self)
            if dialog.exec() == QDialog.Accepted:
                doc.print_(printer)


class CustomerDetailsDialog(QDialog):
    """Premium dialog to show detailed customer information and purchase history."""
    
    def __init__(self, customer_data, purchases, parent=None):
        super().__init__(parent)
        self.customer_data = customer_data
        self.purchases = purchases
        self.setWindowTitle(f"Customer Details - {customer_data.get('FullName', 'Unknown')}")
        self.setMinimumSize(900, 600)
        self.setStyleSheet("""
            QDialog {
                background-color: #f8f9fa;
            }
            QGroupBox {
                font-weight: bold;
                font-size: 14px;
                color: #495057;
                margin-top: 15px;
                padding-top: 15px;
                border: 2px solid #dee2e6;
                border-radius: 10px;
                background-color: white;
            }
            QLabel {
                padding: 5px;
            }
        """)
        
        self.init_ui()
    
    def init_ui(self):
        layout = QVBoxLayout(self)
        
        # Header
        header_label = QLabel(f"<h2>👤 {self.customer_data.get('FullName', 'Unknown Customer')}</h2>")
        header_label.setAlignment(Qt.AlignCenter)
        header_label.setStyleSheet("QLabel { background: qlineargradient(x1: 0, y1: 0, x2: 1, y2: 0, stop: 0 #007bff, stop: 1 #0056b3); color: white; padding: 15px; border-radius: 8px; }")
        layout.addWidget(header_label)
        
        # Customer info section
        info_group = QGroupBox("📋 Customer Information")
        info_layout = QFormLayout(info_group)
        
        info_layout.addRow("📱 <b>Phone:</b>", QLabel(self.customer_data.get('PhoneNumber', 'N/A')))
        info_layout.addRow("📧 <b>Email:</b>", QLabel(self.customer_data.get('Email', 'N/A')))
        info_layout.addRow("🏠 <b>Address:</b>", QLabel(self.customer_data.get('Address', 'N/A')))
        info_layout.addRow("📅 <b>Join Date:</b>", QLabel(self.customer_data.get('JoinDate', 'N/A')))
        
        layout.addWidget(info_group)
        
        # Purchase statistics
        stats_group = QGroupBox("📊 Purchase Statistics")
        stats_layout = QHBoxLayout(stats_group)
        
        total_purchases = len(self.purchases)
        total_spent = sum(dict(p).get('TotalAmount', 0) for p in self.purchases)
        avg_purchase = total_spent / total_purchases if total_purchases > 0 else 0
        
        stats_labels = [
            f"Total Orders: {total_purchases}",
            f"Total Spent: {total_spent:.2f} PKR",
            f"Average Order: {avg_purchase:.2f} PKR",
            f"Last Purchase: {self.purchases[0]['SaleDate'] if self.purchases else 'Never'}"
        ]
        
        for stat in stats_labels:
            label = QLabel(stat)
            label.setAlignment(Qt.AlignCenter)
            label.setStyleSheet("QLabel { background: qlineargradient(x1: 0, y1: 0, x2: 1, y2: 0, stop: 0 #e3f2fd, stop: 1 #bbdefb); padding: 10px; border-radius: 5px; font-weight: bold; }")
            stats_layout.addWidget(label)
        
        layout.addWidget(stats_group)
        
        # Recent purchases table
        purchases_group = QGroupBox("🛒 Recent Purchase History")
        purchases_layout = QVBoxLayout(purchases_group)
        
        purchases_table = QTableWidget(0, 4)
        purchases_table.setHorizontalHeaderLabels(["Invoice #", "Date", "Amount", "Status"])
        purchases_table.horizontalHeader().setSectionResizeMode(QHeaderView.Stretch)
        purchases_table.setEditTriggers(QTableWidget.NoEditTriggers)
        purchases_table.setAlternatingRowColors(True)
        
        for purchase in self.purchases:
            row_pos = purchases_table.rowCount()
            purchases_table.insertRow(row_pos)
            
            purchase_dict = dict(purchase)
            purchases_table.setItem(row_pos, 0, QTableWidgetItem(f"INV-{purchase_dict.get('SaleID', 'N/A')}"))
            purchases_table.setItem(row_pos, 1, QTableWidgetItem(purchase_dict.get('SaleDate', 'N/A')))
            purchases_table.setItem(row_pos, 2, QTableWidgetItem(f"{purchase_dict.get('TotalAmount', 0):.2f} PKR"))
            
            status_item = QTableWidgetItem(purchase_dict.get('Status', 'Unknown'))
            if purchase_dict.get('Status') == 'Paid':
                status_item.setBackground(Qt.GlobalColor.green)
            elif purchase_dict.get('Status') == 'Unpaid':
                status_item.setBackground(Qt.GlobalColor.yellow)
            purchases_table.setItem(row_pos, 3, status_item)
        
        purchases_layout.addWidget(purchases_table)
        layout.addWidget(purchases_group)
        
        # Buttons
        buttons = QDialogButtonBox(QDialogButtonBox.Ok)
        buttons.accepted.connect(self.accept)
        layout.addWidget(buttons)


class InvoiceApp(QMainWindow):
    def __init__(self):
        super().__init__()
        self.setWindowTitle("Peak Level Professional Invoice System")
        self.setGeometry(100, 50, 1300, 850)
        self.db = Database()
        self.check_database_schema()
        self.pharmacy_settings = self.load_pharmacy_settings()
        self.editing_sale_id = None

        self.setStyleSheet(STYLE_SHEET)

        self.tabs = QTabWidget()
        self.setCentralWidget(self.tabs)

        self.create_invoice_tab = self.init_create_invoice_tab()
        self.view_invoice_tab = self.init_view_invoice_tab()
        self.customer_history_tab = self.init_customer_history_tab()

        self.tabs.addTab(self.create_invoice_tab, "📝 Create / Edit Invoice")
        self.tabs.addTab(self.view_invoice_tab, "📋 View Saved Invoices")
        self.tabs.addTab(self.customer_history_tab, "👥 Customer History")

        self.tabs.currentChanged.connect(self.on_tab_change)

        self.load_invoices()
    
    def check_database_schema(self):
        """Check if required database columns exist and add them if missing."""
        cursor = self.db.cursor
        
        try:
            # Check if Sales table has required columns
            cursor.execute("PRAGMA table_info(Sales)")
            columns = [col[1] for col in cursor.fetchall()]
            
            if 'Status' not in columns:
                cursor.execute("ALTER TABLE Sales ADD COLUMN Status TEXT DEFAULT 'Unpaid'")
            if 'PaymentMethod' not in columns:
                cursor.execute("ALTER TABLE Sales ADD COLUMN PaymentMethod TEXT DEFAULT 'Cash'")
            if 'Notes' not in columns:
                cursor.execute("ALTER TABLE Sales ADD COLUMN Notes TEXT DEFAULT ''")
            if 'DiscountAmount' not in columns:
                cursor.execute("ALTER TABLE Sales ADD COLUMN DiscountAmount REAL DEFAULT 0")
            if 'TaxAmount' not in columns:
                cursor.execute("ALTER TABLE Sales ADD COLUMN TaxAmount REAL DEFAULT 0")
            if 'PaymentReceived' not in columns:
                cursor.execute("ALTER TABLE Sales ADD COLUMN PaymentReceived REAL DEFAULT 0")
            if 'BalanceDue' not in columns:
                cursor.execute("ALTER TABLE Sales ADD COLUMN BalanceDue REAL DEFAULT 0")

            # Simple Returns table
            cursor.execute("""
                CREATE TABLE IF NOT EXISTS Returns (
                    ReturnID INTEGER PRIMARY KEY AUTOINCREMENT,
                    SaleID INTEGER NOT NULL,
                    MedicineID INTEGER NOT NULL,
                    QuantityReturned INTEGER NOT NULL,
                    RefundAmount REAL NOT NULL,
                    ReturnDate TEXT NOT NULL
                )
            """)
            
            self.db.conn.commit()
            
        except Exception as e:
            print(f"Database schema check failed: {str(e)}")
            # Don't fail if schema check fails, continue with basic functionality

    def on_tab_change(self, index):
        if index == 1:  # When switching to the "View Invoices" tab
            self.load_invoices()

    def load_pharmacy_settings(self):
        # Try external settings first, then database, then defaults
        if EXTERNAL_SETTINGS_AVAILABLE:
            try:
                return get_pharmacy_settings()
            except Exception as e:
                print(f"Failed to load external settings: {e}")
        
        try:
            settings_raw = self.db.cursor.execute(
                "SELECT Key, Value FROM Settings"
            ).fetchall()
            return {row["Key"]: row["Value"] for row in settings_raw}
        except Exception:
            return {
                "pharmacy_name": "My Pharmacy",
                "pharmacy_address": "123 Main Street",
                "pharmacy_contact": "555-1234",
            }

    def init_create_invoice_tab(self):
        container_widget = QWidget()
        layout = QVBoxLayout(container_widget)  # Use a simple VBox for the main layout

        self.invoice_scroll_area = QScrollArea()
        self.invoice_scroll_area.setWidgetResizable(True)
        layout.addWidget(self.invoice_scroll_area)

        self.invoice_widget = InvoiceWidget()
        self.invoice_scroll_area.setWidget(self.invoice_widget)

        content_layout = QVBoxLayout(self.invoice_widget)
        content_layout.setContentsMargins(50, 50, 50, 50)
        content_layout.setSpacing(25)

        # --- Header ---
        header_layout = QHBoxLayout()
        logo_label = QLabel()
        logo_pixmap = QPixmap(LOGO_PATH)
        if not logo_pixmap.isNull():
            logo_label.setPixmap(
                logo_pixmap.scaledToWidth(150, Qt.SmoothTransformation)
            )
        else:
            logo_label.setText("Logo Not Found")
            logo_label.setFixedSize(150, 50)
            logo_label.setAlignment(Qt.AlignCenter)
            logo_label.setStyleSheet("border: 1px dashed gray;")

        pharmacy_details = QVBoxLayout()
        pharmacy_details.addWidget(
            QLabel(f"<h2>{self.pharmacy_settings.get('pharmacy_name', 'N/A')}</h2>")
        )
        pharmacy_details.addWidget(
            QLabel(self.pharmacy_settings.get("pharmacy_address", "N/A"))
        )
        pharmacy_details.addWidget(
            QLabel(
                f"<b>Phone:</b> {self.pharmacy_settings.get('pharmacy_contact', 'N/A')}"
            )
        )

        header_layout.addWidget(logo_label)
        header_layout.addLayout(pharmacy_details)
        header_layout.addStretch()
        header_layout.addWidget(QLabel("<h1>INVOICE</h1>"))
        content_layout.addLayout(header_layout)

        # --- Customer and Date Info ---
        info_layout = QHBoxLayout()
        
        # Premium Customer Section
        customer_group = QGroupBox("💳 Customer Information")
        customer_layout = QVBoxLayout(customer_group)
        
        # Customer selection controls
        customer_controls = QHBoxLayout()
        self.use_existing_customer_cb = QCheckBox("Use Existing Customer")
        self.use_existing_customer_cb.setChecked(True)
        self.use_existing_customer_cb.toggled.connect(self.toggle_customer_mode)
        customer_controls.addWidget(self.use_existing_customer_cb)
        customer_controls.addStretch()
        
        # Customer input with completer
        self.customer_name_input = QLineEdit()
        self.customer_name_input.setObjectName("CustomerInput")
        self.customer_name_input.setPlaceholderText("🔍 Start typing customer name...")
        self.setup_customer_completer()
        
        # Additional customer fields (initially hidden)
        self.customer_phone_input = QLineEdit()
        self.customer_phone_input.setPlaceholderText("📱 Phone Number (optional)")
        self.customer_email_input = QLineEdit()
        self.customer_email_input.setPlaceholderText("📧 Email Address (optional)")
        self.customer_address_input = QTextEdit()
        self.customer_address_input.setPlaceholderText("🏠 Customer Address (optional)")
        self.customer_address_input.setMaximumHeight(80)
        
        # Checkbox to optionally save new customer to database
        self.save_new_customer_cb = QCheckBox("Save new customer to database")
        self.save_new_customer_cb.setChecked(False)
        self.save_new_customer_cb.hide()
        
        # Customer info display (for existing customers)
        self.customer_info_display = QLabel()
        self.customer_info_display.setStyleSheet("QLabel { background-color: #e3f2fd; padding: 10px; border-radius: 5px; color: #0d47a1; }")
        self.customer_info_display.hide()
        
        # Add to customer layout
        customer_layout.addLayout(customer_controls)
        customer_layout.addWidget(QLabel("<b>Customer Name:</b> *"))
        customer_layout.addWidget(self.customer_name_input)
        customer_layout.addWidget(self.customer_info_display)
        customer_layout.addWidget(QLabel("<b>Phone:</b>"))
        customer_layout.addWidget(self.customer_phone_input)
        customer_layout.addWidget(QLabel("<b>Email:</b>"))
        customer_layout.addWidget(self.customer_email_input)
        customer_layout.addWidget(QLabel("<b>Address:</b>"))
        customer_layout.addWidget(self.customer_address_input)
        customer_layout.addWidget(self.save_new_customer_cb)
        
        # Show customer history button
        self.show_history_btn = QPushButton("📊 View Customer History")
        self.show_history_btn.setObjectName("CustomerButton")
        self.show_history_btn.clicked.connect(self.show_customer_history)
        self.show_history_btn.setEnabled(False)
        customer_layout.addWidget(self.show_history_btn)
        
        # Invoice details section
        invoice_group = QGroupBox("📄 Invoice Details")
        form_layout = QFormLayout(invoice_group)
        
        self.invoice_number_label = QLabel("<i>Auto-generated</i>")
        self.invoice_number_label.setStyleSheet("QLabel { font-weight: bold; color: #007bff; }")
        form_layout.addRow("<b>INVOICE #:</b>", self.invoice_number_label)

        self.invoice_date_edit = QLineEdit(QDate.currentDate().toString("yyyy-MM-dd"))
        self.invoice_date_edit.setReadOnly(True)
        self.invoice_date_edit.setStyleSheet("QLineEdit { background-color: #f8f9fa; }")
        
        self.payment_method_combo = QComboBox()
        # Visible labels with canonical DB-safe values as data
        self.payment_method_combo.addItem("💰 Cash", "Cash")
        self.payment_method_combo.addItem("💳 Credit Card", "Credit Card")
        self.payment_method_combo.addItem("🌐 Online", "Online")
        
        self.status_combo = QComboBox()
        self.status_combo.addItem("⏳ Unpaid", "Unpaid")
        self.status_combo.addItem("✅ Paid", "Paid")
        self.status_combo.addItem("📝 Draft", "Draft")

        form_layout.addRow("<b>Date:</b>", self.invoice_date_edit)
        form_layout.addRow("<b>Payment Method:</b>", self.payment_method_combo)
        form_layout.addRow("<b>Status:</b>", self.status_combo)

        # Use splitter for responsive layout
        info_splitter = QSplitter(Qt.Horizontal)
        info_splitter.addWidget(customer_group)
        info_splitter.addWidget(invoice_group)
        info_splitter.setStretchFactor(0, 2)  # Customer section takes more space
        info_splitter.setStretchFactor(1, 1)  # Invoice details section
        
        info_layout.addWidget(info_splitter)
        content_layout.addLayout(info_layout)

        # --- Items Table ---
        content_layout.addWidget(QLabel("<b>Items:</b>"))
        self.items_table = QTableWidget(0, 5)
        self.items_table.setObjectName("ItemsTable")
        self.items_table.setHorizontalHeaderLabels(
            ["Product", "Price", "Qty", "Line Total", ""]
        )
        self.items_table.verticalHeader().setVisible(False)
        self.items_table.setWordWrap(True)
        self.items_table.setAlternatingRowColors(False)
        header = self.items_table.horizontalHeader()
        header.setSectionResizeMode(0, QHeaderView.Stretch)
        for i in range(1, 5):
            header.setSectionResizeMode(i, QHeaderView.ResizeToContents)

        content_layout.addWidget(self.items_table)

        add_row_btn = QPushButton("➕ Add Product Row")
        add_row_btn.setObjectName("SecondaryButton")
        add_row_btn.setToolTip("Add a new product row to the invoice")
        add_row_btn.clicked.connect(self.add_row)
        content_layout.addWidget(add_row_btn, 0, Qt.AlignLeft)

        # --- Totals and Notes ---
        bottom_layout = QHBoxLayout()
        self.notes_edit = QTextEdit(
            "Thank you for your business! Payment is due within 15 days."
        )
        self.notes_edit.setFixedHeight(120)
        footer_vbox = QVBoxLayout()
        footer_vbox.addWidget(QLabel("<b>Notes / Terms:</b>"))
        footer_vbox.addWidget(self.notes_edit)
        bottom_layout.addLayout(footer_vbox, 2)
        bottom_layout.addStretch(1)

        totals_layout = QFormLayout()
        self.subtotal_label = QLabel("0.00")
        self.subtotal_label.setStyleSheet("""
            QLabel {
                font-size: 13px;
                font-weight: 500;
                padding: 8px 12px;
                min-height: 32px;
                background-color: #f9fafb;
                border: 1px solid #e5e7eb;
                border-radius: 6px;
                color: #374151;
            }
        """)
        # Global discount and tax amounts (can be +/-) - Enhanced visibility
        self.discount_amount_input = QDoubleSpinBox()
        self.discount_amount_input.setRange(-1_000_000_000, 1_000_000_000)
        self.discount_amount_input.setDecimals(2)
        self.discount_amount_input.setPrefix("- PKR ")
        self.discount_amount_input.setMinimumHeight(32)
        self.discount_amount_input.valueChanged.connect(self.update_totals)
        
        self.tax_amount_input = QDoubleSpinBox()
        self.tax_amount_input.setRange(-1_000_000_000, 1_000_000_000)
        self.tax_amount_input.setDecimals(2)
        self.tax_amount_input.setPrefix("+ PKR ")
        self.tax_amount_input.setMinimumHeight(32)
        self.tax_amount_input.valueChanged.connect(self.update_totals)
        self.grand_total_label = QLabel("<b>0.00 PKR</b>")
        self.grand_total_label.setObjectName("TotalLabel")
        # Payment received and remaining balance - Enhanced visibility
        self.paid_amount_input = QDoubleSpinBox()
        self.paid_amount_input.setRange(0, 1_000_000_000)
        self.paid_amount_input.setDecimals(2)
        self.paid_amount_input.setMinimumHeight(32)
        # When user changes paid manually, stop auto-sync
        self.paid_amount_input.valueChanged.connect(self._on_paid_changed)
        
        self.remaining_label = QLabel("0.00 PKR")
        self.remaining_label.setStyleSheet("""
            QLabel {
                font-size: 13px;
                font-weight: 600;
                padding: 8px 12px;
                min-height: 32px;
                background-color: #fef3c7;
                border: 1px solid #d97706;
                border-radius: 6px;
                color: #92400e;
            }
        """)

        totals_layout.addRow("Subtotal:", self.subtotal_label)
        totals_layout.addRow("Discount Amount (±):", self.discount_amount_input)
        totals_layout.addRow("Tax Amount (±):", self.tax_amount_input)
        totals_layout.addRow("<h3>GRAND TOTAL:</h3>", self.grand_total_label)
        totals_layout.addRow("Paid Amount:", self.paid_amount_input)
        totals_layout.addRow("Remaining:", self.remaining_label)
        bottom_layout.addLayout(totals_layout, 1)
        content_layout.addLayout(bottom_layout)

        # --- Action Buttons ---
        actions_layout = QHBoxLayout()
        actions_layout.setSpacing(15)
        actions_layout.setContentsMargins(20, 20, 20, 20)
        # Returns button (re-added) 
        returns_btn = QPushButton("🔁 Process Return")
        returns_btn.setObjectName("WarningButton")
        returns_btn.setToolTip("Process product returns and refunds")
        returns_btn.clicked.connect(self.show_returns_dialog)
        returns_btn.setMinimumHeight(32)
        
        new_btn = QPushButton("🆕 New Invoice")
        new_btn.setObjectName("SecondaryButton")
        new_btn.setToolTip("Clear form and start a new invoice")
        new_btn.setMinimumHeight(32)
        new_btn.clicked.connect(self.clear_form)
        
        preview_btn = QPushButton("📋 Print Preview")
        preview_btn.setObjectName("SecondaryButton")
        preview_btn.setToolTip("Preview invoice before printing")
        preview_btn.setMinimumHeight(32)
        preview_btn.clicked.connect(self.print_preview)
        
        print_btn = QPushButton("🖨️ Direct Print")
        print_btn.setObjectName("PrintButton")
        print_btn.setToolTip("Print invoice directly without preview")
        print_btn.setMinimumHeight(32)
        print_btn.clicked.connect(self.direct_print)
        
        self.export_btn = QPushButton("📤 Export As...")
        self.export_btn.setObjectName("SecondaryButton")
        self.export_btn.setToolTip("Export invoice to different formats (PDF, HTML, CSV, DOCX)")
        self.export_btn.setMinimumHeight(32)
        self.export_btn.clicked.connect(self.show_export_menu)
        
        save_btn = QPushButton("💾 Save / Update Invoice")
        save_btn.setObjectName("SaveButton")
        save_btn.setToolTip("Save the current invoice to database")
        save_btn.setMinimumHeight(32)
        save_btn.clicked.connect(self.save_invoice)
        
        actions_layout.addWidget(new_btn)
        actions_layout.addWidget(returns_btn)
        actions_layout.addStretch()
        actions_layout.addWidget(preview_btn)
        actions_layout.addWidget(print_btn)
        actions_layout.addWidget(self.export_btn)
        actions_layout.addWidget(save_btn)
        content_layout.addLayout(actions_layout)

        self.clear_form()
        return container_widget
    
    # ========== PREMIUM CUSTOMER MANAGEMENT METHODS ==========
    
    def setup_customer_completer(self):
        """Setup auto-complete for customer names."""
        try:
            customers = self.db.cursor.execute(
                "SELECT DISTINCT FullName FROM Customers ORDER BY FullName"
            ).fetchall()
            
            customer_names = [customer["FullName"] for customer in customers]
            
            self.customer_completer = QCompleter(customer_names)
            self.customer_completer.setCaseSensitivity(Qt.CaseInsensitive)
            self.customer_completer.setFilterMode(Qt.MatchContains)
            self.customer_name_input.setCompleter(self.customer_completer)
            
            # Connect to handle customer selection
            self.customer_name_input.textChanged.connect(self.on_customer_name_changed)
            
        except Exception as e:
            print(f"Error setting up customer completer: {str(e)}")
    
    def toggle_customer_mode(self, use_existing):
        """Toggle between existing customer and new customer mode."""
        if use_existing:
            # Show minimal fields for existing customers
            self.customer_phone_input.hide()
            self.customer_email_input.hide()
            self.customer_address_input.hide()
            self.save_new_customer_cb.hide()
            self.customer_name_input.setPlaceholderText("🔍 Start typing existing customer name...")
            self.setup_customer_completer()
        else:
            # Show all fields for new customers
            self.customer_phone_input.show()
            self.customer_email_input.show()
            self.customer_address_input.show()
            self.save_new_customer_cb.show()
            self.customer_name_input.setPlaceholderText("✍️ Enter new customer name...")
            self.customer_name_input.setCompleter(None)
            self.customer_info_display.hide()
            self.show_history_btn.setEnabled(False)
    
    def on_customer_name_changed(self, name):
        """Handle customer name change to show customer info."""
        if not self.use_existing_customer_cb.isChecked() or len(name.strip()) < 2:
            self.customer_info_display.hide()
            self.show_history_btn.setEnabled(False)
            return
        
        try:
            # Look for exact or similar customer
            customer = self.db.cursor.execute(
                "SELECT * FROM Customers WHERE FullName LIKE ? LIMIT 1",
                (f"%{name.strip()}%",)
            ).fetchone()
            
            if customer:
                # Show customer info
                customer_dict = dict(customer)
                info_text = f"""
                <b>👤 {customer_dict.get('FullName', 'N/A')}</b><br>
                📱 <b>Phone:</b> {customer_dict.get('PhoneNumber', 'N/A')}<br>
                📧 <b>Email:</b> {customer_dict.get('Email', 'N/A')}<br>
                📅 <b>Member Since:</b> {customer_dict.get('JoinDate', 'N/A')}
                """
                self.customer_info_display.setText(info_text)
                self.customer_info_display.show()
                self.show_history_btn.setEnabled(True)
                
                # Auto-fill other fields
                self.customer_phone_input.setText(customer_dict.get('PhoneNumber', ''))
                self.customer_email_input.setText(customer_dict.get('Email', ''))
                self.customer_address_input.setPlainText(customer_dict.get('Address', ''))
            else:
                self.customer_info_display.hide()
                self.show_history_btn.setEnabled(False)
                
        except Exception as e:
            print(f"Error loading customer info: {str(e)}")
    
    def show_customer_history(self):
        """Show customer history and switch to history tab."""
        customer_name = self.customer_name_input.text().strip()
        if customer_name:
            self.tabs.setCurrentIndex(2)  # Switch to customer history tab
            self.history_customer_search.setText(customer_name)
            self.filter_customer_history(customer_name)
    
    def save_customer_data(self, customer_name, phone="", email="", address=""):
        """Save customer data to database if it doesn't exist."""
        try:
            # Check if customer already exists
            existing = self.db.cursor.execute(
                "SELECT CustomerID FROM Customers WHERE FullName = ?",
                (customer_name,)
            ).fetchone()
            
            if not existing:
                # Create new customer
                self.db.cursor.execute(
                    "INSERT INTO Customers (FullName, PhoneNumber, Email, Address, JoinDate) VALUES (?, ?, ?, ?, ?)",
                    (customer_name, phone, email, address, QDate.currentDate().toString("yyyy-MM-dd"))
                )
                self.db.conn.commit()
                print(f"New customer '{customer_name}' added to database")
                
                # Refresh completer
                self.setup_customer_completer()
                
        except Exception as e:
            print(f"Error saving customer data: {str(e)}")
    
    def load_customer_history(self):
        """Load customer purchase history data."""
        self.show_loading_message("Loading customer history and statistics...")
        try:
            # Get customer statistics
            query = """
            SELECT 
                c.FullName,
                c.PhoneNumber,
                c.Email,
                COUNT(s.SaleID) as TotalOrders,
                COALESCE(SUM(s.TotalAmount), 0) as TotalSpent,
                MAX(s.SaleDate) as LastPurchase,
                COALESCE(AVG(s.TotalAmount), 0) as AvgOrder
            FROM Customers c
            LEFT JOIN Sales s ON c.FullName = s.CustomerName
            GROUP BY c.CustomerID
            ORDER BY TotalSpent DESC
            """
            
            customers = self.db.cursor.execute(query).fetchall()
            
            # Update statistics
            total_customers = len(customers)
            total_spent = sum(dict(c).get('TotalSpent', 0) for c in customers)
            avg_purchase = total_spent / total_customers if total_customers > 0 else 0
            top_customer = customers[0]['FullName'] if customers else "N/A"
            
            # Count recent purchases (last 30 days)
            recent_count = self.db.cursor.execute(
                "SELECT COUNT(*) FROM Sales WHERE SaleDate >= date('now', '-30 days')"
            ).fetchone()[0]
            
            self.total_customers_label.setText(f"Total Customers: {total_customers}")
            self.avg_purchase_label.setText(f"Avg Purchase: {avg_purchase:.2f} PKR")
            self.top_customer_label.setText(f"Top Customer: {top_customer}")
            self.recent_purchases_label.setText(f"Recent Purchases: {recent_count}")
            
            # Populate table
            self.customer_history_table.setRowCount(0)
            for customer in customers:
                self.add_customer_history_row(customer)
                
        except Exception as e:
            print(f"Error loading customer history: {str(e)}")
            QMessageBox.critical(self, "Error", f"Failed to load customer history: {str(e)}")
    
    def add_customer_history_row(self, customer):
        """Add a row to the customer history table."""
        row_pos = self.customer_history_table.rowCount()
        self.customer_history_table.insertRow(row_pos)
        
        customer_dict = dict(customer)
        
        # Customer info
        self.customer_history_table.setItem(row_pos, 0, QTableWidgetItem(customer_dict.get('FullName', 'N/A')))
        self.customer_history_table.setItem(row_pos, 1, QTableWidgetItem(customer_dict.get('PhoneNumber', 'N/A')))
        self.customer_history_table.setItem(row_pos, 2, QTableWidgetItem(customer_dict.get('Email', 'N/A')))
        
        # Statistics
        total_orders = customer_dict.get('TotalOrders', 0)
        total_spent = customer_dict.get('TotalSpent', 0)
        last_purchase = customer_dict.get('LastPurchase', 'Never')
        avg_order = customer_dict.get('AvgOrder', 0)
        
        self.customer_history_table.setItem(row_pos, 3, QTableWidgetItem(str(total_orders)))
        
        # Color code spending
        spent_item = QTableWidgetItem(f"{total_spent:.2f} PKR")
        if total_spent > 50000:
            spent_item.setBackground(Qt.GlobalColor.green)
        elif total_spent > 10000:
            spent_item.setBackground(Qt.GlobalColor.yellow)
        self.customer_history_table.setItem(row_pos, 4, spent_item)
        
        self.customer_history_table.setItem(row_pos, 5, QTableWidgetItem(last_purchase if last_purchase else 'Never'))
        self.customer_history_table.setItem(row_pos, 6, QTableWidgetItem(f"{avg_order:.2f} PKR"))
        
        # Action buttons
        actions_widget = QWidget()
        actions_layout = QHBoxLayout(actions_widget)
        
        view_btn = QPushButton("👁️ View Details")
        view_btn.setObjectName("ActionView")
        view_btn.setToolTip("View detailed customer information and purchase history")
        view_btn.clicked.connect(
            lambda: self.view_customer_details(customer_dict.get('FullName', ''))
        )
        
        create_invoice_btn = QPushButton("📝 New Invoice")
        create_invoice_btn.setObjectName("ActionEdit")
        create_invoice_btn.setToolTip("Create a new invoice for this customer")
        create_invoice_btn.clicked.connect(
            lambda: self.create_invoice_for_customer(customer_dict.get('FullName', ''))
        )
        
        actions_layout.addWidget(view_btn)
        actions_layout.addWidget(create_invoice_btn)
        actions_layout.setContentsMargins(5, 5, 5, 5)
        self.customer_history_table.setCellWidget(row_pos, 7, actions_widget)
    
    def filter_customer_history(self, search_text=""):
        """Filter customer history table based on search text."""
        if not hasattr(self, 'customer_history_table'):
            return
            
        search_text = search_text.lower().strip()
        
        for row in range(self.customer_history_table.rowCount()):
            show_row = False
            
            if not search_text:
                show_row = True
            else:
                # Search in customer name, phone, email
                for col in range(3):  # First 3 columns
                    item = self.customer_history_table.item(row, col)
                    if item and search_text in item.text().lower():
                        show_row = True
                        break
            
            self.customer_history_table.setRowHidden(row, not show_row)
    
    def view_customer_details(self, customer_name):
        """Show detailed customer information and purchase history."""
        try:
            # Get customer details
            customer = self.db.cursor.execute(
                "SELECT * FROM Customers WHERE FullName = ?",
                (customer_name,)
            ).fetchone()
            
            if not customer:
                QMessageBox.warning(self, "Error", "Customer not found!")
                return
            
            # Get customer's purchase history
            purchases = self.db.cursor.execute(
                "SELECT * FROM Sales WHERE CustomerName = ? ORDER BY SaleDate DESC LIMIT 10",
                (customer_name,)
            ).fetchall()
            
            # Create detailed view dialog
            dialog = CustomerDetailsDialog(dict(customer), purchases, self)
            dialog.exec()
            
        except Exception as e:
            QMessageBox.critical(self, "Error", f"Failed to load customer details: {str(e)}")
    
    def create_invoice_for_customer(self, customer_name):
        """Create new invoice for selected customer."""
        self.tabs.setCurrentIndex(0)  # Switch to create invoice tab
        self.customer_name_input.setText(customer_name)
        self.on_customer_name_changed(customer_name)
        QMessageBox.information(self, "Ready", f"Ready to create invoice for {customer_name}")

    def init_view_invoice_tab(self):
        container = QWidget()
        layout = QVBoxLayout(container)

        # --- Dashboard Summary ---
        dashboard_layout = QHBoxLayout()
        self.total_invoices_label = QLabel("Total Invoices: 0")
        self.total_sales_label = QLabel("Total Sales: 0.00 PKR")
        self.paid_invoices_label = QLabel("Paid: 0")
        self.unpaid_invoices_label = QLabel("Unpaid: 0")
        for label in [
            self.total_invoices_label,
            self.total_sales_label,
            self.paid_invoices_label,
            self.unpaid_invoices_label,
        ]:
            label.setStyleSheet(
                "font-size: 16px; font-weight: bold; padding: 10px; background-color: #e9ecef; border-radius: 8px;"
            )
            dashboard_layout.addWidget(label)
        layout.addLayout(dashboard_layout)

        # --- Search and Table ---
        self.search_input = QLineEdit()
        self.search_input.setObjectName("SearchBar")
        self.search_input.setPlaceholderText("Search by Invoice # or Customer Name...")
        self.search_input.textChanged.connect(self.load_invoices)
        layout.addWidget(self.search_input)

        self.invoices_table = QTableWidget(0, 5)
        self.invoices_table.setHorizontalHeaderLabels(
            ["Invoice #", "Customer", "Date", "Total", "Status"]
        )
        self.invoices_table.horizontalHeader().setSectionResizeMode(QHeaderView.Stretch)
        self.invoices_table.setEditTriggers(QTableWidget.NoEditTriggers)
        self.invoices_table.setSelectionBehavior(QTableWidget.SelectRows)
        self.invoices_table.setSelectionMode(QTableWidget.SingleSelection)
        self.invoices_table.setAlternatingRowColors(True)
        self.invoices_table.setHorizontalScrollBarPolicy(Qt.ScrollBarAsNeeded)
        self.invoices_table.setVerticalScrollBarPolicy(Qt.ScrollBarAsNeeded)
        self.invoices_table.setContextMenuPolicy(Qt.CustomContextMenu)
        self.invoices_table.customContextMenuRequested.connect(self._show_invoices_context_menu)
        self.invoices_table.itemSelectionChanged.connect(self.on_invoice_selection_changed)
        layout.addWidget(self.invoices_table)
        
        # Action buttons bar with icons
        actions_layout = QHBoxLayout()
        self.view_invoice_btn = QPushButton("👁️ View Invoice")
        self.view_invoice_btn.setObjectName("SecondaryButton")
        self.edit_invoice_btn = QPushButton("✏️ Edit Invoice")
        self.edit_invoice_btn.setObjectName("WarningButton")
        self.delete_invoice_btn = QPushButton("🗑️ Delete Invoice")
        self.delete_invoice_btn.setObjectName("DangerButton")
        self.print_invoice_btn = QPushButton("🖨️ Print Invoice")
        self.print_invoice_btn.setObjectName("PrintButton")
        self.close_tab_btn = QPushButton("❌ Close Tab")
        
        # Initially disable action buttons
        for btn in [self.view_invoice_btn, self.edit_invoice_btn, self.delete_invoice_btn, self.print_invoice_btn]:
            btn.setEnabled(False)
        
        self.view_invoice_btn.clicked.connect(self.view_selected_invoice)
        self.edit_invoice_btn.clicked.connect(self.edit_selected_invoice)
        self.delete_invoice_btn.clicked.connect(self.delete_selected_invoice)
        self.print_invoice_btn.clicked.connect(self.print_selected_invoice)
        self.close_tab_btn.clicked.connect(lambda: self.tabs.setCurrentIndex(0))
        
        actions_layout.addWidget(self.view_invoice_btn)
        actions_layout.addWidget(self.edit_invoice_btn)
        actions_layout.addWidget(self.delete_invoice_btn)
        actions_layout.addWidget(self.print_invoice_btn)
        actions_layout.addStretch()
        actions_layout.addWidget(self.close_tab_btn)
        
        layout.addLayout(actions_layout)

        return container
    
    def on_invoice_selection_changed(self):
        """Enable/disable action buttons based on selection."""
        has_selection = bool(self.invoices_table.selectedItems())
        for btn in [self.view_invoice_btn, self.edit_invoice_btn, self.delete_invoice_btn, self.print_invoice_btn]:
            btn.setEnabled(has_selection)
    
    def get_selected_invoice_id(self):
        """Get the SaleID of the selected invoice."""
        current_row = self.invoices_table.currentRow()
        if current_row >= 0:
            invoice_item = self.invoices_table.item(current_row, 0)
            if invoice_item:
                invoice_text = invoice_item.text()
                # Extract ID from "INV-123" format
                try:
                    return int(invoice_text.replace("INV-", ""))
                except ValueError:
                    return None
        return None
    
    def view_selected_invoice(self):
        """View the selected invoice."""
        sale_id = self.get_selected_invoice_id()
        if sale_id:
            self.view_invoice_dialog(sale_id)
    
    def edit_selected_invoice(self):
        """Edit the selected invoice."""
        sale_id = self.get_selected_invoice_id()
        if sale_id:
            self.load_invoice_for_editing(sale_id)
    
    def delete_selected_invoice(self):
        """Delete the selected invoice."""
        sale_id = self.get_selected_invoice_id()
        if sale_id:
            self.delete_invoice(sale_id)
    
    def _selected_sale_id(self):
        current_row = self.invoices_table.currentRow()
        if current_row >= 0:
            item = self.invoices_table.item(current_row, 0)
            if item:
                try:
                    return int(item.text().replace("INV-", ""))
                except Exception:
                    return None
        return None

    def _show_invoices_context_menu(self, pos):
        menu = QMenu(self)
        a_view = QAction("View", self)
        a_edit = QAction("Edit", self)
        a_delete = QAction("Delete", self)
        a_print = QAction("Print", self)
        a_view.triggered.connect(lambda: self.view_selected_invoice())
        a_edit.triggered.connect(lambda: self.edit_selected_invoice())
        a_delete.triggered.connect(lambda: self.delete_selected_invoice())
        a_print.triggered.connect(lambda: self.print_selected_invoice())
        for a in [a_view, a_edit, a_delete, a_print]:
            menu.addAction(a)
        menu.exec(self.invoices_table.mapToGlobal(pos))

    def print_selected_invoice(self):
        """Print the selected invoice."""
        sale_id = self.get_selected_invoice_id()
        if sale_id:
            self.print_preview(sale_id)
    
    def init_customer_history_tab(self):
        """Initialize the premium customer history tab."""
        container = QWidget()
        layout = QVBoxLayout(container)
        
        # Header section
        header_layout = QHBoxLayout()
        title_label = QLabel("<h2>👥 Customer Purchase History</h2>")
        title_label.setObjectName("SectionHeader")
        header_layout.addWidget(title_label)
        header_layout.addStretch()
        
        # Refresh button
        refresh_btn = QPushButton("🔄 Refresh Data")
        refresh_btn.setObjectName("SecondaryButton")
        refresh_btn.setToolTip("Refresh customer history and statistics")
        refresh_btn.clicked.connect(self.load_customer_history)
        header_layout.addWidget(refresh_btn)
        layout.addLayout(header_layout)
        
        # Customer search and selection
        search_group = QGroupBox("🔍 Search Customer")
        search_layout = QVBoxLayout(search_group)
        
        self.history_customer_search = QLineEdit()
        self.history_customer_search.setObjectName("SearchBar")
        self.history_customer_search.setPlaceholderText("Search customer by name...")
        self.history_customer_search.textChanged.connect(self.filter_customer_history)
        search_layout.addWidget(self.history_customer_search)
        
        layout.addWidget(search_group)
        
        # Customer statistics dashboard
        stats_group = QGroupBox("📈 Customer Statistics")
        stats_layout = QHBoxLayout(stats_group)
        
        self.total_customers_label = QLabel("Total Customers: 0")
        self.avg_purchase_label = QLabel("Avg Purchase: 0.00 PKR")
        self.top_customer_label = QLabel("Top Customer: N/A")
        self.recent_purchases_label = QLabel("Recent Purchases: 0")
        
        for label in [self.total_customers_label, self.avg_purchase_label, 
                     self.top_customer_label, self.recent_purchases_label]:
            label.setStyleSheet(
                "QLabel { font-size: 14px; font-weight: bold; padding: 12px; "
                "background: qlineargradient(x1: 0, y1: 0, x2: 1, y2: 0, stop: 0 #e3f2fd, stop: 1 #bbdefb); "
                "border-radius: 8px; color: #0d47a1; margin: 5px; }"
            )
            stats_layout.addWidget(label)
        
        layout.addWidget(stats_group)
        
        # Customer history table
        self.customer_history_table = QTableWidget(0, 8)
        self.customer_history_table.setHorizontalHeaderLabels([
            "Customer", "Phone", "Email", "Total Orders", "Total Spent", "Last Purchase", "Avg Order", "Actions"
        ])
        self.customer_history_table.horizontalHeader().setSectionResizeMode(QHeaderView.Stretch)
        self.customer_history_table.setEditTriggers(QTableWidget.NoEditTriggers)
        self.customer_history_table.setAlternatingRowColors(True)
        self.customer_history_table.setSelectionBehavior(QTableWidget.SelectRows)
        # Additional styling for better UX
        self.customer_history_table.setSortingEnabled(True)
        self.customer_history_table.setShowGrid(True)
        layout.addWidget(self.customer_history_table)
        
        # Load initial data
        self.load_customer_history()
        
        return container

    def add_row(self, item_data=None):
        # Add a new editable row and auto-size height to content
        row_pos = self.items_table.rowCount()
        self.items_table.insertRow(row_pos)

        combo = QComboBox()
        combo.setSizeAdjustPolicy(QComboBox.AdjustToContents)
        combo.setMinimumContentsLength(25)
        combo.setMinimumHeight(36)
        try:
            combo.view().setMinimumWidth(350)
        except Exception:
            pass
        # Populate from Inventory only
        try:
            products = self.db.cursor.execute(
                "SELECT Name, UnitPrice, MedicineID, QuantityInStock FROM Inventory ORDER BY Name"
            ).fetchall()
        except Exception:
            products = self.db.cursor.execute(
                "SELECT Name, UnitPrice, MedicineID FROM Inventory ORDER BY Name"
            ).fetchall()
        for p in products:
            data = {"price": p["UnitPrice"], "id": p["MedicineID"]}
            if "QuantityInStock" in p.keys():
                data["stock"] = p["QuantityInStock"]
            combo.addItem(p["Name"], data)
        combo.currentIndexChanged.connect(lambda: self.update_line_total(row_pos))
        self.items_table.setCellWidget(row_pos, 0, combo)

        price_label = QLabel("0.00")
        price_label.setAlignment(Qt.AlignRight | Qt.AlignVCenter)
        self.items_table.setCellWidget(row_pos, 1, price_label)

        quantity = QSpinBox(minimum=1)
        quantity.setValue(1)
        quantity.setMinimumHeight(18)
        quantity.setMaximumHeight(18)
        quantity.setStyleSheet("""
                max-height: 18px;
                background-color: #ffffff;
                border: 1px solid #e5e7eb;
                border-radius: 3px;
                color: #374151;
            }
        """)
        self.items_table.setCellWidget(row_pos, 1, price_label)

        quantity = QSpinBox(minimum=1)
        quantity.setMinimumHeight(18)
        quantity.setMaximumHeight(18)
        quantity.setStyleSheet("""
            QSpinBox {
                font-size: 14px;
                font-weight: 500;
                padding: 2px 6px;
                min-height: 18px;
                max-height: 18px;
                border: 1px solid #d1d5db;
                border-radius: 3px;
                background-color: white;
            }
            QSpinBox::up-button, QSpinBox::down-button {
                width: 14px;
                height: 14px;
                border: none;
                background-color: transparent;
            }
        """)
        quantity.valueChanged.connect(self.update_totals)
        self.items_table.setCellWidget(row_pos, 2, quantity)

        line_total = QLabel("0.00")
        line_total.setAlignment(Qt.AlignRight | Qt.AlignVCenter)
        line_total.setStyleSheet("""
            QLabel {
                font-size: 14px;
                font-weight: 600;
                padding: 2px 6px;
                min-height: 18px;
                max-height: 18px;
                background-color: #ffffff;
                border: 1px solid #e5e7eb;
                border-radius: 3px;
                color: #111827;
            }
        """)
        self.items_table.setCellWidget(row_pos, 3, line_total)

        remove_btn = QPushButton("✕")
        remove_btn.setFixedSize(18, 18)
        remove_btn.setStyleSheet("""
            QPushButton {
                font-size: 16px;
                font-weight: 600;
                line-height: 14px;
                color: #dc2626;
                background-color: #ffffff;
                border: 1px solid #ef4444;
                border-radius: 3px;
                min-height: 18px;
                max-height: 18px;
                padding: 0;
            }
            QPushButton:hover {
                background-color: #fee2e2;
                border-color: #dc2626;
            }
            QPushButton:pressed {
                background-color: #fecaca;
            }
        """)
        remove_btn.clicked.connect(
            lambda checked, r=row_pos: (
                self.items_table.removeRow(r),
                self.update_totals(),
            )
        )
        self.items_table.setCellWidget(row_pos, 4, remove_btn)

        # Set minimum row height to ensure all widgets are clearly visible
        self.items_table.setRowHeight(row_pos, 18)

        if item_data:  # For editing
            combo.setCurrentText(item_data["Name"])
            quantity.setValue(item_data["Quantity"])
            price_label.setText(f"{item_data['PriceAtSale']:.2f}")

        self.update_line_total(row_pos)
        # Auto size row height to content and keep at least 15 rows visible
        self.items_table.resizeRowsToContents()
        # Ensure minimum row height is maintained
        for i in range(self.items_table.rowCount()):
            if self.items_table.rowHeight(i) < 18:
                self.items_table.setRowHeight(i, 18)
        self.ensure_items_table_min_rows()

    def update_line_total(self, row):
        # Update line total and show helpful tooltips
        combo = self.items_table.cellWidget(row, 0)
        price_label = self.items_table.cellWidget(row, 1)
        qty_widget = self.items_table.cellWidget(row, 2)
        line_total_label = self.items_table.cellWidget(row, 3)
        if combo and combo.currentIndex() >= 0 and isinstance(combo.currentData(), dict):
            data = combo.currentData()
            if "price" in data:
                price_label.setText(f"{data['price']:.2f}")
            # Set max quantity based on stock if available
            try:
                qty_widget = self.items_table.cellWidget(row, 2)
                stock = data.get('stock', None)
                if qty_widget:
                    if stock is not None and stock >= 1:
                        qty_widget.setMaximum(int(stock))
                        if qty_widget.value() < 1:
                            qty_widget.setValue(1)
                    elif stock is not None and stock < 1:
                        qty_widget.setMinimum(0)
                        qty_widget.setMaximum(0)
                        qty_widget.setValue(0)
                        qty_widget.setToolTip("Out of stock")
            except Exception:
                pass
            # Tooltip with details
            try:
                tooltip = f"Name: {combo.currentText()}\nPrice: {data.get('price', 0):.2f}"
                if 'stock' in data:
                    tooltip += f"\nIn Stock: {data['stock']}"
                combo.setToolTip(tooltip)
                price_label.setToolTip(tooltip)
            except Exception:
                pass
        # Update line total
        try:
            price = float(price_label.text())
            qty = qty_widget.value() if qty_widget else 0
            line_total_label.setText(f"{price * qty:.2f}")
        except Exception:
            pass
        self.update_totals()

    def update_totals(self):
        # Recalculate totals with global discount/tax and remaining due
        subtotal = 0.0
        for row in range(self.items_table.rowCount()):
            try:
                price = float(self.items_table.cellWidget(row, 1).text())
                quantity = self.items_table.cellWidget(row, 2).value()
                subtotal += price * quantity
                # Update line total cell if not already
                self.items_table.cellWidget(row, 3).setText(f"{price * quantity:.2f}")
            except Exception:
                continue
        discount_amount = float(self.discount_amount_input.value()) if hasattr(self, 'discount_amount_input') else 0.0
        tax_amount = float(self.tax_amount_input.value()) if hasattr(self, 'tax_amount_input') else 0.0
        grand_total = subtotal - discount_amount + tax_amount
        # Auto-sync paid with grand total until user overrides
        if not hasattr(self, 'paid_auto'):
            self.paid_auto = True
        if self.paid_auto and hasattr(self, 'paid_amount_input'):
            try:
                self.paid_amount_input.blockSignals(True)
                self.paid_amount_input.setValue(grand_total)
            finally:
                self.paid_amount_input.blockSignals(False)
        paid = float(self.paid_amount_input.value()) if hasattr(self, 'paid_amount_input') else 0.0
        remaining = max(0.0, grand_total - paid)

        self.subtotal_label.setText(f"{subtotal:.2f} PKR")
        if hasattr(self, 'total_discount_label'):
            self.total_discount_label.setText(f"{discount_amount:.2f} PKR")
        if hasattr(self, 'total_tax_label'):
            self.total_tax_label.setText(f"{tax_amount:.2f} PKR")
        self.grand_total_label.setText(f"<b>{grand_total:.2f} PKR</b>")
        if hasattr(self, 'remaining_label'):
            self.remaining_label.setText(f"{remaining:.2f} PKR")

    def _on_paid_changed(self):
        # Mark that user has manually adjusted paid amount
        self.paid_auto = False
        self.update_totals()

    def clear_form(self):
        # Reset for new invoice
        self.editing_sale_id = None
        self.customer_name_input.clear()
        self.invoice_number_label.setText(self.generate_invoice_number())
        self.items_table.setRowCount(0)
        self.payment_method_combo.setCurrentIndex(0)
        self.status_combo.setCurrentIndex(0)
        # Only one empty row by default
        self.add_row()
        self.update_totals()
        self.items_table.resizeRowsToContents()
        self.ensure_items_table_min_rows()

    def generate_invoice_number(self):
        # ... (No changes) ...
        count = (
            self.db.cursor.execute("SELECT COUNT(SaleID) FROM Sales").fetchone()[0] + 1
        )
        return f"INV-{QDate.currentDate().toString('yyyyMMdd')}-{count:04d}"

    def save_invoice(self):
        # ... (No changes) ...
        if self.editing_sale_id:
            self.update_invoice()
        else:
            self.create_invoice()

    def gather_form_data(self, allow_empty=False):
        """Gather all form data for invoice creation/updating."""
        customer_name = self.customer_name_input.text().strip()
        if not customer_name:
            if allow_empty:
                customer_name = "Walk-in Customer"
            else:
                QMessageBox.warning(self, "⚠️ Input Required", "👥 Customer name is required!\n\nPlease enter a customer name or select an existing customer.")
                return None
        
        # Save customer data to customers table if it's a new customer
        if not self.use_existing_customer_cb.isChecked() and getattr(self, 'save_new_customer_cb', None) and self.save_new_customer_cb.isChecked():
            phone = self.customer_phone_input.text().strip()
            email = self.customer_email_input.text().strip()
            address = self.customer_address_input.toPlainText().strip()
            self.save_customer_data(customer_name, phone, email, address)
        
        items = []
        for row in range(self.items_table.rowCount()):
            combo = self.items_table.cellWidget(row, 0)
            quantity_widget = self.items_table.cellWidget(row, 2)
            if combo and combo.currentIndex() >= 0 and quantity_widget.value() > 0:
                product_data = combo.currentData()
                if not product_data:
                    continue
                items.append({
                    "medicine_id": product_data["id"],
                    "name": combo.currentText(),
                    "price": product_data["price"],
                    "quantity": quantity_widget.value()
                })
        
        if not items and not allow_empty:
            QMessageBox.warning(self, "⚠️ Items Required", "📦 At least one item is required!\n\nPlease add products to the invoice before saving.")
            return None
        
        # Calculate totals with global discount/tax
        subtotal = sum(item["price"] * item["quantity"] for item in items)
        discount_amount = self.discount_amount_input.value() if hasattr(self, 'discount_amount_input') else 0.0
        tax_amount = self.tax_amount_input.value() if hasattr(self, 'tax_amount_input') else 0.0
        paid_amount = self.paid_amount_input.value() if hasattr(self, 'paid_amount_input') else 0.0
        grand_total = subtotal - discount_amount + tax_amount
        remaining = max(0.0, grand_total - paid_amount)
        
        return {
            "customer_name": customer_name,
            "items": items,
            "subtotal": subtotal,
            "discount_amount": discount_amount,
            "tax_amount": tax_amount,
            "total_amount": grand_total,
            "paid_amount": paid_amount,
            "balance_due": remaining,
            "status": self.status_combo.currentData() or self.status_combo.currentText(),
            "payment_method": self.payment_method_combo.currentData() or self.payment_method_combo.currentText(),
            "notes": self.notes_edit.toPlainText(),
            "invoice_date": self.invoice_date_edit.text()
        }

    def create_invoice(self):
        """Create a new invoice and save to database."""
        data = self.gather_form_data()
        if not data:
            return

        try:
            cursor = self.db.cursor
            
            # Check stock availability first
            for item in data["items"]:
                current_stock = cursor.execute(
                    "SELECT QuantityInStock FROM Inventory WHERE MedicineID=?",
                    (item["medicine_id"],)
                ).fetchone()
                
                if not current_stock or current_stock["QuantityInStock"] < item["quantity"]:
                    available_qty = current_stock['QuantityInStock'] if current_stock else 0
                    QMessageBox.warning(
                        self, "⚠️ Stock Alert", 
                        f"📦 Insufficient stock for '{item['name']}'\n\n"
                        f"🔢 Available: {available_qty} units\n"
                        f"🔴 Required: {item['quantity']} units\n\n"
                        f"Please reduce the quantity or restock the item."
                    )
                    return
            
            # Create the sale record
            cursor.execute(
                "INSERT INTO Sales (CustomerName, TotalAmount, SaleDate, Status, PaymentMethod, Notes, DiscountAmount, TaxAmount, PaymentReceived, BalanceDue) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)",
                (
                    data["customer_name"],
                    data["total_amount"],
                    data["invoice_date"],
                    data["status"],
                    data["payment_method"],
                    data["notes"],
                    data.get("discount_amount", 0.0),
                    data.get("tax_amount", 0.0),
                    data.get("paid_amount", 0.0),
                    data.get("balance_due", 0.0),
                ),
            )
            sale_id = cursor.lastrowid

            # Insert sale items and update inventory
            for item in data["items"]:
                # Insert sale item
                cursor.execute(
                    "INSERT INTO SaleItems (SaleID, MedicineID, Quantity, PriceAtSale, DiscountPercentage, TaxPercentage) VALUES (?, ?, ?, ?, ?, ?)",
                    (
                        sale_id,
                        item["medicine_id"],
                        item["quantity"],
                        item["price"],
                        0,
                        0,
                    )
                )
                
                # Update inventory stock
                cursor.execute(
                    "UPDATE Inventory SET QuantityInStock = QuantityInStock - ? WHERE MedicineID = ?",
                    (item["quantity"], item["medicine_id"])
                )

            self.db.conn.commit()
            
            QMessageBox.information(
                self, "✅ Success!", 
                f"🎉 Invoice {self.invoice_number_label.text()} created successfully!\n\n"
                f"💰 Total Amount: {data['total_amount']:.2f} PKR\n"
                f"👥 Customer: {data['customer_name']}"
            )
            self.clear_form()
            self.load_invoices()  # Refresh the invoice list
            
        except Exception as e:
            self.db.conn.rollback()
            QMessageBox.critical(self, "Error", f"Failed to create invoice: {str(e)}")

    def update_invoice(self):
        """Update an existing invoice."""
        data = self.gather_form_data()
        if not data:
            return

        try:
            cursor = self.db.cursor
            
            # First, revert the stock changes from the original invoice
            old_items = cursor.execute(
                "SELECT MedicineID, Quantity FROM SaleItems WHERE SaleID=?",
                (self.editing_sale_id,)
            ).fetchall()
            
            for old_item in old_items:
                cursor.execute(
                    "UPDATE Inventory SET QuantityInStock = QuantityInStock + ? WHERE MedicineID = ?",
                    (old_item["Quantity"], old_item["MedicineID"])
                )
            
            # Check if we have enough stock for the new quantities
            for item in data["items"]:
                current_stock = cursor.execute(
                    "SELECT QuantityInStock FROM Inventory WHERE MedicineID=?",
                    (item["medicine_id"],)
                ).fetchone()
                
                if not current_stock or current_stock["QuantityInStock"] < item["quantity"]:
                    # Revert the stock we just added back
                    for old_item in old_items:
                        cursor.execute(
                            "UPDATE Inventory SET QuantityInStock = QuantityInStock - ? WHERE MedicineID = ?",
                            (old_item["Quantity"], old_item["MedicineID"])
                        )
                    QMessageBox.warning(
                        self, "Stock Error", 
                        f"Insufficient stock for {item['name']}. Available: {current_stock['QuantityInStock'] if current_stock else 0}, Required: {item['quantity']}"
                    )
                    return
            
            # Update the sales record
            cursor.execute(
                "UPDATE Sales SET CustomerName=?, TotalAmount=?, SaleDate=?, Status=?, PaymentMethod=?, Notes=?, DiscountAmount=?, TaxAmount=?, PaymentReceived=?, BalanceDue=? WHERE SaleID=?",
                (
                    data["customer_name"],
                    data["total_amount"],
                    data["invoice_date"],
                    data["status"],
                    data["payment_method"],
                    data["notes"],
                    data.get("discount_amount", 0.0),
                    data.get("tax_amount", 0.0),
                    data.get("paid_amount", 0.0),
                    data.get("balance_due", 0.0),
                    self.editing_sale_id,
                ),
            )

            # Delete old sale items
            cursor.execute("DELETE FROM SaleItems WHERE SaleID=?", (self.editing_sale_id,))
            
            # Insert new sale items and update inventory
            for item in data["items"]:
                cursor.execute(
                    "INSERT INTO SaleItems (SaleID, MedicineID, Quantity, PriceAtSale, DiscountPercentage, TaxPercentage) VALUES (?, ?, ?, ?, ?, ?)",
                    (
                        self.editing_sale_id,
                        item["medicine_id"],
                        item["quantity"],
                        item["price"],
                        0,
                        0,
                    )
                )
                
                # Subtract the new quantities from inventory
                cursor.execute(
                    "UPDATE Inventory SET QuantityInStock = QuantityInStock - ? WHERE MedicineID = ?",
                    (item["quantity"], item["medicine_id"])
                )

            self.db.conn.commit()
            
            QMessageBox.information(self, "Success", f"Invoice updated successfully!")
            self.clear_form()
            self.load_invoices()  # Refresh the invoice list
            
        except Exception as e:
            self.db.conn.rollback()
            QMessageBox.critical(self, "Error", f"Failed to update invoice: {str(e)}")

    def show_loading_message(self, message="Loading..."):
        """Show a temporary loading message to the user."""
        if hasattr(self, 'statusBar'):
            self.statusBar().showMessage(f"🔄 {message}", 3000)
    
    def load_invoices(self):
        # --- Updated to show status and dashboard data ---
        self.show_loading_message("Loading invoices and updating dashboard...")
        search_text = self.search_input.text().strip() if hasattr(self, 'search_input') else ""
        query = "SELECT SaleID, CustomerName, SaleDate, TotalAmount, Status FROM Sales WHERE CustomerName LIKE ? OR SaleID LIKE ? ORDER BY SaleID DESC"
        invoices = self.db.cursor.execute(
            query, (f"%{search_text}%", f"%{search_text}%")
        ).fetchall()

        # Update dashboard
        total_sales = sum(inv["TotalAmount"] for inv in invoices)
        paid_count = sum(1 for inv in invoices if dict(inv).get("Status") == "Paid")
        
        # Update dashboard labels if they exist
        if hasattr(self, 'total_invoices_label'):
            self.total_invoices_label.setText(f"Total Invoices: {len(invoices)}")
            self.total_sales_label.setText(f"Total Sales: {total_sales:.2f} PKR")
            self.paid_invoices_label.setText(f"Paid: {paid_count}")
            self.unpaid_invoices_label.setText(f"Unpaid: {len(invoices) - paid_count}")
        # Optional external dashboard update
        if 'DASHBOARD_AVAILABLE' in globals() and DASHBOARD_AVAILABLE:
            try:
                update_invoice_kpis({
                    'total_invoices': len(invoices),
                    'total_sales': float(total_sales),
                    'paid_count': int(paid_count),
                    'unpaid_count': int(len(invoices) - paid_count),
                })
            except Exception:
                pass

        if hasattr(self, 'invoices_table'):
            self.invoices_table.setRowCount(0)
        
        for inv in invoices if hasattr(self, 'invoices_table') else []:
            row_pos = self.invoices_table.rowCount()
            self.invoices_table.insertRow(row_pos)
            self.invoices_table.setItem(
                row_pos, 0, QTableWidgetItem(f"INV-{inv['SaleID']}")
            )
            self.invoices_table.setItem(
                row_pos, 1, QTableWidgetItem(inv["CustomerName"])
            )
            self.invoices_table.setItem(row_pos, 2, QTableWidgetItem(inv["SaleDate"]))
            self.invoices_table.setItem(
                row_pos, 3, QTableWidgetItem(f"{inv['TotalAmount']:.2f} PKR")
            )

            status_item = QTableWidgetItem(dict(inv).get("Status", "Unpaid"))
            status = dict(inv).get("Status", "Unpaid")
            # Conditional formatting controlled by settings (default: on)
            try:
                fmt_on = self.db.cursor.execute(
                    "SELECT Value FROM Settings WHERE Key='ui_color_paid_unpaid'"
                ).fetchone()
                fmt_on = (fmt_on and str(fmt_on[0]).lower() in ('1','true','yes','on')) or True
            except Exception:
                fmt_on = True
            if fmt_on:
                if status == "Paid":
                    status_item.setForeground(Qt.GlobalColor.darkGreen)
                elif status == "Unpaid":
                    status_item.setForeground(Qt.GlobalColor.darkRed)
            self.invoices_table.setItem(row_pos, 4, status_item)

    def load_invoice_for_editing(self, sale_id):
        """Load an invoice for editing in the create/edit tab."""
        try:
            # Get sale details
            sale = self.db.cursor.execute(
                "SELECT * FROM Sales WHERE SaleID=?", (sale_id,)
            ).fetchone()
            
            if not sale:
                QMessageBox.warning(self, "Error", "Invoice not found!")
                return
            
            # Get sale items with product details
            sale_items = self.db.cursor.execute(
                """
                SELECT si.*, inv.Name 
                FROM SaleItems si 
                JOIN Inventory inv ON si.MedicineID = inv.MedicineID 
                WHERE si.SaleID=?
                """, (sale_id,)
            ).fetchall()
            
            # Set editing mode
            self.editing_sale_id = sale_id
            
            # Load basic sale info
            self.customer_name_input.setText(sale["CustomerName"])
            self.invoice_number_label.setText(f"INV-{sale_id}")
            self.invoice_date_edit.setText(sale["SaleDate"])
            
            # Set status and payment method (with fallback for older databases)
            sale_dict = dict(sale)
            status = sale_dict.get("Status", "Unpaid")
            status_index = self.status_combo.findData(status)
            if status_index >= 0:
                self.status_combo.setCurrentIndex(status_index)
            
            payment_method = sale_dict.get("PaymentMethod", "Cash")
            payment_index = self.payment_method_combo.findData(payment_method)
            if payment_index >= 0:
                self.payment_method_combo.setCurrentIndex(payment_index)
            
            # Set notes if available
            notes = sale_dict.get("Notes", "")
            if notes:
                self.notes_edit.setPlainText(notes)
            
            # Clear existing rows
            self.items_table.setRowCount(0)
            
            # Load sale items (match 5-column simplified table: Product | Price | Qty | Line Total | Remove)
            for item in sale_items:
                row_pos = self.items_table.rowCount()
                self.items_table.insertRow(row_pos)
                
                # Product combo
                combo = QComboBox()
                try:
                    products = self.db.cursor.execute(
                        "SELECT Name, UnitPrice, MedicineID, QuantityInStock FROM Inventory ORDER BY Name"
                    ).fetchall()
                except Exception:
                    products = self.db.cursor.execute(
                        "SELECT Name, UnitPrice, MedicineID FROM Inventory ORDER BY Name"
                    ).fetchall()
                for p in products:
                    data = {"price": p["UnitPrice"], "id": p["MedicineID"]}
                    if "QuantityInStock" in p.keys():
                        data["stock"] = p["QuantityInStock"]
                    combo.addItem(p["Name"], data)
                
                # Set current product
                product_index = combo.findText(item["Name"])
                if product_index >= 0:
                    combo.setCurrentIndex(product_index)
                
                combo.currentIndexChanged.connect(lambda idx, r=row_pos: self.update_line_total(r))
                self.items_table.setCellWidget(row_pos, 0, combo)
                
                # Price label
                price_label = QLabel(f"{item['PriceAtSale']:.2f}")
                price_label.setAlignment(Qt.AlignRight | Qt.AlignVCenter)
                self.items_table.setCellWidget(row_pos, 1, price_label)
                
                # Quantity
                quantity = QSpinBox(minimum=1)
                quantity.setValue(item["Quantity"])
                quantity.valueChanged.connect(self.update_totals)
                self.items_table.setCellWidget(row_pos, 2, quantity)
                
                # Line total
                line_total = QLabel("0.00")
                line_total.setAlignment(Qt.AlignRight | Qt.AlignVCenter)
                self.items_table.setCellWidget(row_pos, 3, line_total)
                
                # Remove button
                remove_btn = QPushButton("✕")
                remove_btn.setFixedSize(18, 18)
                remove_btn.setStyleSheet("font-weight: bold; color: red;")
                remove_btn.clicked.connect(
                    lambda checked, r=row_pos: (
                        self.items_table.removeRow(r),
                        self.update_totals(),
                    )
                )
                self.items_table.setCellWidget(row_pos, 4, remove_btn)
            
            # Update totals, auto-size rows, and switch to edit tab
            self.update_totals()
            self.items_table.resizeRowsToContents()
            self.ensure_items_table_min_rows()
            self.tabs.setCurrentIndex(0)  # Switch to create/edit tab
            
            QMessageBox.information(self, "Loaded", f"Invoice INV-{sale_id} loaded for editing.")
            
        except Exception as e:
            QMessageBox.critical(self, "Error", f"Failed to load invoice for editing: {str(e)}")

    def delete_invoice(self, sale_id):
        """Delete an invoice and restore stock."""
        reply = QMessageBox.question(
            self, "Confirm Delete", 
            f"Are you sure you want to delete Invoice INV-{sale_id}?\nThis action cannot be undone.",
            QMessageBox.Yes | QMessageBox.No, 
            QMessageBox.No
        )
        
        if reply != QMessageBox.Yes:
            return
        
        try:
            cursor = self.db.cursor
            
            # First, restore stock from the sale items
            sale_items = cursor.execute(
                "SELECT MedicineID, Quantity FROM SaleItems WHERE SaleID=?",
                (sale_id,)
            ).fetchall()
            
            for item in sale_items:
                cursor.execute(
                    "UPDATE Inventory SET QuantityInStock = QuantityInStock + ? WHERE MedicineID = ?",
                    (item["Quantity"], item["MedicineID"])
                )
            
            # Delete sale items first (foreign key constraint)
            cursor.execute("DELETE FROM SaleItems WHERE SaleID=?", (sale_id,))
            
            # Delete the sale record
            cursor.execute("DELETE FROM Sales WHERE SaleID=?", (sale_id,))
            
            self.db.conn.commit()
            
            QMessageBox.information(self, "Success", f"Invoice INV-{sale_id} deleted successfully!")
            self.load_invoices()  # Refresh the invoice list
            
        except Exception as e:
            self.db.conn.rollback()
            QMessageBox.critical(self, "Error", f"Failed to delete invoice: {str(e)}")

    # ------------------------
    # Print and Export
    # ------------------------
    def get_invoice_html(self, sale_id=None, allow_empty=False):
        """Generate HTML content for invoice printing/viewing."""
        logo_base64, watermark_base64 = "", ""
        if os.path.exists(LOGO_PATH):
            with open(LOGO_PATH, "rb") as f:
                img_data = base64.b64encode(f.read()).decode("utf-8")
                logo_base64 = watermark_base64 = img_data

        # If sale_id is provided, get data from database, otherwise use current form data
        if sale_id:
            try:
                cursor = self.db.cursor
                sale = cursor.execute(
                    "SELECT * FROM Sales WHERE SaleID=?", (sale_id,)
                ).fetchone()
                
                if not sale:
                    QMessageBox.warning(self, "Error", "Invoice not found!")
                    return None
                
                sale_items = cursor.execute(
                    """
                    SELECT si.*, inv.Name 
                    FROM SaleItems si 
                    JOIN Inventory inv ON si.MedicineID = inv.MedicineID 
                    WHERE si.SaleID=?
                    """, (sale_id,)
                ).fetchall()
                
                sale_dict = dict(sale)
                customer_name = sale["CustomerName"]
                invoice_number = f"INV-{sale_id}"
                invoice_date = sale["SaleDate"]
                status = sale_dict.get("Status", "Unpaid")
                payment_method = sale_dict.get("PaymentMethod", "Cash")
                notes = sale_dict.get("Notes", "")
                
                items_html = ""
                subtotal = 0
                total_discount = 0
                total_tax = 0
                
                for item in sale_items:
                    base_amount = item["PriceAtSale"] * item["Quantity"]
                    discount_amount = base_amount * (item["DiscountPercentage"] / 100)
                    tax_amount = (base_amount - discount_amount) * (item["TaxPercentage"] / 100)
                    line_total = base_amount - discount_amount + tax_amount
                    
                    subtotal += base_amount
                    total_discount += discount_amount
                    total_tax += tax_amount
                    
                    items_html += f"""
                    <tr>
                        <td>{item['Name']}</td>
                        <td style=\"text-align: right;\">{item['PriceAtSale']:.2f}</td>
                        <td style=\"text-align: center;\">{item['Quantity']}</td>
                        <td style=\"text-align: right;\">{base_amount:.2f}</td>
                    </tr>"""
                
                # Get global discount/tax from database if available
                global_discount = sale_dict.get("DiscountAmount", 0.0)
                global_tax = sale_dict.get("TaxAmount", 0.0)
                grand_total = subtotal - global_discount + global_tax
                paid_amount = sale_dict.get("PaymentReceived", 0.0)
                balance_due = sale_dict.get("BalanceDue", grand_total - paid_amount)
                
                # Override with global values if available
                total_discount = global_discount
                total_tax = global_tax
                
            except Exception as e:
                QMessageBox.critical(self, "Error", f"Failed to get invoice data: {str(e)}")
                return None
        else:
            # Use current form data
            data = self.gather_form_data(allow_empty=allow_empty)
            if not data:
                return None
            
            customer_name = data["customer_name"]
            invoice_number = self.invoice_number_label.text()
            invoice_date = data["invoice_date"]
            status = data["status"]
            payment_method = data["payment_method"]
            notes = data["notes"]
            
            items_html = ""
            for item in data["items"]:
                base_amount = item["price"] * item["quantity"]
                items_html += f"""
                <tr>
                    <td>{item['name']}</td>
                    <td style=\"text-align: right;\">{item['price']:.2f}</td>
                    <td style=\"text-align: center;\">{item['quantity']}</td>
                    <td style=\"text-align: right;\">{base_amount:.2f}</td>
                </tr>"""
            
            subtotal = data["subtotal"]
            total_discount = data.get("discount_amount", 0.0)
            total_tax = data.get("tax_amount", 0.0)
            grand_total = data["total_amount"]
            paid_amount = data.get("paid_amount", 0.0)
            balance_due = data.get("balance_due", grand_total)

        html = f"""
        <html>
        <head>
            <style>
                body {{ 
                    font-family: Arial, sans-serif; 
                    position: relative; 
                    margin: 40px;
                    line-height: 1.4;
                }} 
                .watermark {{
                    position: fixed; top: 50%; left: 50%;
                    transform: translate(-50%, -50%);
                    z-index: -1; opacity: 0.06;
                    background-image: url('data:image/png;base64,{watermark_base64}');
                    background-repeat: no-repeat;
                    background-position: center;
                    width: 100%; height: 100%;
                }}
                .header {{
                    display: flex;
                    justify-content: space-between;
                    margin-bottom: 30px;
                    border-bottom: 2px solid #004080;
                    padding-bottom: 20px;
                }}
                .logo {{
                    max-width: 150px;
                    height: auto;
                }}
                .company-info h2 {{
                    color: #004080;
                    margin: 0;
                }}
                .invoice-title {{
                    font-size: 36px;
                    font-weight: bold;
                    color: #004080;
                    text-align: right;
                }}
                .info-section {{
                    display: flex;
                    justify-content: space-between;
                    margin-bottom: 30px;
                }}
                .bill-to, .invoice-details {{
                    flex: 1;
                }}
                .bill-to h3, .invoice-details h3 {{
                    color: #004080;
                    margin-bottom: 10px;
                    border-bottom: 1px solid #ccc;
                    padding-bottom: 5px;
                }}
                table {{
                    width: 100%;
                    border-collapse: collapse;
                    margin-bottom: 30px;
                }}
                th, td {{
                    padding: 12px;
                    text-align: left;
                    border-bottom: 1px solid #ddd;
                }}
                th {{
                    background-color: #f8f9fa;
                    font-weight: bold;
                    color: #004080;
                }}
                .totals {{
                    float: right;
                    width: 300px;
                    margin-bottom: 30px;
                }}
                .totals table {{
                    margin-bottom: 0;
                }}
                .grand-total {{
                    font-size: 18px;
                    font-weight: bold;
                    background-color: #004080;
                    color: white;
                }}
                .notes {{
                    clear: both;
                    margin-top: 30px;
                    padding: 15px;
                    background-color: #f8f9fa;
                    border-left: 4px solid #004080;
                }}
                .footer {{
                    text-align: center;
                    margin-top: 50px;
                    font-size: 12px;
                    color: #666;
                }}
            </style>
        </head>
        <body>
            <div class="watermark"></div>
            
            <div class="header">
                <div class="company-info">
                    {f'<img src="data:image/png;base64,{logo_base64}" class="logo" alt="Logo">' if logo_base64 else ''}
                    <h2>{self.pharmacy_settings.get('pharmacy_name', 'My Pharmacy')}</h2>
                    <p>{self.pharmacy_settings.get('pharmacy_address', '123 Main Street')}</p>
                    <p><strong>Phone:</strong> {self.pharmacy_settings.get('pharmacy_contact', '555-1234')}</p>
                </div>
                <div class="invoice-title">INVOICE</div>
            </div>
            
            <div class="info-section">
                <div class="bill-to">
                    <h3>BILL TO:</h3>
                    <p><strong>{customer_name}</strong></p>
                </div>
                <div class="invoice-details">
                    <h3>INVOICE DETAILS:</h3>
                    <p><strong>Invoice #:</strong> {invoice_number}</p>
                    <p><strong>Date:</strong> {invoice_date}</p>
                    <p><strong>Status:</strong> <span style="color: {'green' if status == 'Paid' else 'orange'}">{status}</span></p>
                    <p><strong>Payment Method:</strong> {payment_method}</p>
                </div>
            </div>
            
            <table>
                <thead>
                    <tr>
                        <th>Product</th>
                        <th>Price</th>
                        <th>Qty</th>
                        <th>Line Total</th>
                    </tr>
                </thead>
                <tbody>
                    {items_html}
                </tbody>
            </table>
            
            <div class="totals">
                <table>
                    <tr>
                        <td><strong>Subtotal:</strong></td>
                        <td style="text-align: right;">{subtotal:.2f} PKR</td>
                    </tr>
                    <tr>
                        <td><strong>Discount:</strong></td>
                        <td style="text-align: right;">-{total_discount:.2f} PKR</td>
                    </tr>
                    <tr>
                        <td><strong>Tax:</strong></td>
                        <td style="text-align: right;">{total_tax:.2f} PKR</td>
                    </tr>
                    <tr class="grand-total">
                        <td><strong>GRAND TOTAL:</strong></td>
                        <td style="text-align: right;"><strong>{grand_total:.2f} PKR</strong></td>
                    </tr>
                    <tr>
                        <td><strong>Paid:</strong></td>
                        <td style="text-align: right;">{paid_amount:.2f} PKR</td>
                    </tr>
                    <tr>
                        <td><strong>Remaining:</strong></td>
                        <td style="text-align: right;">{balance_due:.2f} PKR</td>
                    </tr>
                </table>
            </div>
            
            {f'<div class="notes"><h3>Notes:</h3><p>{notes}</p></div>' if notes else ''}
            
            <div class="footer">
                <p>Thank you for your business!</p>
                <p>Generated on {QDate.currentDate().toString('yyyy-MM-dd')}</p>
            </div>
        </body>
        </html>"""
        return html

    def populate_product_combo(self, combo: QComboBox):
        """Fill a product combo with inventory and an 'Add New' option."""
        combo.clear()
        try:
            products = self.db.cursor.execute(
                "SELECT Name, UnitPrice, MedicineID, QuantityInStock FROM Inventory ORDER BY Name"
            ).fetchall()
        except Exception:
            products = self.db.cursor.execute(
                "SELECT Name, UnitPrice, MedicineID FROM Inventory ORDER BY Name"
            ).fetchall()
        for p in products:
            data = {"price": p["UnitPrice"], "id": p["MedicineID"]}
            if "QuantityInStock" in p.keys():
                data["stock"] = p["QuantityInStock"]
            combo.addItem(p["Name"], data)
        combo.addItem("➕ Add New Medicine...", {"add_new": True})

    def on_product_changed(self, row):
        combo = self.items_table.cellWidget(row, 0)
        if not combo:
            return
        data = combo.currentData()
        if isinstance(data, dict) and data.get("add_new"):
            # Open dialog and insert
            new_product = self.open_add_medicine_dialog()
            # Re-populate and select newly added product
            self.populate_product_combo(combo)
            if new_product:
                idx = combo.findText(new_product.get("Name", ""))
                if idx >= 0:
                    combo.setCurrentIndex(idx)
            else:
                if combo.count() > 0:
                    combo.setCurrentIndex(0)
        # Update totals and tooltips
        self.update_line_total(row)
        self.items_table.resizeRowsToContents()
        self.ensure_items_table_min_rows()

    def open_add_medicine_dialog(self):
        dlg = AddMedicineDialog(self)
        if dlg.exec() == QDialog.Accepted:
            vals = dlg.values()
            if not vals["name"]:
                QMessageBox.warning(self, "Input", "Medicine name is required")
                return None
            try:
                return self.insert_medicine_and_fetch(vals["name"], vals["price"], vals["stock"])
            except Exception as e:
                QMessageBox.critical(self, "Error", f"Failed to add medicine: {str(e)}")
                return None
        return None

    def insert_medicine_and_fetch(self, name, price, stock):
        """Insert medicine into Inventory and return the created record as dict."""
        cur = self.db.cursor
        # Determine if QuantityInStock exists
        has_stock = False
        try:
            cols = [c[1] for c in cur.execute("PRAGMA table_info(Inventory)").fetchall()]
            has_stock = "QuantityInStock" in cols
        except Exception:
            pass
        if has_stock:
            cur.execute(
                "INSERT INTO Inventory (Name, UnitPrice, QuantityInStock) VALUES (?, ?, ?)",
                (name, price, stock),
            )
        else:
            cur.execute(
                "INSERT INTO Inventory (Name, UnitPrice) VALUES (?, ?)", (name, price)
            )
        self.db.conn.commit()
        med_id = cur.lastrowid
        # Fetch back
        try:
            row = cur.execute(
                "SELECT Name, UnitPrice, MedicineID, QuantityInStock FROM Inventory WHERE MedicineID=?",
                (med_id,),
            ).fetchone()
        except Exception:
            row = cur.execute(
                "SELECT Name, UnitPrice, MedicineID FROM Inventory WHERE MedicineID=?",
                (med_id,),
            ).fetchone()
        return dict(row)

    def show_returns_dialog(self):
        """Open the returns processing dialog."""
        from returns_dialog import ReturnsDialog
        try:
            dialog = ReturnsDialog(self.db, self)
            dialog.exec()
        except Exception as e:
            QMessageBox.critical(self, "Error", f"Failed to open returns dialog: {str(e)}")

    def ensure_items_table_min_rows(self, min_rows: int = 15):
        """Ensure the items table is tall enough to show at least min_rows based on current row heights."""
        try:
            header_h = self.items_table.horizontalHeader().height()
            # Compact row height for professional dense layout
            avg_row_h = 18
            min_height = int(header_h + (avg_row_h * min_rows) + (self.items_table.frameWidth() * 2))
            self.items_table.setMinimumHeight(min_height)
        except Exception:
            pass

    def _get_page_pixel_size(self, printer):
        """Return (width, height) of the printable area in pixels across PySide6 variants."""
        # Try the different API signatures safely
        try:
            r = printer.pageRect(QPrinter.DevicePixel)
            return r.width(), r.height()
        except Exception:
            try:
                r = printer.pageRect()
                return r.width(), r.height()
            except Exception:
                try:
                    rect = printer.pageLayout().paintRectPixels(printer.resolution())
                    return rect.width(), rect.height()
                except Exception:
                    # Fallback to A4 at 96 DPI
                    return int(8.27 * 96), int(11.69 * 96)

    def render_invoice_with_watermark(self, printer, html):
        """Render invoice HTML to the given printer with a faint centered watermark (logo), single page."""
        try:
            doc = QTextDocument()
            doc.setHtml(html)

            # Match document size to printer's page rect
            width, height = self._get_page_pixel_size(printer)
            doc.setPageSize(QSizeF(width, height))

            painter = QPainter(printer)

            # Draw watermark (logo) centered with low opacity
            try:
                wm = QPixmap(LOGO_PATH)
                if not wm.isNull():
                    scaled = wm.scaled(width, height, Qt.KeepAspectRatio, Qt.SmoothTransformation)
                    painter.setOpacity(0.06)
                    painter.drawPixmap((width - scaled.width()) // 2,
                                       (height - scaled.height()) // 2,
                                       scaled)
                    painter.setOpacity(1.0)
            except Exception:
                pass

            # Draw the document content
            doc.drawContents(painter, QRectF(0, 0, width, height))
            painter.end()
        except Exception as e:
            QMessageBox.critical(self, "Print Error", f"Failed to render invoice: {str(e)}")

    def render_invoice_with_watermark_paginated(self, printer, html):
        """Render multi-page invoice with watermark on each page."""
        try:
            doc = QTextDocument()
            doc.setHtml(html)

            width, height = self._get_page_pixel_size(printer)
            doc.setPageSize(QSizeF(width, height))

            total_size = doc.documentLayout().documentSize()
            page_height = height
            page_width = width
            page_count = max(1, math.ceil(total_size.height() / page_height))

            painter = QPainter(printer)

            for page in range(page_count):
                if page > 0:
                    printer.newPage()

                # Watermark per page
                try:
                    wm = QPixmap(LOGO_PATH)
                    if not wm.isNull():
                        scaled = wm.scaled(width, height, Qt.KeepAspectRatio, Qt.SmoothTransformation)
                        painter.setOpacity(0.06)
                        painter.drawPixmap((page_width - scaled.width()) // 2,
                                           (page_height - scaled.height()) // 2,
                                           scaled)
                        painter.setOpacity(1.0)
                except Exception:
                    pass

                # Draw the slice of the document corresponding to this page
                top = page * page_height
                doc.drawContents(painter, QRectF(0, top, page_width, page_height))

            painter.end()
        except Exception as e:
            QMessageBox.critical(self, "Print Error", f"Failed to render paginated invoice: {str(e)}")

    def view_invoice_dialog(self, sale_id):
        html = self.get_invoice_html(sale_id)
        if html:
            dialog = InvoiceViewerDialog(html, self)
            dialog.exec()

    def print_preview(self, sale_id=None):
        """Show print preview dialog for the invoice."""
        try:
            # Determine which sale_id to use
            target_sale_id = sale_id if sale_id else self.editing_sale_id
            
            # Generate HTML content for preview
            html = self.get_invoice_html(target_sale_id, allow_empty=True)
            if not html:
                QMessageBox.warning(self, "Preview Error", "❌ No invoice data to preview. Please add items and customer information.")
                return
        except Exception as e:
            QMessageBox.critical(self, "Preview Error", f"❌ Failed to generate preview: {str(e)}")
            return
        
        try:
            # Create printer with enhanced settings for better preview
            printer = QPrinter(QPrinter.HighResolution)
            printer.setPageSize(QPageSize(QPageSize.A4))
            printer.setPageMargins(QMarginsF(15, 15, 15, 15), QPageLayout.Millimeter)
            printer.setResolution(300)  # Higher resolution for better quality
            
            def print_document(printer_obj):
                try:
                    # Create a properly sized document for print preview
                    doc = QTextDocument()
                    
                    # Enhanced HTML with proper styling for print
                    enhanced_html = f"""
                    <html>
                    <head>
                        <style>
                            body {{
                                font-family: 'Arial', sans-serif;
                                font-size: 12pt;
                                line-height: 1.4;
                                margin: 0;
                                padding: 20px;
                                color: #000000;
                            }}
                            .invoice-container {{
                                max-width: 100%;
                                margin: 0 auto;
                                background: white;
                            }}
                            table {{
                                width: 100%;
                                border-collapse: collapse;
                                margin: 10px 0;
                            }}
                            th, td {{
                                padding: 8px 12px;
                                text-align: left;
                                border-bottom: 1px solid #ddd;
                            }}
                            .header {{
                                text-align: center;
                                margin-bottom: 30px;
                                font-size: 18pt;
                                font-weight: bold;
                            }}
                            .invoice-details {{
                                margin: 20px 0;
                                font-size: 11pt;
                            }}
                            .total-section {{
                                margin-top: 20px;
                                font-weight: bold;
                                font-size: 14pt;
                            }}
                        </style>
                    </head>
                    <body>
                        <div class="invoice-container">
                            {html}
                        </div>
                    </body>
                    </html>
                    """
                    
                    doc.setHtml(enhanced_html)
                    
                    # Set proper page size with margins
                    page_rect = printer_obj.pageRect(QPrinter.DevicePixel)
                    doc.setPageSize(QSizeF(page_rect.width(), page_rect.height()))
                    
                    # Render the document
                    doc.print_(printer_obj)
                    
                except Exception as render_error:
                    QMessageBox.critical(self, "Render Error", f"❌ Failed to render document: {str(render_error)}")
            
            # Create and configure preview dialog
            preview_dialog = QPrintPreviewDialog(printer, self)
            preview_dialog.setWindowTitle(f"📋 Print Preview - {self.invoice_number_label.text()}")
            preview_dialog.paintRequested.connect(print_document)
            
            # Set dialog to maximized for better viewing
            preview_dialog.showMaximized()
            preview_dialog.exec()
            
        except Exception as e:
            QMessageBox.critical(self, "Print Preview Error", f"❌ Failed to open print preview: {str(e)}")

    def direct_print(self, sale_id=None):
        html = self.get_invoice_html(self.editing_sale_id if not sale_id else sale_id, allow_empty=True)
        if not html:
            return

        printer = QPrinter(QPrinter.HighResolution)
        dialog = QPrintDialog(printer, self)
        if dialog.exec() == QDialog.Accepted:
            # Render with watermark and logo for direct print (multi-page)
            self.render_invoice_with_watermark_paginated(printer, html)

    def show_export_menu(self):
        """Show a menu with export options."""
        menu = QMenu(self)
        
        pdf_action = QAction("Export as PDF", self)
        pdf_action.triggered.connect(lambda: self.export_as("pdf"))
        menu.addAction(pdf_action)
        
        html_action = QAction("Export as HTML", self)
        html_action.triggered.connect(lambda: self.export_as("html"))
        menu.addAction(html_action)
        
        csv_action = QAction("Export as CSV", self)
        csv_action.triggered.connect(lambda: self.export_as("csv"))
        menu.addAction(csv_action)
        
        docx_action = QAction("Export as DOCX", self)
        docx_action.triggered.connect(lambda: self.export_as("docx"))
        menu.addAction(docx_action)
        
        # Show menu at button position
        menu.exec(self.export_btn.mapToGlobal(self.export_btn.rect().bottomLeft()))

    def export_as(self, fmt):
        """Export invoice in the specified format."""
        sale_id = self.editing_sale_id if self.editing_sale_id else None
        html = self.get_invoice_html(sale_id)
        
        if not html:
            return
        
        # Get invoice number for filename
        invoice_number = self.invoice_number_label.text().replace("INV-", "")
        customer_name = self.customer_name_input.text().strip().replace(" ", "_")
        filename = f"Invoice_{invoice_number}_{customer_name}"
        
        if fmt == "pdf":
            file_path, _ = QFileDialog.getSaveFileName(
                self, "Save as PDF", f"{filename}.pdf", "PDF Files (*.pdf)"
            )
            if file_path:
                try:
                    printer = QPrinter(QPrinter.HighResolution)
                    printer.setOutputFormat(QPrinter.PdfFormat)
                    printer.setOutputFileName(file_path)
                    printer.setPageSize(QPageSize(QPageSize.A4))
                    # Render with watermark and logo into the PDF (multi-page)
                    self.render_invoice_with_watermark_paginated(printer, html)
                    QMessageBox.information(self, "Success", f"PDF exported successfully to {file_path}")
                except Exception as e:
                    QMessageBox.critical(self, "Error", f"Failed to export PDF: {str(e)}")
        
        elif fmt == "html":
            file_path, _ = QFileDialog.getSaveFileName(
                self, "Save as HTML", f"{filename}.html", "HTML Files (*.html)"
            )
            if file_path:
                try:
                    with open(file_path, 'w', encoding='utf-8') as f:
                        f.write(html)
                    QMessageBox.information(self, "Success", f"HTML exported successfully to {file_path}")
                except Exception as e:
                    QMessageBox.critical(self, "Error", f"Failed to export HTML: {str(e)}")
        
        elif fmt == "csv":
            file_path, _ = QFileDialog.getSaveFileName(
                self, "Save as CSV", f"{filename}.csv", "CSV Files (*.csv)"
            )
            if file_path:
                try:
                    self.export_invoice_csv(file_path, sale_id)
                    QMessageBox.information(self, "Success", f"CSV exported successfully to {file_path}")
                except Exception as e:
                    QMessageBox.critical(self, "Error", f"Failed to export CSV: {str(e)}")
        
        elif fmt == "docx":
            file_path, _ = QFileDialog.getSaveFileName(
                self, "Save as DOCX", f"{filename}.docx", "Word Documents (*.docx)"
            )
            if file_path:
                try:
                    self.export_invoice_docx(file_path, sale_id)
                    QMessageBox.information(self, "Success", f"DOCX exported successfully to {file_path}")
                except Exception as e:
                    QMessageBox.critical(self, "Error", f"Failed to export DOCX: {str(e)}")
    
    def export_invoice_csv(self, file_path, sale_id=None):
        """Export invoice data to CSV format."""
        if sale_id:
            # Get data from database
            cursor = self.db.cursor
            sale = cursor.execute(
                "SELECT * FROM Sales WHERE SaleID=?", (sale_id,)
            ).fetchone()
            
            sale_items = cursor.execute(
                """
                SELECT si.*, inv.Name 
                FROM SaleItems si 
                JOIN Inventory inv ON si.MedicineID = inv.MedicineID 
                WHERE si.SaleID=?
                """, (sale_id,)
            ).fetchall()
        else:
            # Use current form data
            data = self.gather_form_data()
            if not data:
                return
        
        with open(file_path, 'w', newline='', encoding='utf-8') as csvfile:
            writer = csv.writer(csvfile)
            
            # Header information
            if sale_id:
                sale_dict = dict(sale)
                writer.writerow(["Invoice Number", f"INV-{sale_id}"])
                writer.writerow(["Customer", sale["CustomerName"]])
                writer.writerow(["Date", sale["SaleDate"]])
                writer.writerow(["Status", sale_dict.get("Status", "Unpaid")])
                writer.writerow(["Payment Method", sale_dict.get("PaymentMethod", "Cash")])
            else:
                writer.writerow(["Invoice Number", self.invoice_number_label.text()])
                writer.writerow(["Customer", data["customer_name"]])
                writer.writerow(["Date", data["invoice_date"]])
                writer.writerow(["Status", data["status"]])
                writer.writerow(["Payment Method", data["payment_method"]])
            
            writer.writerow([])  # Empty row
            
            # Items header
            writer.writerow(["Product", "Price", "Quantity", "Discount %", "Tax %", "Line Total"])
            
            # Items data
            if sale_id:
                for item in sale_items:
                    base_amount = item["PriceAtSale"] * item["Quantity"]
                    discount_amount = base_amount * (item["DiscountPercentage"] / 100)
                    tax_amount = (base_amount - discount_amount) * (item["TaxPercentage"] / 100)
                    line_total = base_amount - discount_amount + tax_amount
                    
                    writer.writerow([
                        item["Name"],
                        item["PriceAtSale"],
                        item["Quantity"],
                        item["DiscountPercentage"],
                        item["TaxPercentage"],
                        line_total
                    ])
            else:
                for item in data["items"]:
                    base_amount = item["price"] * item["quantity"]
                    discount_amount = base_amount * (item["discount_percentage"] / 100)
                    tax_amount = (base_amount - discount_amount) * (item["tax_percentage"] / 100)
                    line_total = base_amount - discount_amount + tax_amount
                    
                    writer.writerow([
                        item["name"],
                        item["price"],
                        item["quantity"],
                        item["discount_percentage"],
                        item["tax_percentage"],
                        line_total
                    ])
            
            writer.writerow([])  # Empty row
            
            # Totals
            if sale_id:
                subtotal = sum(item["PriceAtSale"] * item["Quantity"] for item in sale_items)
                total_discount = sum(item["PriceAtSale"] * item["Quantity"] * (item["DiscountPercentage"] / 100) for item in sale_items)
                total_tax = sum((item["PriceAtSale"] * item["Quantity"] - (item["PriceAtSale"] * item["Quantity"] * (item["DiscountPercentage"] / 100))) * (item["TaxPercentage"] / 100) for item in sale_items)
                grand_total = subtotal - total_discount + total_tax
            else:
                subtotal = data["subtotal"]
                total_discount = data["total_discount"]
                total_tax = data["total_tax"]
                grand_total = data["total_amount"]
                
            writer.writerow(["Subtotal", f"{subtotal:.2f} PKR"])
            writer.writerow(["Discount", f"-{total_discount:.2f} PKR"])
            writer.writerow(["Tax", f"{total_tax:.2f} PKR"])
            writer.writerow(["GRAND TOTAL", f"{grand_total:.2f} PKR"])
    
    def export_invoice_docx(self, file_path, sale_id=None):
        """Export invoice data to DOCX format."""
        doc = Document()
        
        # Header logo on every page (practical watermark alternative)
        try:
            section = doc.sections[0]
            header = section.header
            header_para = header.paragraphs[0] if header.paragraphs else header.add_paragraph()
            if os.path.exists(LOGO_PATH):
                run = header_para.add_run()
                run.add_picture(LOGO_PATH, width=Inches(1.8))
                header_para.alignment = 1  # center
        except Exception:
            pass
        
        # Add title
        title = doc.add_heading('INVOICE', 0)
        title.alignment = 1  # Center alignment
        
        # Company information
        company_para = doc.add_paragraph()
        company_para.add_run(f"{self.pharmacy_settings.get('pharmacy_name', 'My Pharmacy')}\n").bold = True
        company_para.add_run(f"{self.pharmacy_settings.get('pharmacy_address', '123 Main Street')}\n")
        company_para.add_run(f"Phone: {self.pharmacy_settings.get('pharmacy_contact', '555-1234')}")
        
        doc.add_paragraph()  # Empty line
        
        # Get invoice data
        if sale_id:
            cursor = self.db.cursor
            sale = cursor.execute(
                "SELECT * FROM Sales WHERE SaleID=?", (sale_id,)
            ).fetchone()
            
            sale_items = cursor.execute(
                """
                SELECT si.*, inv.Name 
                FROM SaleItems si 
                JOIN Inventory inv ON si.MedicineID = inv.MedicineID 
                WHERE si.SaleID=?
                """, (sale_id,)
            ).fetchall()
            
            sale_dict = dict(sale)
            customer_name = sale["CustomerName"]
            invoice_number = f"INV-{sale_id}"
            invoice_date = sale["SaleDate"]
            status = sale_dict.get("Status", "Unpaid")
            payment_method = sale_dict.get("PaymentMethod", "Cash")
        else:
            data = self.gather_form_data()
            if not data:
                return
            
            customer_name = data["customer_name"]
            invoice_number = self.invoice_number_label.text()
            invoice_date = data["invoice_date"]
            status = data["status"]
            payment_method = data["payment_method"]
            sale_items = data["items"]
        
        # Invoice details
        details_table = doc.add_table(rows=4, cols=2)
        details_table.style = 'Table Grid'
        
        details_table.cell(0, 0).text = "Invoice Number:"
        details_table.cell(0, 1).text = invoice_number
        details_table.cell(1, 0).text = "Customer:"
        details_table.cell(1, 1).text = customer_name
        details_table.cell(2, 0).text = "Date:"
        details_table.cell(2, 1).text = invoice_date
        details_table.cell(3, 0).text = "Status:"
        details_table.cell(3, 1).text = status
        
        doc.add_paragraph()  # Empty line
        
        # Items table
        items_table = doc.add_table(rows=1, cols=6)
        items_table.style = 'Table Grid'
        hdr_cells = items_table.rows[0].cells
        hdr_cells[0].text = 'Product'
        hdr_cells[1].text = 'Price'
        hdr_cells[2].text = 'Qty'
        hdr_cells[3].text = 'Discount %'
        hdr_cells[4].text = 'Tax %'
        hdr_cells[5].text = 'Total'
        
        # Add items
        subtotal = 0
        total_discount = 0
        total_tax = 0
        
        for item in sale_items:
            row_cells = items_table.add_row().cells
            if sale_id:
                base_amount = item["PriceAtSale"] * item["Quantity"]
                discount_amount = base_amount * (item["DiscountPercentage"] / 100)
                tax_amount = (base_amount - discount_amount) * (item["TaxPercentage"] / 100)
                line_total = base_amount - discount_amount + tax_amount
                
                row_cells[0].text = item["Name"]
                row_cells[1].text = f"{item['PriceAtSale']:.2f}"
                row_cells[2].text = str(item["Quantity"])
                row_cells[3].text = f"{item['DiscountPercentage']:.1f}%"
                row_cells[4].text = f"{item['TaxPercentage']:.1f}%"
                row_cells[5].text = f"{line_total:.2f}"
                
                subtotal += base_amount
                total_discount += discount_amount
                total_tax += tax_amount
            else:
                base_amount = item["price"] * item["quantity"]
                discount_amount = base_amount * (item["discount_percentage"] / 100)
                tax_amount = (base_amount - discount_amount) * (item["tax_percentage"] / 100)
                line_total = base_amount - discount_amount + tax_amount
                
                row_cells[0].text = item["name"]
                row_cells[1].text = f"{item['price']:.2f}"
                row_cells[2].text = str(item["quantity"])
                row_cells[3].text = f"{item['discount_percentage']:.1f}%"
                row_cells[4].text = f"{item['tax_percentage']:.1f}%"
                row_cells[5].text = f"{line_total:.2f}"
        
        doc.add_paragraph()  # Empty line
        
        # Totals
        if not sale_id:
            subtotal = data["subtotal"]
            total_discount = data["total_discount"]
            total_tax = data["total_tax"]
            grand_total = data["total_amount"]
        else:
            grand_total = subtotal - total_discount + total_tax
        
        totals_table = doc.add_table(rows=4, cols=2)
        totals_table.style = 'Table Grid'
        
        totals_table.cell(0, 0).text = "Subtotal:"
        totals_table.cell(0, 1).text = f"{subtotal:.2f} PKR"
        totals_table.cell(1, 0).text = "Discount:"
        totals_table.cell(1, 1).text = f"-{total_discount:.2f} PKR"
        totals_table.cell(2, 0).text = "Tax:"
        totals_table.cell(2, 1).text = f"{total_tax:.2f} PKR"
        totals_table.cell(3, 0).text = "GRAND TOTAL:"
        totals_table.cell(3, 1).text = f"{grand_total:.2f} PKR"
        
        # Make grand total bold
        for paragraph in totals_table.cell(3, 0).paragraphs:
            for run in paragraph.runs:
                run.bold = True
        for paragraph in totals_table.cell(3, 1).paragraphs:
            for run in paragraph.runs:
                run.bold = True
        
        doc.save(file_path)


class AddMedicineDialog(QDialog):
    """Dialog to add a new medicine to Inventory."""
    def __init__(self, parent=None):
        super().__init__(parent)
        self.setWindowTitle("Add New Medicine")
        self.setMinimumWidth(400)
        layout = QFormLayout(self)
        self.name_edit = QLineEdit()
        self.price_spin = QDoubleSpinBox()
        self.price_spin.setRange(0, 1_000_000)
        self.price_spin.setDecimals(2)
        self.price_spin.setPrefix("PKR ")
        self.stock_spin = QSpinBox()
        self.stock_spin.setRange(0, 1_000_000)
        layout.addRow("Name:", self.name_edit)
        layout.addRow("Unit Price:", self.price_spin)
        layout.addRow("Initial Stock:", self.stock_spin)
        buttons = QDialogButtonBox(QDialogButtonBox.Ok | QDialogButtonBox.Cancel)
        buttons.accepted.connect(self.accept)
        buttons.rejected.connect(self.reject)
        layout.addWidget(buttons)

    def values(self):
        return {
            "name": self.name_edit.text().strip(),
            "price": float(self.price_spin.value()),
            "stock": int(self.stock_spin.value()),
        }


class SalesModule(InvoiceApp):
    """Wrapper to integrate InvoiceApp into the main navigation stack.
    Accepts (db_connector, user_data) like other modules.
    """
    def __init__(self, db_connector, user_data):
        super().__init__()
        # Replace internal DB with app's shared connector
        try:
            self.db = db_connector
            self.user_data = user_data
            # Re-run schema checks and refresh data using shared DB
            self.check_database_schema()
            self.pharmacy_settings = self.load_pharmacy_settings()
            self.load_invoices()
        except Exception as e:
            print(f"SalesModule init warning: {e}")

    def refresh_settings(self):
        """Slot to refresh settings when Settings module saves changes."""
        try:
            self.pharmacy_settings = self.load_pharmacy_settings()
        except Exception as e:
            print(f"Failed to refresh sales settings: {e}")

    def refresh_realtime(self):
        """Refresh data periodically based on active tab."""
        try:
            if hasattr(self, 'tabs'):
                current_index = self.tabs.currentIndex()
                
                # Refresh invoices list if on View Invoices tab (index 1)
                if current_index == 1:
                    self.load_invoices()
                    
                # Refresh customer history if on Customer History tab (index 2)
                elif current_index == 2:
                    self.load_customer_history()
                    
                # Update customer completer on Create/Edit tab (index 0)
                elif current_index == 0:
                    self.setup_customer_completer()
                    
        except Exception as e:
            print(f"Real-time refresh error: {e}")


if __name__ == "__main__":
    app = QApplication(sys.argv)
    window = InvoiceApp()
    window.show()
    sys.exit(app.exec())
