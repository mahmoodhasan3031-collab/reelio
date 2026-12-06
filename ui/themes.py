"""Neon Cyber QSS themes for the Reelio UI.

The palette is the classic cyberpunk trio:

    #0B0C10  page / header background
    #1F2833  raised surface (hover, selection, dividers)
    #C5C6C7  body text
    #66FCF1  neon cyan accent
    #45A29E  muted teal (selection)
    #FF007F  hot pink (gradient end, errors)

The global QWidget rule gives the baseline so the QSS reliably overrides
the native Windows style; more specific rules layer the toolbar, sidebar
tree, table and controls on top of it.
"""

FONT_FAMILY = '"Segoe UI", "Inter", "Helvetica Neue", sans-serif'

_TOOLBAR = """
#toolbar {{
    background-color: {toolbar_bg};
    border-bottom: 1px solid {border};
}}

#toolbar QLabel {{ color: {muted}; }}

QPushButton#toolBtn {{
    background-color: transparent;
    border: 1px solid transparent;
    border-radius: 6px;
    padding: 6px 12px;
    color: {muted};
    font-weight: 600;
    text-align: left;
}}

QPushButton#toolBtn:hover {{
    background-color: {hover};
    color: {accent};
}}

QPushButton#toolBtn:pressed {{
    background-color: {hover};
    border: 1px solid {accent};
}}

QPushButton#toolBtn:checked {{
    background-color: {hover};
    border: 1px solid {accent_border};
    color: {accent};
}}
"""

_SIDEBAR = """
#sidebar {{
    background-color: {sidebar_bg};
    border-right: 1px solid {border};
}}

#contentCard {{
    background-color: {bg};
}}

#brand {{
    font-family: {font};
    font-size: 17pt;
    font-weight: 800;
    color: {text};
    padding: 4px 6px 10px 6px;
}}

#version {{ color: {faint}; font-size: 8pt; padding: 4px 8px; }}

#statusLabel {{ color: {faint}; font-size: 8pt; padding: 2px; }}

#ipLabel {{
    color: {muted};
    font-size: 8pt;
    letter-spacing: 0.4px;
    padding-right: 4px;
}}

#sidebarTree {{
    background: transparent;
    border: none;
    color: {muted};
    outline: none;
    font-size: 9.5pt;
}}

#sidebarTree::item {{
    padding: 6px 8px;
    border: none;
    border-left: 3px solid transparent;
    margin: 1px 0px;
    color: {muted};
}}

#sidebarTree::item:hover {{
    background: {hover};
    color: {text};
}}

#sidebarTree::item:selected {{
    background: {hover};
    border-left: 3px solid {accent};
    color: {accent};
    font-weight: 700;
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
    border-radius: 8px;
    selection-background-color: {sel_bg};
    selection-color: {sel_text};
    outline: none;
}}

QTableWidget::item {{
    border: none;
    padding: 4px 6px;
}}

QTableWidget::item:hover {{ background-color: {row_hover}; }}

QHeaderView {{ background: transparent; }}

QHeaderView::section {{
    background-color: {header_bg};
    color: {accent};
    border: none;
    padding: 10px 8px;
    font-weight: 700;
    font-size: 8.5pt;
    letter-spacing: 0.6px;
}}

QTableCornerButton::section {{ background-color: {header_bg}; border: none; }}

#fileName {{
    background: transparent;
    color: {text};
    font-weight: 700;
    font-size: 9pt;
}}

#fileIcon {{ background: transparent; }}

#fileUrl {{
    background: transparent;
    color: {faint};
    font-size: 7.5pt;
}}

#totalSpeed {{
    color: {muted};
    font-weight: 600;
    font-size: 9pt;
}}

/* Circular row action buttons */
QPushButton#iconBtn {{
    background-color: transparent;
    border: 1px solid transparent;
    border-radius: 14px;
    padding: 0;
    color: {muted};
}}

QPushButton#iconBtn:hover {{
    background-color: {accent_soft};
    border: 1px solid {accent_border};
}}

QPushButton#iconBtn:pressed {{
    background-color: {hover_strong};
}}
"""

