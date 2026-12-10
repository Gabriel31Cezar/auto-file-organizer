import PyInstaller.__main__
from pathlib import Path


def build_executable() -> None:
    icon_path = Path("assets/icon.ico")
    if not icon_path.exists():
        raise FileNotFoundError("Execute create_icon.py antes de compilar para gerar assets/icon.ico.")

    PyInstaller.__main__.run([
        "main.py",
        "--name=AutoFileOrganizer-v4.0.0",
        "--onefile",
        "--windowed",
        f"--icon={icon_path}",
        "--add-data=assets;assets",
        "--collect-all=customtkinter",
        "--clean",
        "--noconfirm",
    ])
    print("Compilação da v4.0.0 concluída com sucesso!")


if __name__ == "__main__":
    build_executable()