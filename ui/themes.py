"""Dark/Light QSS themes for the Reelio UI.

The global QWidget rule gives the baseline so the QSS reliably overrides
the native Windows style; more specific rules layer the sidebar and
card "glass" panels on top.
"""

_DARK_SCROLL = """
QScrollBar:vertical, QScrollBar:horizontal { background: transparent; }
QScrollBar::handle:vertical, QScrollBar::handle:horizontal {
    background: #27272a; border-radius: 4px; min-height: 24px; min-width: 24px;
}
QScrollBar::handle:vertical:hover, QScrollBar::handle:horizontal:hover {
    background: #3f3f46;
}
QScrollBar::add-line, QScrollBar::sub-line,
QScrollBar::add-page, QScrollBar::sub-page { background: none; border: none; }
"""

_LIGHT_SCROLL = """
QScrollBar:vertical, QScrollBar:horizontal { background: transparent; }
QScrollBar::handle:vertical, QScrollBar::handle:horizontal {
    background: #d4d4d8; border-radius: 4px; min-height: 24px; min-width: 24px;
}
QScrollBar::handle:vertical:hover, QScrollBar::handle:horizontal:hover {
    background: #a1a1aa;
}
QScrollBar::add-line, QScrollBar::sub-line,
QScrollBar::add-page, QScrollBar::sub-page { background: none; border: none; }
"""

DARK_QSS = f"""
QWidget {{
    background-color: #09090b;
    color: #fafafa;
    font-size: 13px;
}}

QLabel {{ background: transparent; }}

#brand {{
    font-size: 20px;
    font-weight: 800;
    color: #fafafa;
    padding: 6px;
}}

#version {{ color: #52525b; font-size: 11px; padding: 4px 6px; }}

#statusLabel {{ color: #71717a; }}

#sidebar {{
    background-color: rgba(255, 255, 255, 0.03);
    border-right: 1px solid #1f1f23;
}}

#contentCard {{
    background-color: rgba(255, 255, 255, 0.02);
}}

QPushButton#navBtn {{
    background-color: transparent;
    border: none;
    border-radius: 8px;
    padding: 10px 12px;
    text-align: left;
    color: #a1a1aa;
    font-weight: 600;
}}

QPushButton#navBtn:hover {{
    background-color: rgba(255, 255, 255, 0.06);
    color: #fafafa;
}}

QPushButton#navBtn:checked {{
    background-color: rgba(59, 130, 246, 0.18);
    color: #fafafa;
}}

QLineEdit, QComboBox {{
    background-color: #18181b;
    color: #fafafa;
    border: 1px solid #27272a;
    border-radius: 8px;
    padding: 7px 10px;
}}

QLineEdit:focus, QComboBox:focus {{ border: 1px solid #3b82f6; }}

QComboBox::drop-down {{ border: none; width: 22px; }}

QComboBox QAbstractItemView {{
    background-color: #18181b;
    color: #fafafa;
    border: 1px solid #27272a;
    selection-background-color: #27272a;
    selection-color: #fafafa;
    outline: none;
}}

QPushButton {{
    background-color: #18181b;
    color: #fafafa;
    border: 1px solid #27272a;
    border-radius: 8px;
    padding: 6px 14px;
}}

QPushButton:hover {{ background-color: #27272a; }}
QPushButton:pressed {{ background-color: #3f3f46; }}
QPushButton:default {{ border: 1px solid #3b82f6; }}

QTableWidget {{
    background-color: #0c0c0f;
    color: #fafafa;
    gridline-color: transparent;
    border: 1px solid #27272a;
    border-radius: 10px;
    selection-background-color: #1d4ed8;
    selection-color: #fafafa;
}}

QTableWidget::item {{
    border: none;
    padding: 4px;
}}

#fileName {{
    background: transparent;
    color: #fafafa;
    font-weight: 700;
}}

#fileUrl {{
    background: transparent;
    color: #52525b;
    font-size: 11px;
}}

#totalSpeed {{
    color: #a1a1aa;
    font-weight: 600;
}}

QPushButton#iconBtn {{
    background-color: transparent;
    border: none;
    border-radius: 6px;
    padding: 4px 9px;
    font-size: 14px;
    color: #a1a1aa;
}}

QPushButton#iconBtn:hover {{
    background-color: rgba(255, 255, 255, 0.08);
    color: #fafafa;
}}

QPushButton#iconBtn:pressed {{
    background-color: rgba(255, 255, 255, 0.14);
}}

QHeaderView::section {{
    background-color: #121216;
    color: #a1a1aa;
    border: none;
    border-right: 1px solid #1f1f23;
    padding: 6px 8px;
}}

QTableCornerButton::section {{ background-color: #121216; border: none; }}
{_DARK_SCROLL}
"""

