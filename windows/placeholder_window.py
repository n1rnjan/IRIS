from PySide6.QtWidgets import QWidget, QVBoxLayout, QLabel
from PySide6.QtCore import Qt

class PlaceholderWindow(QWidget):
    """Temporary placeholder for missing IRIS modules."""

    def __init__(self, title="Module Coming Soon", parent=None):
        super().__init__(parent)
        layout = QVBoxLayout(self)
        label = QLabel(title)
        label.setAlignment(Qt.AlignCenter)
        label.setStyleSheet("font-size: 24px; color: #888; font-weight: bold;")
        layout.addWidget(label)

        desc = QLabel("This module is currently under development as part of the IRIS Windows App completion plan.")
        desc.setAlignment(Qt.AlignCenter)
        desc.setWordWrap(True)
        layout.addWidget(desc)
