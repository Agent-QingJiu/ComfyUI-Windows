# ComfyUI Windows

基于官方 [ComfyUI](https://github.com/Comfy-Org/ComfyUI) 的 Windows 安装与启动程序。

## 功能

- 基础模式：使用 CPU 启动 ComfyUI。
- 高级模式：自动检测 NVIDIA 显卡并使用 GPU 运行环境。
- 记住上一次选择的启动模式。
- 支持从 GitHub Releases 检查并安装本程序更新。
- Runtime、ComfyUI、配置、插件及更新文件保存在安装目录。
- 从 `Plugins` 目录加载 Python 插件；插件入口为 `register(window)`。
- 支持为 ComfyUI 模型目录创建 Windows 目录联接（Junction）。
- 主窗口、安装器和快捷方式使用 ComfyUI 官方图标。
- 程序及其启动的后台命令均以无控制台窗口方式运行。

## 安装

从 GitHub Actions 的构建产物或 Releases 下载 `ComfyUI-Setup.exe`，运行安装程序并选择安装目录。

首次启动后，选择 CPU 或 GPU 模式，点击“安装运行环境”。程序会在安装目录内准备独立 Python 运行环境并下载官方 ComfyUI。

## 官方项目

- ComfyUI 核心：https://github.com/Comfy-Org/ComfyUI
- 官方前端图标：https://github.com/Comfy-Org/ComfyUI_frontend

## 构建

GitHub Actions 可通过手动触发，或推送 `v*` 标签触发 Windows 安装程序构建。构建产物为 `ComfyUI-Setup.exe`。构建时会下载官方图标，并同时写入 EXE 图标和 PyInstaller 资源，供窗口左上角及安装器使用。

主程序使用 PyInstaller `--windowed` 构建；后台子进程统一使用 Windows 无控制台启动标志。仍需以实际 Windows 构建和运行测试确认所有环境下均无控制台闪现。