_CONTROLS = """
QLineEdit, QComboBox {{
    background-color: {input_bg};
    color: {text};
    border: 1px solid {border};
    border-radius: 6px;
    padding: 7px 10px;
    selection-background-color: {sel_bg};
    selection-color: {sel_text};
}}

QLineEdit:hover, QComboBox:hover {{ border: 1px solid {border_strong}; }}

QLineEdit:focus, QComboBox:focus {{ border: 1px solid {accent}; }}

QComboBox::drop-down {{ border: none; width: 22px; }}

QComboBox QAbstractItemView {{
    background-color: {input_bg};
    color: {text};
    border: 1px solid {border};
    selection-background-color: {hover};
    selection-color: {accent};
    outline: none;
}}

QPushButton {{
    background-color: {input_bg};
    color: {text};
    border: 1px solid {border};
    border-radius: 6px;
    padding: 7px 14px;
    font-weight: 600;
}}

QPushButton:hover {{
    background-color: {hover};
    border: 1px solid {accent_border};
    color: {accent};
}}

QPushButton:pressed {{
    background-color: {hover_strong};
    border: 1px solid {accent};
}}

QPushButton:default {{
    border: 1px solid {accent};
    color: {accent};
}}

QPushButton:disabled {{ color: {faint}; border-color: {border}; }}

QTextEdit, QPlainTextEdit {{
    background-color: {input_bg};
    color: {text};
    border: 1px solid {border};
    border-radius: 6px;
    padding: 8px;
    selection-background-color: {sel_bg};
    selection-color: {sel_text};
}}

QPlainTextEdit#detailsBox {{
    background-color: {table_bg};
    color: {muted};
    border: 1px solid {border};
    border-radius: 6px;
    font-family: "Cascadia Mono", "Consolas", monospace;
    font-size: 8.5pt;
}}

QCheckBox {{ background: transparent; spacing: 8px; color: {muted}; }}
QCheckBox::indicator {{
    width: 15px; height: 15px;
    border: 1px solid {border_strong};
    border-radius: 4px;
    background: {input_bg};
}}
QCheckBox::indicator:hover {{ border-color: {accent}; }}
QCheckBox::indicator:checked {{
    background: {accent};
    border-color: {accent};
    image: none;
}}

QSpinBox {{
    background-color: {input_bg};
    color: {text};
    border: 1px solid {border};
    border-radius: 6px;
    padding: 5px 8px;
}}
QSpinBox:focus {{ border: 1px solid {accent}; }}

QDateTimeEdit {{
    background-color: {input_bg};
    color: {text};
    border: 1px solid {border};
    border-radius: 6px;
    padding: 6px 8px;
}}
QDateTimeEdit:focus {{ border: 1px solid {accent}; }}

QTabWidget::pane {{
    border: 1px solid {border};
    border-radius: 8px;
    background: {table_bg};
    top: -1px;
}}

QTabBar::tab {{
    background: transparent;
    color: {muted};
    padding: 8px 16px;
    border: none;
    border-bottom: 2px solid transparent;
    margin-right: 2px;
}}

QTabBar::tab:hover {{ color: {text}; }}
QTabBar::tab:selected {{
    color: {accent};
    border-bottom: 2px solid {accent};
    font-weight: 700;
}}

QMenu {{
    background-color: {input_bg};
    color: {text};
    border: 1px solid {border};
    border-radius: 6px;
    padding: 4px;
}}
QMenu::item {{ padding: 6px 18px; border-radius: 4px; }}
QMenu::item:selected {{ background-color: {hover}; color: {accent}; }}

QToolTip {{
    background-color: {input_bg};
    color: {text};
    border: 1px solid {accent_border};
    padding: 5px 8px;
    border-radius: 4px;
}}

QProgressBar {{
    background-color: {progress_bg};
    border: none;
    border-radius: 4px;
    text-align: center;
    color: #FFFFFF;
    font-size: 9pt;
    font-weight: 700;
    min-height: 14px;
}}

/* Emerald/teal fill: calmer than the old cyan-to-pink sweep and still
   clearly "active" against the near-black track. */
QProgressBar::chunk {{
    border-radius: 4px;
    background: qlineargradient(spread:pad, x1:0, y1:0, x2:1, y2:0,
                                stop:0 #11998E, stop:1 #38EF7D);
}}
"""

