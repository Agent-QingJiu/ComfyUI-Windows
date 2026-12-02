from __future__ import annotations

import json
import shutil
import subprocess
import sys
import urllib.request
import zipfile
from pathlib import Path

PYTHON_VERSION = "3.11.9"
PYTHON_EMBED_URL = f"https://www.python.org/ftp/python/{PYTHON_VERSION}/python-{PYTHON_VERSION}-embed-amd64.zip"
GET_PIP_URL = "https://bootstrap.pypa.io/get-pip.py"
TORCH_CPU = "https://download.pytorch.org/whl/cpu"
TORCH_CUDA = "https://download.pytorch.org/whl/cu128"


def app_root() -> Path:
    if getattr(sys, "frozen", False):
        return Path(sys.executable).resolve().parent
    return Path(__file__).resolve().parent


def data_root() -> Path:
    return app_root() / "Data"


def config_path() -> Path:
    return data_root() / "config.json"


def load_config() -> dict:
    path = config_path()
    if path.exists():
        try:
            return json.loads(path.read_text(encoding="utf-8"))
        except (OSError, json.JSONDecodeError):
            pass
    return {"last_mode": "gpu"}


def save_config(config: dict) -> None:
    data_root().mkdir(parents=True, exist_ok=True)
    config_path().write_text(json.dumps(config, ensure_ascii=False, indent=2), encoding="utf-8")


def comfy_dir() -> Path:
    return app_root() / "ComfyUI"


def runtime_dir() -> Path:
    return app_root() / "Runtime"


def python_exe() -> Path:
    return runtime_dir() / "python.exe"


def detect_nvidia() -> bool:
    candidates = [
        shutil.which("nvidia-smi"),
        r"C:\Program Files\NVIDIA Corporation\NVSMI\nvidia-smi.exe",
        r"C:\Windows\System32\nvidia-smi.exe",
    ]
    for executable in (item for item in candidates if item):
        try:
            result = subprocess.run(
                [executable, "-L"],
                capture_output=True,
                text=True,
                timeout=8,
                creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0),
            )
            if result.returncode == 0 and result.stdout.strip():
                return True
        except (OSError, subprocess.SubprocessError):
            continue
    return False


def _download(url: str, destination: Path, progress=None) -> None:
    destination.parent.mkdir(parents=True, exist_ok=True)
    request = urllib.request.Request(url, headers={"User-Agent": "ComfyUI-Windows"})
    with urllib.request.urlopen(request, timeout=60) as response, destination.open("wb") as output:
        total = int(response.headers.get("Content-Length", "0"))
        done = 0
        while True:
            chunk = response.read(1024 * 1024)
            if not chunk:
                break
            output.write(chunk)
            done += len(chunk)
            if progress:
                progress(done, total)


def _run(command: list[str], cwd: Path | None = None) -> None:
    result = subprocess.run(
        command,
        cwd=str(cwd) if cwd else None,
        stdout=subprocess.PIPE,
        stderr=subprocess.STDOUT,
        text=True,
        encoding="utf-8",
        errors="replace",
        creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0),
    )
    if result.returncode:
        raise RuntimeError(result.stdout[-12000:] or f"Command failed: {command[0]}")


def install(mode: str, progress=None) -> None:
    root = app_root()
    root.mkdir(parents=True, exist_ok=True)
    runtime = runtime_dir()
    runtime.mkdir(parents=True, exist_ok=True)
    temp = root / "Updates"
    temp.mkdir(parents=True, exist_ok=True)

    def report(message: str):
        if progress:
            progress(message)

    if not python_exe().exists():
        report("正在下载 Python 运行环境…")
        archive = temp / "python-embed.zip"
        _download(PYTHON_EMBED_URL, archive)
        with zipfile.ZipFile(archive) as zf:
            zf.extractall(runtime)
        pth = runtime / f"python{PYTHON_VERSION[:4].replace('.', '')}._pth"
        if not pth.exists():
            candidates = list(runtime.glob("python*._pth"))
            if not candidates:
                raise RuntimeError("Python 运行环境文件不完整")
            pth = candidates[0]
        lines = pth.read_text(encoding="utf-8").splitlines()
        if "Lib/site-packages" not in lines:
            lines.append("Lib/site-packages")
        if "import site" not in lines:
            lines.append("import site")
        pth.write_text("\n".join(lines) + "\n", encoding="utf-8")
        (runtime / "Lib" / "site-packages").mkdir(parents=True, exist_ok=True)
        report("正在配置 Python 包管理器…")
        get_pip = temp / "get-pip.py"
        _download(GET_PIP_URL, get_pip)
        _run([str(python_exe()), str(get_pip), "--no-warn-script-location"])

    if not comfy_dir().exists():
        report("正在下载官方 ComfyUI…")
        archive = temp / "comfyui-main.zip"
        _download("https://codeload.github.com/Comfy-Org/ComfyUI/zip/refs/heads/master", archive)
        extract = temp / "comfyui-source"
        if extract.exists():
            shutil.rmtree(extract)
        extract.mkdir()
        with zipfile.ZipFile(archive) as zf:
            zf.extractall(extract)
        candidates = list(extract.glob("ComfyUI-*"))
        if not candidates:
            raise RuntimeError("未能取得官方 ComfyUI 源码")
        candidates[0].rename(comfy_dir())

    report("正在安装 PyTorch…")
    has_nvidia = detect_nvidia()
    use_gpu = mode == "gpu" and has_nvidia
    index = TORCH_CUDA if use_gpu else TORCH_CPU
    _run([str(python_exe()), "-m", "pip", "install", "--upgrade", "pip"])
    _run([
        str(python_exe()), "-m", "pip", "install",
        "--upgrade", "torch", "torchvision", "torchaudio", "--index-url", index,
    ])
    report("正在安装 ComfyUI 依赖…")
    _run([str(python_exe()), "-m", "pip", "install", "-r", str(comfy_dir() / "requirements.txt")])
    config = load_config()
    config["runtime_mode"] = "gpu" if use_gpu else "cpu"
    config["last_mode"] = mode
    save_config(config)
    report("安装完成")


def start(mode: str) -> subprocess.Popen:
    if not comfy_dir().exists() or not python_exe().exists():
        raise RuntimeError("尚未安装 ComfyUI")
    args = [str(python_exe()), str(comfy_dir() / "main.py")]
    if mode == "cpu":
        args.append("--cpu")
    return subprocess.Popen(
        args,
        cwd=str(comfy_dir()),
        stdout=subprocess.DEVNULL,
        stderr=subprocess.DEVNULL,
        creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0),
    )


def create_model_link(source: str, target: str) -> None:
    src = Path(source).resolve()
    dst = Path(target)
    if not src.is_dir():
        raise RuntimeError("模型源目录不存在")
    if dst.exists() or dst.is_symlink():
        raise RuntimeError("目标目录已存在")
    dst.parent.mkdir(parents=True, exist_ok=True)
    result = subprocess.run(
        ["cmd.exe", "/d", "/c", "mklink", "/J", str(dst), str(src)],
        capture_output=True,
        text=True,
        creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0),
    )
    if result.returncode:
        raise RuntimeError(result.stdout + result.stderr)
