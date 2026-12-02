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

## 安装

从 GitHub Actions 的构建产物或 Releases 下载 `ComfyUI-Setup.exe`，运行安装程序并选择安装目录。

首次启动后，选择 CPU 或 GPU 模式，点击“安装 / 更新环境”。程序会在安装目录内准备独立 Python 运行环境并下载官方 ComfyUI。

## 官方项目

- ComfyUI 核心：https://github.com/Comfy-Org/ComfyUI
- 官方前端图标：https://github.com/Comfy-Org/ComfyUI_frontend

## 构建

GitHub Actions 可通过手动触发，或推送 `v*` 标签触发 Windows 安装程序构建。构建产物为 `ComfyUI-Setup.exe`。
