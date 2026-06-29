from __future__ import annotations

from PyQt6.QtCore import Qt
from PyQt6.QtWidgets import (
    QCheckBox,
    QDialog,
    QFileDialog,
    QFormLayout,
    QHBoxLayout,
    QLabel,
    QLineEdit,
    QPushButton,
    QSpinBox,
    QWidget,
    QVBoxLayout,
)

from core.config_manager import AppSettings, SettingsManager


class SettingsWindow(QDialog):
    def __init__(self, settings_manager: SettingsManager, controller, parent=None) -> None:
        super().__init__(parent)
        self.settings_manager = settings_manager
        self.controller = controller
        self.settings: AppSettings = controller.settings
        self.setWindowTitle("AirType Settings")
        self.setModal(False)
        self.setMinimumWidth(520)

        self.credentials_input = QLineEdit(self)
        self.microphone_input = QLineEdit(self)
        self.language_input = QLineEdit(self)
        self.hotkey_input = QLineEdit(self)
        self.startup_checkbox = QCheckBox("Start with Windows", self)
        self.floating_checkbox = QCheckBox("Enable floating microphone icon", self)
        self.streaming_checkbox = QCheckBox("Use streaming recognition", self)
        self.sample_rate_input = QSpinBox(self)
        self.sample_rate_input.setRange(8000, 48000)
        self.sample_rate_input.setSingleStep(1000)
        self.channels_input = QSpinBox(self)
        self.channels_input.setRange(1, 2)
        self.focus_poll_input = QSpinBox(self)
        self.focus_poll_input.setRange(25, 1000)
        self.focus_poll_input.setSingleStep(5)

        self._build_ui()
        self._load_settings()

    def _build_ui(self) -> None:
        form = QFormLayout()
        form.setLabelAlignment(Qt.AlignmentFlag.AlignRight)

        credential_row = QHBoxLayout()
        credential_row.addWidget(self.credentials_input)
        browse_button = QPushButton("Browse")
        browse_button.clicked.connect(self._browse_credentials)
        credential_row.addWidget(browse_button)
        credential_container = QWidget(self)
        credential_container_layout = QVBoxLayout(credential_container)
        credential_container_layout.setContentsMargins(0, 0, 0, 0)
        credential_container_layout.addLayout(credential_row)

        form.addRow("Google credentials", credential_container)
        form.addRow("Microphone", self.microphone_input)
        form.addRow("Speech language", self.language_input)
        form.addRow("Hotkey", self.hotkey_input)
        form.addRow("Sample rate", self.sample_rate_input)
        form.addRow("Recording channels", self.channels_input)
        form.addRow("Focus poll interval (ms)", self.focus_poll_input)
        form.addRow(self.startup_checkbox)
        form.addRow(self.floating_checkbox)
        form.addRow(self.streaming_checkbox)

        button_row = QHBoxLayout()
        button_row.addStretch(1)
        save_button = QPushButton("Save")
        cancel_button = QPushButton("Cancel")
        save_button.clicked.connect(self._save)
        cancel_button.clicked.connect(self.reject)
        button_row.addWidget(save_button)
        button_row.addWidget(cancel_button)

        layout = QVBoxLayout(self)
        header = QLabel("Configure dictation, device selection, and startup behavior.")
        header.setWordWrap(True)
        layout.addWidget(header)
        layout.addLayout(form)
        layout.addLayout(button_row)

    def _browse_credentials(self) -> None:
        file_path, _ = QFileDialog.getOpenFileName(self, "Select Google credentials", "", "JSON Files (*.json)")
        if file_path:
            self.credentials_input.setText(file_path)

    def _load_settings(self) -> None:
        self.credentials_input.setText(self.settings.credentials_file)
        self.microphone_input.setText(self.settings.microphone_name)
        self.language_input.setText(self.settings.language_code)
        self.hotkey_input.setText(self.settings.hotkey)
        self.startup_checkbox.setChecked(self.settings.startup_with_windows)
        self.floating_checkbox.setChecked(self.settings.enable_floating_icon)
        self.streaming_checkbox.setChecked(self.settings.use_streaming_recognition)
        self.sample_rate_input.setValue(self.settings.sample_rate)
        self.channels_input.setValue(self.settings.recording_channels)
        self.focus_poll_input.setValue(self.settings.focus_poll_interval_ms)

    def _save(self) -> None:
        self.settings.credentials_file = self.credentials_input.text().strip()
        self.settings.microphone_name = self.microphone_input.text().strip()
        self.settings.language_code = self.language_input.text().strip() or "en-US"
        self.settings.hotkey = self.hotkey_input.text().strip() or "ctrl+alt+space"
        self.settings.startup_with_windows = self.startup_checkbox.isChecked()
        self.settings.enable_floating_icon = self.floating_checkbox.isChecked()
        self.settings.use_streaming_recognition = self.streaming_checkbox.isChecked()
        self.settings.sample_rate = self.sample_rate_input.value()
        self.settings.recording_channels = self.channels_input.value()
        self.settings.focus_poll_interval_ms = self.focus_poll_input.value()

        self.settings_manager.save(self.settings)
        self.controller.apply_settings(self.settings)
        self.accept()
