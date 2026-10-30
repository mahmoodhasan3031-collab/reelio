"""Simple Dark/Light QSS themes for the Reelio UI."""

DARK_QSS = """
QMainWindow, QDialog {
    background-color: #09090b;
}

QWidget {
    color: #fafafa;
    font-size: 13px;
}

QLabel {
    background: transparent;
    color: #fafafa;
}

QLineEdit, QComboBox {
    background-color: #18181b;
    color: #fafafa;
    border: 1px solid #27272a;
    border-radius: 6px;
    padding: 5px 8px;
}

QLineEdit:focus, QComboBox:focus {
    border: 1px solid #3b82f6;
}

QComboBox::drop-down {
    border: none;
    width: 22px;
}

QComboBox QAbstractItemView {
    background-color: #18181b;
    color: #fafafa;
    border: 1px solid #27272a;
    selection-background-color: #27272a;
    selection-color: #fafafa;
    outline: none;
}

QPushButton {
    background-color: #18181b;
    color: #fafafa;
    border: 1px solid #27272a;
    border-radius: 6px;
    padding: 5px 12px;
}

QPushButton:hover {
    background-color: #27272a;
}

QPushButton:pressed {
    background-color: #3f3f46;
}

QPushButton:default {
    border: 1px solid #3b82f6;
}

QTableWidget {
    background-color: #09090b;
    color: #fafafa;
    gridline-color: #1f1f23;
    border: 1px solid #27272a;
    border-radius: 6px;
    selection-background-color: #1d4ed8;
    selection-color: #fafafa;
}

QHeaderView::section {
    background-color: #18181b;
    color: #a1a1aa;
    border: none;
    border-right: 1px solid #27272a;
    padding: 5px 6px;
}

QTableCornerButton::section {
    background-color: #18181b;
    border: none;
}

QScrollBar:vertical, QScrollBar:horizontal {
    background: transparent;
}

QScrollBar::handle:vertical, QScrollBar::handle:horizontal {
    background: #27272a;
    border-radius: 4px;
    min-height: 24px;
}

QScrollBar::handle:vertical:hover, QScrollBar::handle:horizontal:hover {
    background: #3f3f46;
}

QScrollBar::add-line, QScrollBar::sub-line,
QScrollBar::add-page, QScrollBar::sub-page {
    background: none;
    border: none;
}
"""

LIGHT_QSS = """
QMainWindow, QDialog {
    background-color: #ffffff;
}

QWidget {
    color: #18181b;
    font-size: 13px;
}

QLabel {
    background: transparent;
    color: #18181b;
}

QLineEdit, QComboBox {
    background-color: #ffffff;
    color: #18181b;
    border: 1px solid #e4e4e7;
    border-radius: 6px;
    padding: 5px 8px;
}

QLineEdit:focus, QComboBox:focus {
    border: 1px solid #3b82f6;
}

QComboBox::drop-down {
    border: none;
    width: 22px;
}

QComboBox QAbstractItemView {
    background-color: #ffffff;
    color: #18181b;
    border: 1px solid #e4e4e7;
    selection-background-color: #e4e4e7;
    selection-color: #18181b;
    outline: none;
}

QPushButton {
    background-color: #ffffff;
    color: #18181b;
    border: 1px solid #e4e4e7;
    border-radius: 6px;
    padding: 5px 12px;
}

QPushButton:hover {
    background-color: #f4f4f5;
}

QPushButton:pressed {
    background-color: #e4e4e7;
}

QPushButton:default {
    border: 1px solid #3b82f6;
}

QTableWidget {
    background-color: #ffffff;
    color: #18181b;
    gridline-color: #e4e4e7;
    border: 1px solid #e4e4e7;
    border-radius: 6px;
    selection-background-color: #dbeafe;
    selection-color: #18181b;
}

QHeaderView::section {
    background-color: #fafafa;
    color: #71717a;
    border: none;
    border-right: 1px solid #e4e4e7;
    padding: 5px 6px;
}

QTableCornerButton::section {
    background-color: #fafafa;
    border: none;
}

QScrollBar:vertical, QScrollBar:horizontal {
    background: transparent;
}

QScrollBar::handle:vertical, QScrollBar::handle:horizontal {
    background: #d4d4d8;
    border-radius: 4px;
    min-height: 24px;
}

QScrollBar::handle:vertical:hover, QScrollBar::handle:horizontal:hover {
    background: #a1a1aa;
}

QScrollBar::add-line, QScrollBar::sub-line,
QScrollBar::add-page, QScrollBar::sub-page {
    background: none;
    border: none;
}
"""