LIGHT_QSS = f"""
QWidget {{
    background-color: #ffffff;
    color: #18181b;
    font-size: 13px;
}}

QLabel {{ background: transparent; }}

#brand {{
    font-size: 20px;
    font-weight: 800;
    color: #18181b;
    padding: 6px;
}}

#version {{ color: #a1a1aa; font-size: 11px; padding: 4px 6px; }}

#statusLabel {{ color: #71717a; }}

#sidebar {{
    background-color: rgba(0, 0, 0, 0.03);
    border-right: 1px solid #e4e4e7;
}}

#contentCard {{
    background-color: rgba(0, 0, 0, 0.015);
}}

QPushButton#navBtn {{
    background-color: transparent;
    border: none;
    border-radius: 8px;
    padding: 10px 12px;
    text-align: left;
    color: #71717a;
    font-weight: 600;
}}

QPushButton#navBtn:hover {{
    background-color: rgba(0, 0, 0, 0.05);
    color: #18181b;
}}

QPushButton#navBtn:checked {{
    background-color: rgba(59, 130, 246, 0.12);
    color: #18181b;
}}

QLineEdit, QComboBox {{
    background-color: #ffffff;
    color: #18181b;
    border: 1px solid #e4e4e7;
    border-radius: 8px;
    padding: 7px 10px;
}}

QLineEdit:focus, QComboBox:focus {{ border: 1px solid #3b82f6; }}

QComboBox::drop-down {{ border: none; width: 22px; }}

QComboBox QAbstractItemView {{
    background-color: #ffffff;
    color: #18181b;
    border: 1px solid #e4e4e7;
    selection-background-color: #e4e4e7;
    selection-color: #18181b;
    outline: none;
}}

QPushButton {{
    background-color: #ffffff;
    color: #18181b;
    border: 1px solid #e4e4e7;
    border-radius: 8px;
    padding: 6px 14px;
}}

QPushButton:hover {{ background-color: #f4f4f5; }}
QPushButton:pressed {{ background-color: #e4e4e7; }}
QPushButton:default {{ border: 1px solid #3b82f6; }}

QTableWidget {{
    background-color: #ffffff;
    color: #18181b;
    gridline-color: transparent;
    border: 1px solid #e4e4e7;
    border-radius: 10px;
    selection-background-color: #dbeafe;
    selection-color: #18181b;
}}

QTableWidget::item {{
    border: none;
    padding: 4px;
}}

#fileName {{
    background: transparent;
    color: #18181b;
    font-weight: 700;
}}

#fileUrl {{
    background: transparent;
    color: #a1a1aa;
    font-size: 11px;
}}

#totalSpeed {{
    color: #71717a;
    font-weight: 600;
}}

QPushButton#iconBtn {{
    background-color: transparent;
    border: none;
    border-radius: 6px;
    padding: 4px 9px;
    font-size: 14px;
    color: #71717a;
}}

QPushButton#iconBtn:hover {{
    background-color: rgba(0, 0, 0, 0.06);
    color: #18181b;
}}

QPushButton#iconBtn:pressed {{
    background-color: rgba(0, 0, 0, 0.12);
}}

QHeaderView::section {{
    background-color: #fafafa;
    color: #71717a;
    border: none;
    border-right: 1px solid #e4e4e7;
    padding: 6px 8px;
}}

QTableCornerButton::section {{ background-color: #fafafa; border: none; }}
{_LIGHT_SCROLL}
"""
