"""Dark theme styled after Fusion 360. One stylesheet, one set of colours."""

from __future__ import annotations

from pathlib import Path

BG_BASE = "#2b2b2b"  # window and canvas placeholder
BG_PANEL = "#333333"  # docks, toolbar body
BG_RAISED = "#3c3c3c"  # buttons, inputs
BG_HOVER = "#474747"
BORDER = "#1f1f1f"
TEXT = "#d8d8d8"
TEXT_DIM = "#8c8c8c"
ACCENT = "#2f8fd8"  # Fusion-like blue for selection and the active tab
ACCENT_HOVER = "#45a0e6"
# A timeline marker of a feature that is not built because the add-on it needs is not loaded, or because it is built on
# one that is not (item E12): amber, a warning (a JJ CAD theme choice; Fusion marks a timeline feature that cannot
# compute with a warning or an error colour)
FEATURE_NOT_BUILT = "#e8a33d"

# Font sizes are in points, never pixels. A pixel-size font reports
# pointSize() == -1, and the Windows style derives the dock title font from
# pointSize(), which produced "QFont::setPointSize: Point size <= 0 (-1)"
# at launch (same mechanism as QTBUG-3555).
FONT_PT = 9
SMALL_FONT_PT = 8
MENU_ARROW_WIDTH = 14  # the dropdown arrow beside a button with a menu (Save / Save As)
# A dialog that sets this property True takes 22 px fields and buttons (1 to 2 px padding, not 3 to 4): the six modify
# dialogs, whose rows then sit at a 24 px pitch so they fit the Command panel with the command line strip shown at
# 1366 x 768 (decision 62); their OK and Cancel sit in the panel's footer, outside the dialog, at the usual size
COMPACT_ROWS_PROPERTY = "compact_rows"
# A widget that sets this property True draws no background of its own: the pattern dialogs' copy check boxes over the
# canvas, so a copy under a box still shows and only the tick covers it (decision 73)
SEE_THROUGH_PROPERTY = "see_through"
# A toolbar panel's name, the button that opens the panel's drop-down, sets this property True: drawn as a quiet label
# in the small font that lights under the pointer (chunk 6b item N22)
PANEL_MENU_PROPERTY = "panel_menu"
# The dark tick a ticked check box draws on its white square (chunk 6b item F15, decision 272; S167: Fusion's dark
# theme, as Autodesk's own screenshot of its Preferences shows it): a style sheet's indicator draws no tick of its own,
# so it takes an image by its file's path
TICK_IMAGE = (Path(__file__).parent / "assets" / "check-tick.svg").as_posix()
# The 14 px square stands where the Windows style's 16 px one stood, 5 px in, and the words start where they started,
# so a row with a check box keeps its 24 px height and its words their place: only the box's look changes (F15)
CHECK_MARGIN = 5

