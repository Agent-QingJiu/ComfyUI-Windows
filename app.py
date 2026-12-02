from __future__ import annotations

import importlib.util
import json
import subprocess
import sys
import urllib.request
import webbrowser
from pathlib import Path

from PySide6.QtCore import QObject, QThread, Signal
from PySide6.QtGui import QIcon
from PySide6.QtWidgets import (
    QApplication, QFileDialog, QHBoxLayout, QLabel, QMainWindow, QMessageBox,
    QPushButton, QRadioButton, QVBoxLayout, QWidget,
)

import comfy_manager as manager

APP_VERSION = "0.1.0"
RELEASES_API = "https://api.github.com/repos/Agent-QingJiu/ComfyUI-Windows/releases/latest"
COMFY_URL = "http://127.0.0.1:8188"


def resource_path(relative_path: str) -> Path:
    """Resolve bundled resources in development and PyInstaller builds."""
    bundle_root = Path(getattr(sys, "_MEIPASS", Path(__file__).resolve().parent))
    return bundle_root / relative_path


def version_tuple(value: str) -> tuple[int, ...]:
    parts = []
    for item in value.lstrip("v").split("."):
        digits = "".join(ch for ch in item if ch.isdigit())
        parts.append(int(digits or 0))
    return tuple(parts)


class InstallWorker(QObject):
    progress = Signal(str)
    finished = Signal()
    failed = Signal(str)

    def __init__(self, mode: str):
        super().__init__()
        self.mode = mode

    def run(self):
        try:
            manager.install(self.mode, self.progress.emit)
            self.finished.emit()
        except Exception as exc:
            self.failed.emit(str(exc))


