"""Dark/Light QSS themes for the Reelio UI.

The global QWidget rule gives the baseline so the QSS reliably overrides
the native Windows style; more specific rules layer the toolbar, sidebar
tree and card panels on top.
"""

_TOOLBAR = """
#toolbar {{
    background-color: {toolbar_bg};
    border-bottom: 1px solid {border};
}}

QPushButton#toolBtn {{
    background-color: transparent;
    border: none;
    border-radius: 8px;
    padding: 7px 12px;
    color: {muted};
    font-weight: 600;
}}

QPushButton#toolBtn:hover {{
    background-color: {hover};
    color: {text};
}}

QPushButton#toolBtn:checked {{
    background-color: rgba(59, 130, 246, {checked_alpha});
    color: {text};
}}
"""

_SIDEBAR = """
#sidebar {{
    background-color: rgba(255, 255, 255, {panel_alpha});
    border-right: 1px solid {border};
}}

#contentCard {{
    background-color: rgba(255, 255, 255, {card_alpha});
}}

#brand {{
    font-size: 20px;
    font-weight: 800;
    color: {text};
    padding: 6px;
}}

#version {{ color: {faint}; font-size: 11px; padding: 4px 6px; }}

#statusLabel {{ color: {muted}; }}

#sidebarTree {{
    background: transparent;
    border: none;
    color: {muted};
    outline: none;
    font-size: 13px;
}}

#sidebarTree::item {{
    padding: 7px 8px;
    border-radius: 8px;
    margin: 1px 2px;
}}

#sidebarTree::item:hover {{
    background: {hover};
    color: {text};
}}

#sidebarTree::item:selected {{
    background: rgba(59, 130, 246, {checked_alpha});
    color: {text};
}}

#sidebarTree::branch {{ background: transparent; }}
"""

_TABLE = """
QTableWidget {{
    background-color: {table_bg};
    alternate-background-color: {alt_bg};
    color: {text};
    gridline-color: transparent;
    border: 1px solid {border};
    border-radius: 10px;
    selection-background-color: {sel_bg};
    selection-color: {sel_text};
}}

QTableWidget::item {{
    border: none;
    padding: 4px;
}}

QHeaderView::section {{
    background-color: {header_bg};
    color: {muted};
    border: none;
    border-right: 1px solid {border};
    border-bottom: 1px solid {border};
    padding: 7px 8px;
    font-weight: 700;
}}

QTableCornerButton::section {{ background-color: {header_bg}; border: none; }}

#fileName {{
    background: transparent;
    color: {text};
    font-weight: 700;
}}

#fileIcon {{ background: transparent; font-size: 15px; }}

#fileUrl {{
    background: transparent;
    color: {faint};
    font-size: 11px;
}}

#totalSpeed {{
    color: {muted};
    font-weight: 600;
}}

QPushButton#iconBtn {{
    background-color: transparent;
    border: none;
    border-radius: 6px;
    padding: 4px 9px;
    font-size: 14px;
    color: {muted};
}}

QPushButton#iconBtn:hover {{
    background-color: {hover};
    color: {text};
}}

QPushButton#iconBtn:pressed {{
    background-color: {pressed};
}}
"""

_CONTROLS = """
QLineEdit, QComboBox {{
    background-color: {input_bg};
    color: {text};
    border: 1px solid {border};
    border-radius: 8px;
    padding: 7px 10px;
}}

QLineEdit:focus, QComboBox:focus {{ border: 1px solid #3b82f6; }}

QComboBox::drop-down {{ border: none; width: 22px; }}

QComboBox QAbstractItemView {{
    background-color: {input_bg};
    color: {text};
    border: 1px solid {border};
    selection-background-color: {hover};
    selection-color: {text};
    outline: none;
}}

QPushButton {{
    background-color: {input_bg};
    color: {text};
    border: 1px solid {border};
    border-radius: 8px;
    padding: 6px 14px;
}}

QPushButton:hover {{ background-color: {hover}; }}
QPushButton:pressed {{ background-color: {pressed}; }}
QPushButton:default {{ border: 1px solid #3b82f6; }}

QTextEdit {{
    background-color: {input_bg};
    color: {text};
    border: 1px solid {border};
    border-radius: 8px;
    padding: 8px;
    selection-background-color: {sel_bg};
    selection-color: {sel_text};
}}

QCheckBox {{ background: transparent; spacing: 8px; }}
QCheckBox::indicator {{
    width: 16px; height: 16px;
    border: 1px solid {border};
    border-radius: 4px;
    background: {input_bg};
}}
QCheckBox::indicator:checked {{ background: #3b82f6; border-color: #3b82f6; }}

QSpinBox {{
    background-color: {input_bg};
    color: {text};
    border: 1px solid {border};
    border-radius: 8px;
    padding: 5px 8px;
}}

QPlainTextEdit#detailsBox {{
    background-color: {input_bg};
    color: {sel_text};
    border: 1px solid {border};
    border-radius: 8px;
}}

QTabWidget::pane {{
    border: 1px solid {border};
    border-radius: 8px;
    background: {table_bg};
}}

QTabBar::tab {{
    background: {input_bg};
    color: {muted};
    padding: 8px 14px;
    border-radius: 8px 8px 0 0;
    margin-right: 2px;
}}

QTabBar::tab:selected {{ background: {hover}; color: {text}; }}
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

DARK_VARS = {
    "toolbar_bg": "#0c0c0f",
    "border": "#27272a",
    "muted": "#a1a1aa",
    "faint": "#52525b",
    "text": "#fafafa",
    "hover": "rgba(255, 255, 255, 0.07)",
    "pressed": "rgba(255, 255, 255, 0.13)",
    "checked_alpha": "0.18",
    "panel_alpha": "0.03",
    "card_alpha": "0.02",
    "table_bg": "#0c0c0f",
    "alt_bg": "#101014",
    "header_bg": "#121216",
    "input_bg": "#18181b",
    "sel_bg": "#1d4ed8",
    "sel_text": "#fafafa",
}

LIGHT_VARS = {
    "toolbar_bg": "#fafafa",
    "border": "#e4e4e7",
    "muted": "#71717a",
    "faint": "#a1a1aa",
    "text": "#18181b",
    "hover": "rgba(0, 0, 0, 0.05)",
    "pressed": "rgba(0, 0, 0, 0.11)",
    "checked_alpha": "0.14",
    "panel_alpha": "0.03",
    "card_alpha": "0.015",
    "table_bg": "#ffffff",
    "alt_bg": "#fafafa",
    "header_bg": "#f4f4f5",
    "input_bg": "#ffffff",
    "sel_bg": "#dbeafe",
    "sel_text": "#18181b",
}

_BASE = """
QWidget {{
    background-color: {bg};
    color: {text};
    font-size: 13px;
}}

QLabel {{ background: transparent; }}
"""

DARK_QSS = (
    _BASE.format(bg="#09090b", text=DARK_VARS["text"])
    + _TOOLBAR.format(**DARK_VARS)
    + _SIDEBAR.format(**DARK_VARS)
    + _TABLE.format(**DARK_VARS)
    + _CONTROLS.format(**DARK_VARS)
    + _DARK_SCROLL
)

LIGHT_QSS = (
    _BASE.format(bg="#ffffff", text=LIGHT_VARS["text"])
    + _TOOLBAR.format(**LIGHT_VARS)
    + _SIDEBAR.format(**LIGHT_VARS)
    + _TABLE.format(**LIGHT_VARS)
    + _CONTROLS.format(**LIGHT_VARS)
    + _LIGHT_SCROLL
)