DARK_STYLESHEET = f"""
QMainWindow, QWidget {{ background-color: {BG_BASE}; color: {TEXT}; font-size: {FONT_PT}pt; }}
QToolTip {{ background-color: {BG_RAISED}; color: {TEXT}; border: 1px solid {BORDER}; }}

QDockWidget {{ background-color: {BG_PANEL}; titlebar-close-icon: none; titlebar-normal-icon: none; }}
QDockWidget::title {{ background-color: {BG_PANEL}; padding: 4px 8px; border-bottom: 1px solid {BORDER}; }}
QDockWidget > QWidget {{ background-color: {BG_PANEL}; }}
QWidget#dock_title {{ background-color: {BG_PANEL}; border-bottom: 1px solid {BORDER}; }}
QLabel#dock_title_label {{ background-color: transparent; }}

QToolButton {{ background-color: transparent; border: 1px solid transparent; border-radius: 3px; padding: 3px; }}
QToolButton:hover {{ background-color: {BG_HOVER}; border-color: {BORDER}; }}
QToolButton:pressed, QToolButton:checked {{ background-color: {ACCENT}; color: white; }}
QToolButton:disabled {{ color: {TEXT_DIM}; }}
QToolButton::menu-indicator {{ image: none; }}
QToolButton[popupMode="1"] {{ padding-right: {MENU_ARROW_WIDTH + 2}px; }}
QToolButton::menu-button {{ width: {MENU_ARROW_WIDTH}px; border-left: 1px solid {BORDER}; }}
QToolButton::menu-button:hover {{ background-color: {BG_HOVER}; }}

QPushButton {{ background-color: {BG_RAISED}; border: 1px solid {BORDER}; border-radius: 3px; padding: 4px 12px; }}
QPushButton:hover {{ background-color: {BG_HOVER}; }}
QPushButton:default {{ background-color: {ACCENT}; color: white; }}
QPushButton:checked {{ background-color: {ACCENT}; color: white; }}

QRadioButton::indicator {{ width: 12px; height: 12px; border-radius: 7px; border: 1px solid {TEXT_DIM}; background-color: {BG_RAISED}; }}
QRadioButton::indicator:checked {{ width: 6px; height: 6px; border: 4px solid {ACCENT}; background-color: white; }}
QRadioButton::indicator:disabled {{ border-color: {BG_HOVER}; }}
QCheckBox::indicator, QAbstractItemView::indicator {{ width: 12px; height: 12px; border-radius: 0px; border: 1px solid {TEXT_DIM}; background-color: {BG_RAISED}; }}
QCheckBox::indicator:checked, QAbstractItemView::indicator:checked {{ border-color: white; background-color: white; image: url("{TICK_IMAGE}"); }}
QCheckBox::indicator:disabled, QAbstractItemView::indicator:disabled {{ border-color: {BG_HOVER}; }}
QCheckBox::indicator:checked:disabled, QAbstractItemView::indicator:checked:disabled {{ border-color: {TEXT_DIM}; background-color: {TEXT_DIM}; }}
QCheckBox:disabled {{ color: {TEXT_DIM}; }}
QLabel:disabled {{ color: {TEXT_DIM}; }}
QCheckBox {{ spacing: 8px; padding-right: 5px; }}
QCheckBox::indicator {{ margin: {CHECK_MARGIN}px 0px {CHECK_MARGIN}px {CHECK_MARGIN}px; }}

QTabBar::tab {{ background-color: {BG_PANEL}; color: {TEXT_DIM}; padding: 5px 14px; border: none; }}
QTabBar::tab:selected {{ color: {TEXT}; border-bottom: 2px solid {ACCENT}; }}
QTabBar::tab:hover {{ color: {TEXT}; }}

QTreeWidget, QTreeView, QListWidget {{ background-color: {BG_PANEL}; border: none; outline: none; }}
QTreeWidget::item:selected, QListWidget::item:selected {{ background-color: {ACCENT}; color: white; }}
QTreeWidget::item:hover {{ background-color: {BG_HOVER}; }}
QHeaderView::section {{ background-color: {BG_PANEL}; border: none; padding: 2px; }}

QLineEdit, QSpinBox, QDoubleSpinBox, QComboBox {{
    background-color: {BG_RAISED}; border: 1px solid {BORDER}; border-radius: 3px; padding: 3px 6px;
    selection-background-color: {ACCENT};
}}
QLineEdit:disabled, QSpinBox:disabled, QDoubleSpinBox:disabled, QComboBox:disabled {{ color: {TEXT_DIM}; background-color: {BG_PANEL}; }}
QWidget[{COMPACT_ROWS_PROPERTY}="true"] QLineEdit, QWidget[{COMPACT_ROWS_PROPERTY}="true"] QComboBox,
QWidget[{COMPACT_ROWS_PROPERTY}="true"] QSpinBox, QWidget[{COMPACT_ROWS_PROPERTY}="true"] QDoubleSpinBox {{ padding: 1px 6px; }}
QWidget[{COMPACT_ROWS_PROPERTY}="true"] QPushButton {{ padding: 2px 12px; }}
QWidget[{SEE_THROUGH_PROPERTY}="true"] {{ background-color: transparent; }}
QMenu {{ background-color: {BG_RAISED}; border: 1px solid {BORDER}; }}
QMenu::item {{ padding: 5px 24px 5px 12px; }}
QMenu::item:selected {{ background-color: {ACCENT}; color: white; }}
QMenu::item:disabled {{ color: {TEXT_DIM}; }}
QMenu::separator {{ height: 1px; background: {BORDER}; margin: 3px 0; }}

QScrollBar:vertical {{ background: {BG_PANEL}; width: 10px; }}
QScrollBar::handle:vertical {{ background: {BG_HOVER}; border-radius: 4px; min-height: 20px; }}
QScrollBar:horizontal {{ background: {BG_PANEL}; height: 10px; }}
QScrollBar::handle:horizontal {{ background: {BG_HOVER}; border-radius: 4px; min-width: 20px; }}
QScrollBar::add-line, QScrollBar::sub-line {{ width: 0; height: 0; }}

QStatusBar {{ background-color: {BG_PANEL}; border-top: 1px solid {BORDER}; }}
QStatusBar::item {{ border: none; }}
QSplitter::handle {{ background-color: {BORDER}; }}
QLabel#dim {{ color: {TEXT_DIM}; }}
QToolBar {{ background-color: {BG_PANEL}; border: none; border-bottom: 1px solid {BORDER}; padding: 0; spacing: 0; }}
QToolBar::separator {{ width: 0; }}
QWidget#app_bar, QWidget#toolbar_row {{ background-color: {BG_PANEL}; }}
QWidget#panel {{ background-color: transparent; }}
QWidget#palette_body, QWidget#dialog_body, QWidget#dock_body {{ background-color: {BG_PANEL}; }}
QLabel#panel_label {{ color: {TEXT_DIM}; font-size: {SMALL_FONT_PT}pt; }}
QToolButton[{PANEL_MENU_PROPERTY}="true"] {{ color: {TEXT_DIM}; font-size: {SMALL_FONT_PT}pt; padding: 0px 4px; border: none; }}
QToolButton[{PANEL_MENU_PROPERTY}="true"]:hover {{ color: {TEXT}; background-color: {BG_HOVER}; }}
QToolButton[{PANEL_MENU_PROPERTY}="true"]:pressed {{ color: white; background-color: {ACCENT}; }}
QFrame#panel_separator {{ background-color: {BORDER}; }}
"""

