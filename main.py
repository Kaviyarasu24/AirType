from __future__ import annotations

import sys
from pathlib import Path

from PyQt6.QtCore import QTimer
from PyQt6.QtGui import QAction, QIcon
from PyQt6.QtWidgets import QApplication, QMenu, QSystemTrayIcon

from core.app_controller import AppController
from core.config_manager import AppPaths, SettingsManager
from core.logging_setup import setup_logging
from ui.settings_window import SettingsWindow


def build_app_icon() -> QIcon:
    assets_dir = Path(__file__).resolve().parent / "assets"
    for filename in ("mic.png", "mic.ico"):
        icon_path = assets_dir / filename
        if icon_path.exists():
            return QIcon(str(icon_path))
    return QIcon()


def main() -> int:
    app = QApplication(sys.argv)
    app.setQuitOnLastWindowClosed(False)
    app.setApplicationName("AirType")
    app.setOrganizationName("AirType")

    paths = AppPaths.create_default()
    settings_manager = SettingsManager(paths)
    settings = settings_manager.load()
    logger = setup_logging(paths)
    logger.info("Application startup")

    controller = AppController(settings=settings, settings_manager=settings_manager, logger=logger)
    controller.start()

    tray_icon = QSystemTrayIcon(build_app_icon(), app)
    tray_icon.setToolTip("AirType")

    settings_window = SettingsWindow(settings_manager=settings_manager, controller=controller)

    menu = QMenu()
    open_settings_action = QAction("Settings", menu)
    open_settings_action.triggered.connect(settings_window.show)
    close_action = QAction("Close", menu)
    close_action.triggered.connect(app.quit)
    menu.addAction(open_settings_action)
    menu.addSeparator()
    menu.addAction(close_action)
    tray_icon.setContextMenu(menu)
    tray_icon.activated.connect(lambda reason: settings_window.show() if reason == QSystemTrayIcon.ActivationReason.Trigger else None)
    tray_icon.show()

    controller.transcription_ready.connect(lambda text: logger.info("Transcription inserted: %s", text))
    controller.error_occurred.connect(lambda message: tray_icon.showMessage("AirType", message, QSystemTrayIcon.MessageIcon.Warning, 3000))

    timer = QTimer()
    timer.setSingleShot(True)
    timer.timeout.connect(lambda: logger.info("AirType ready"))
    timer.start(0)

    exit_code = app.exec()
    controller.stop()
    settings_manager.save(settings)
    logger.info("Application shutdown")
    return exit_code


if __name__ == "__main__":
    raise SystemExit(main())
