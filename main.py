import argparse
import sys
from pathlib import Path

from app.core.analyzer import DirectoryAnalyzer
from app.core.config_manager import ConfigManager
from app.core.organizer import organize_selected_files


def run_headless_auto_organization(target_folder: str) -> None:
    """Executa a organizacao automaticamente em segundo plano sem abrir janela grafica."""
    folder = Path(target_folder).resolve()
    if not folder.exists() or not folder.is_dir():
        return

    config = ConfigManager()
    analyzer = DirectoryAnalyzer(config)
    analysis = analyzer.analyze_directory(str(folder))
    files_to_move = analysis.get("files", [])

    if not files_to_move:
        return

    organize_selected_files(
        target_path=str(folder),
        selected_files=files_to_move,
        custom_layers=config.get_active_layers(),
    )


def main() -> None:
    parser = argparse.ArgumentParser(description="Auto File Organizer v4.0.0")
    parser.add_argument("--auto", type=str, help="Executa organizacao automatica na pasta indicada")
    args, _ = parser.parse_known_args()

    if args.auto:
        run_headless_auto_organization(args.auto)
        sys.exit(0)

    from app.gui.main_window import App

    app = App()
    app.mainloop()


if __name__ == "__main__":
    main()