# Sketch colours (docs/PHASE2-PLAN.md, answer 4; the Fusion reference names
# roles, section 3). RGB 0-255; the scene converts to sRGB floats.
SKETCH_UNDER = (120, 170, 230)  # under-constrained curve, the sketch blue
SKETCH_CONSTRAINED = (225, 225, 225)  # fully constrained curve (neutral)
SKETCH_FIXED = (90, 200, 120)  # Fix constraint, green, no badge
SKETCH_SELECTED = (0, 170, 255)  # selection: a saturated bright blue, 4 px (Dwayne's chunk 2 check: the accent read like the sketch blue)
SKETCH_HOVER = (170, 220, 255)  # hover: whiter than the sketch blue, one pixel wider (chunk 2 check)
SKETCH_CONFLICT = (230, 80, 80)  # a JJ CAD theme choice: geometry held by conflicting constraints
SKETCH_TRIM_HIGHLIGHT = SKETCH_CONFLICT  # the piece Trim removes and the extension Extend adds (reference 6.2, 6.3: red; plan departure 39)
SKETCH_DIMENSION_TEXT = (216, 216, 216)
SKETCH_DIMENSION_LINE = (170, 170, 170)  # dimension, extension and leader lines, arrow heads
SKETCH_DIMENSION_FONT_PX = 12  # the label's fixed screen size at every zoom (plan 2.3)
SKETCH_PROFILE_FILL = (255, 255, 255)  # the translucent fill of a closed profile (chunk 2)
SKETCH_PROFILE_FILL_ALPHA = 0.08  # white at 8 percent over a closed profile (chunk 2)
SKETCH_PROFILE_SELECTED_ALPHA = 0.35  # a selected profile: the accent at 35 percent
SKETCH_GRID = (58, 58, 58)  # grid lines on the plane
SKETCH_GRID_MINOR = (48, 48, 48)  # a Fixed grid's minor lines between them, fainter (Grid Settings, chunk 6b item N20)
SKETCH_AXES = (104, 104, 104)  # the in-plane X and Y axes
SKETCH_CHECK = (90, 200, 120)  # the green check mark at a chain's current endpoint
ORIGIN_PLANE = (120, 170, 230)  # the three translucent squares while a plane is picked
ORIGIN_PLANE_ALPHA = 0.65  # transparency of those squares (1 is invisible)
SKETCH_LINE_WIDTH = 2.0
SKETCH_SELECTED_WIDTH = 4.0
SKETCH_POINT_SIZE = 7.0  # hollow endpoint dots, pixels across
SKETCH_MARKED_POINT_SIZE = 10.0  # a selected or hovered point: ring with a centre dot
SKETCH_BADGE = (190, 190, 190)  # constraint badges: light-grey outline pictograms (reference section 3)
SKETCH_INFERENCE = (80, 215, 235)  # snap markers, dashed tracking lines and the glyphs at the cursor: blue-cyan (reference section 3)
SKETCH_FIT_POINT = (150, 150, 150)  # a spline's interior fit points: grey (reference section 3)
SKETCH_HANDLE = (240, 200, 90)  # a selected spline's tangent and curvature handles: amber (a JJ CAD theme choice, departure 25)
SKETCH_COMB = (200, 120, 230)  # a spline's curvature comb: violet (a JJ CAD theme choice, departure 29)
SKETCH_TEXT_FRAME = (140, 140, 140)  # a text's dashed frame and corner points: grey (a JJ CAD theme choice, departure 32)
SKETCH_HOVER_WIDTH = 3.0