class MainWindow(QMainWindow):
    def __init__(self):
        super().__init__()
        self.setWindowTitle("ComfyUI")
        icon_path = resource_path("comfyui.ico")
        if icon_path.is_file():
            self.setWindowIcon(QIcon(str(icon_path)))
        self.resize(520, 300)
        self.process = None
        self.worker_thread = None
        self.worker = None

        config = manager.load_config()
        layout = QVBoxLayout()
        title = QLabel("ComfyUI")
        title.setStyleSheet("font-size: 26px; font-weight: 600;")
        layout.addWidget(title)

        self.status = QLabel("状态：未启动")
        layout.addWidget(self.status)

        modes = QHBoxLayout()
        self.cpu = QRadioButton("基础模式（CPU）")
        self.gpu = QRadioButton("高级模式（GPU）")
        (self.cpu if config.get("last_mode") == "cpu" else self.gpu).setChecked(True)
        modes.addWidget(self.cpu)
        modes.addWidget(self.gpu)
        layout.addLayout(modes)

        actions = QHBoxLayout()
        self.install_button = QPushButton("安装运行环境")
        self.start_button = QPushButton("启动")
        self.stop_button = QPushButton("停止")
        actions.addWidget(self.install_button)
        actions.addWidget(self.start_button)
        actions.addWidget(self.stop_button)
        layout.addLayout(actions)

        links = QHBoxLayout()
        self.open_button = QPushButton("打开 ComfyUI")
        self.link_button = QPushButton("模型软连接")
        links.addWidget(self.open_button)
        links.addWidget(self.link_button)
        layout.addLayout(links)

        self.update_label = QLabel("软件版本：" + APP_VERSION)
        layout.addWidget(self.update_label)

        container = QWidget()
        container.setLayout(layout)
        self.setCentralWidget(container)

        self.install_button.clicked.connect(self.install)
        self.start_button.clicked.connect(self.start)
        self.stop_button.clicked.connect(self.stop)
        self.open_button.clicked.connect(lambda: webbrowser.open(COMFY_URL))
        self.link_button.clicked.connect(self.model_link)

        self.load_plugins()
        self.check_update()

    def selected_mode(self) -> str:
        mode = "cpu" if self.cpu.isChecked() else "gpu"
        config = manager.load_config()
        config["last_mode"] = mode
        manager.save_config(config)
        return mode

    def install(self):
        mode = self.selected_mode()
        self.install_button.setEnabled(False)
        self.start_button.setEnabled(False)
        self.worker_thread = QThread(self)
        self.worker = InstallWorker(mode)
        self.worker.moveToThread(self.worker_thread)
        self.worker_thread.started.connect(self.worker.run)
        self.worker.progress.connect(self.on_progress)
        self.worker.finished.connect(self.install_done)
        self.worker.failed.connect(self.install_failed)
        self.worker.finished.connect(self.worker_thread.quit)
        self.worker.failed.connect(self.worker_thread.quit)
        self.worker_thread.start()

    def on_progress(self, message: str):
        self.status.setText("状态：" + message)

    def install_done(self):
        self.install_button.setEnabled(True)
        self.start_button.setEnabled(True)
        self.status.setText("状态：安装完成")
        QMessageBox.information(self, "ComfyUI", "安装完成")

    def install_failed(self, message: str):
        self.install_button.setEnabled(True)
        self.start_button.setEnabled(True)
        self.status.setText("状态：安装失败")
        QMessageBox.critical(self, "安装失败", message)

    def start(self):
        try:
            mode = self.selected_mode()
            if not manager.comfy_dir().exists() or not manager.python_exe().exists():
                answer = QMessageBox.question(self, "ComfyUI", "尚未安装，是否立即安装？")
                if answer == QMessageBox.StandardButton.Yes:
                    self.install()
                return
            config = manager.load_config()
            expected_backend = "gpu" if mode == "gpu" and manager.detect_nvidia() else "cpu"
            if config.get("runtime_mode") != expected_backend:
                answer = QMessageBox.question(
                    self, "ComfyUI",
                    "当前运行环境与所选启动模式不一致，需要安装对应的运行组件。现在安装吗？",
                )
                if answer == QMessageBox.StandardButton.Yes:
                    self.install()
                return
            self.process = manager.start(mode)
            self.status.setText("状态：运行中（" + ("CPU" if mode == "cpu" else "GPU") + "）")
            webbrowser.open(COMFY_URL)
        except Exception as exc:
            QMessageBox.critical(self, "启动失败", str(exc))

    def stop(self):
        if self.process and self.process.poll() is None:
            self.process.terminate()
            try:
                self.process.wait(timeout=5)
            except subprocess.TimeoutExpired:
                self.process.kill()
                self.process.wait()
            self.process = None
        self.status.setText("状态：已停止")

    def model_link(self):
        source = QFileDialog.getExistingDirectory(self, "选择模型实际存放目录")
        if not source:
            return
        target = QFileDialog.getExistingDirectory(self, "选择 ComfyUI 模型分类目录")
        if not target:
            return
        link_name, ok = self._ask_link_name()
        if not ok or not link_name:
            return
        try:
            manager.create_model_link(source, str(Path(target) / link_name))
            QMessageBox.information(self, "ComfyUI", "模型软连接已创建")
        except Exception as exc:
            QMessageBox.critical(self, "创建失败", str(exc))

    def _ask_link_name(self):
        from PySide6.QtWidgets import QInputDialog
        return QInputDialog.getText(self, "模型软连接", "链接目录名称：")

    def load_plugins(self):
        plugin_dir = manager.app_root() / "Plugins"
        plugin_dir.mkdir(exist_ok=True)
        for file in plugin_dir.glob("*.py"):
            try:
                spec = importlib.util.spec_from_file_location("comfy_plugin_" + file.stem, file)
                if spec and spec.loader:
                    module = importlib.util.module_from_spec(spec)
                    spec.loader.exec_module(module)
                    register = getattr(module, "register", None)
                    if callable(register):
                        register(self)
            except Exception:
                continue

    def check_update(self):
        try:
            request = urllib.request.Request(RELEASES_API, headers={"User-Agent": "ComfyUI-Windows"})
            with urllib.request.urlopen(request, timeout=8) as response:
                release = json.loads(response.read().decode("utf-8"))
            latest = release.get("tag_name", "")
            if not latest or version_tuple(latest) <= version_tuple(APP_VERSION):
                return
            assets = release.get("assets", [])
            installer = next((a for a in assets if a.get("name") == "ComfyUI-Setup.exe"), None)
            if not installer:
                return
            answer = QMessageBox.question(
                self, "ComfyUI 更新",
                f"发现新版本 {latest}，是否下载并安装更新？",
            )
            if answer != QMessageBox.StandardButton.Yes:
                return
            self.status.setText("状态：正在下载更新…")
            target = manager.app_root() / "Updates" / "ComfyUI-Setup.exe"
            manager._download(installer["browser_download_url"], target)
            subprocess.Popen(
                [str(target), "/SILENT", "/CLOSEAPPLICATIONS", "/RESTARTAPPLICATIONS"],
                creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0),
                close_fds=True,
            )
            QApplication.quit()
        except Exception:
            # No published release yet, or update service is temporarily unavailable.
            return


if __name__ == "__main__":
    app = QApplication(sys.argv)
    app_icon = resource_path("comfyui.ico")
    if app_icon.is_file():
        app.setWindowIcon(QIcon(str(app_icon)))
    window = MainWindow()
    window.show()
    sys.exit(app.exec())