_DARK_SCROLL = """
QScrollBar:vertical, QScrollBar:horizontal {{
    background: transparent;
    margin: 0;
}}
QScrollBar::handle:vertical, QScrollBar::handle:horizontal {{
    background: #2A303C;
    border-radius: 4px;
    min-height: 24px;
    min-width: 24px;
}}
QScrollBar::handle:vertical:hover, QScrollBar::handle:horizontal:hover {{
    background: #45A29E;
}}
QScrollBar::add-line, QScrollBar::sub-line,
QScrollBar::add-page, QScrollBar::sub-page {{
    background: none;
    border: none;
    height: 0;
    width: 0;
}}
"""

_LIGHT_SCROLL = """
QScrollBar:vertical, QScrollBar:horizontal { background: transparent; }
QScrollBar::handle:vertical, QScrollBar::handle:horizontal {
    background: #CBD5E1; border-radius: 4px; min-height: 24px; min-width: 24px;
}
QScrollBar::handle:vertical:hover, QScrollBar::handle:horizontal:hover {
    background: #94A3B8;
}
QScrollBar::add-line, QScrollBar::sub-line,
QScrollBar::add-page, QScrollBar::sub-page {
    background: none; border: none; height: 0; width: 0;
}
"""

DARK_VARS = {
    "font": FONT_FAMILY,
    "bg": "#0B0C10",
    "sidebar_bg": "#12141A",
    "toolbar_bg": "#0B0C10",
    "border": "#1F2833",
    "border_strong": "#2A303C",
    "accent": "#66FCF1",
    "accent_hot": "#FF007F",
    "accent_border": "rgba(102, 252, 241, 0.35)",
    "accent_soft": "rgba(102, 252, 241, 0.14)",
    "text": "#C5C6C7",
    "muted": "#8B93A1",
    "faint": "#5A6270",
    "hover": "#1F2833",
    "hover_strong": "#252A36",
    "row_hover": "#252A36",
    "table_bg": "#0B0C10",
    "alt_bg": "#151A22",
    "header_bg": "#0B0C10",
    "input_bg": "#12141A",
    "sel_bg": "#45A29E",
    "sel_text": "#0B0C10",
    "progress_bg": "#1A1C23",
}

LIGHT_VARS = {
    "font": FONT_FAMILY,
    "bg": "#FFFFFF",
    "sidebar_bg": "#F4F6F8",
    "toolbar_bg": "#FFFFFF",
    "border": "#E2E8F0",
    "border_strong": "#CBD5E1",
    "accent": "#0E7C7B",
    "accent_hot": "#D6006E",
    "accent_border": "rgba(14, 124, 123, 0.35)",
    "accent_soft": "rgba(14, 124, 123, 0.12)",
    "text": "#1B2430",
    "muted": "#5A6270",
    "faint": "#94A3B8",
    "hover": "#E8EEF4",
    "hover_strong": "#DCE6EF",
    "row_hover": "#EDF3F8",
    "table_bg": "#FFFFFF",
    "alt_bg": "#F7FAFC",
    "header_bg": "#F0F4F8",
    "input_bg": "#FFFFFF",
    "sel_bg": "#B2E8E5",
    "sel_text": "#0B0C10",
    "progress_bg": "#E8EDF3",
}

_BASE = """
QWidget {{
    background-color: {bg};
    color: {text};
    font-family: {font};
    font-size: 10pt;
}}

QLabel {{ background: transparent; }}

QTableWidget, QHeaderView {{ font-family: {font}; }}
"""

DARK_QSS = (
    _BASE.format(**DARK_VARS)
    + _TOOLBAR.format(**DARK_VARS)
    + _SIDEBAR.format(**DARK_VARS)
    + _TABLE.format(**DARK_VARS)
    + _CONTROLS.format(**DARK_VARS)
    + _DARK_SCROLL
)

LIGHT_QSS = (
    _BASE.format(**LIGHT_VARS)
    + _TOOLBAR.format(**LIGHT_VARS)
    + _SIDEBAR.format(**LIGHT_VARS)
    + _TABLE.format(**LIGHT_VARS)
    + _CONTROLS.format(**LIGHT_VARS)
    + _LIGHT_SCROLL
)
