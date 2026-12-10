import json
from pathlib import Path
from typing import Dict, List, Set


class ConfigManager:
    """Gerenciador de configuracoes, camadas dinamicas, grupos semanticos e protecao de projetos."""

    DEFAULT_PROJECT_MARKERS: Set[str] = {
        ".git",
        ".gitignore",
        "package.json",
        "requirements.txt",
        "pom.xml",
        "build.gradle",
        "Cargo.toml",
        "pyproject.toml",
        "docker-compose.yml",
        ".vscode",
        ".idea",
    }

    # Matriz de categorias com suporte completo a fotos RAW profissionais
    DEFAULT_CATEGORY_MAP: Dict[str, List[str]] = {
        "Imagens": [
            ".jpg", ".jpeg", ".png", ".gif", ".webp", ".bmp", ".svg", ".psd", ".ai",
            ".heic", ".tiff", ".tif", ".raw", ".cr2", ".cr3", ".nef", ".nrw",
            ".arw", ".srf", ".sr2", ".dng", ".raf", ".orf", ".rw2", ".pef", ".srw",
        ],
        "Documentos": [
            ".pdf", ".docx", ".doc", ".xlsx", ".xls", ".pptx", ".ppt",
            ".txt", ".csv", ".odt", ".ods", ".odp", ".rtf", ".md",
        ],
        "Videos": [".mp4", ".mkv", ".avi", ".mov", ".flv", ".wmv", ".webm"],
        "Audios": [".mp3", ".wav", ".flac", ".aac", ".ogg", ".m4a"],
        "Compactados": [".zip", ".rar", ".7z", ".tar", ".gz", ".iso"],
        "Instaladores": [".exe", ".msi", ".bat", ".cmd", ".apk"],
        "Codigo": [".py", ".js", ".ts", ".html", ".css", ".java", ".sql", ".json", ".xml"],
    }

    # Grupos semanticos para os chips de filtro rapido na interface
    SEMANTIC_FILTER_GROUPS: Dict[str, Set[str]] = {
        "Documentos": {".pdf", ".doc", ".docx", ".txt", ".rtf", ".odt", ".md"},
        "Apresentacoes": {".ppt", ".pptx", ".odp"},
        "Planilhas": {".xls", ".xlsx", ".csv", ".ods", ".sql", ".json"},
        "Fotos RAW": {
            ".raw", ".cr2", ".cr3", ".nef", ".nrw", ".arw", ".srf",
            ".sr2", ".dng", ".raf", ".orf", ".rw2", ".pef", ".srw",
        },
        "Imagens": {".jpg", ".jpeg", ".png", ".gif", ".webp", ".bmp", ".svg", ".psd", ".heic"},
        "Compactados": {".zip", ".rar", ".7z", ".tar", ".gz", ".iso", ".exe", ".msi"},
        "Codigo": {".py", ".js", ".ts", ".html", ".css", ".java", ".sql", ".json"},
    }

    # Perfis (Presets) de hierarquia de camadas
    LAYER_PRESETS: Dict[str, List[str]] = {
        "Cronologico Padrao (Categoria / Ano / Mes)": ["categoria", "ano", "mes"],
        "Cronologico Completo (Categoria / Ano / Mes / Data)": ["categoria", "ano", "mes", "data"],
        "Academico / Projetos (Categoria / Extensao)": ["categoria", "extensao"],
        "Semestral (Semestre / Categoria / Extensao)": ["semestre", "categoria", "extensao"],
        "Modo Plano (Apenas Categoria)": ["categoria"],
    }

    AVAILABLE_LAYER_TOKENS: List[str] = [
        "categoria",
        "extensao",
        "ano",
        "mes",
        "data",
        "semestre",
    ]

    def __init__(self, config_path: Path | None = None):
        if config_path is None:
            self.config_path = Path(__file__).resolve().parent.parent / "config" / "user_config.json"
        else:
            self.config_path = Path(config_path)

        self.config_path.parent.mkdir(parents=True, exist_ok=True)
        self.config_data: Dict = {}
        self.load_config()

    def load_config(self) -> Dict:
        """Carrega as configuracoes salvas ou inicializa com os padroes da v4.0.0."""
        default_state = {
            "protect_project_folders": True,
            "project_mode": "ignore",  # "ignore" ou "in_place"
            "project_markers": list(self.DEFAULT_PROJECT_MARKERS),
            "category_map": self.DEFAULT_CATEGORY_MAP,
            "active_layers": ["categoria", "ano", "mes"],
            "custom_rules": {},  # Ex: {"POO": "01_POO", "Banco de Dados": "02_Banco_de_Dados"}
        }

        if self.config_path.exists():
            try:
                with open(self.config_path, "r", encoding="utf-8") as f:
                    loaded = json.load(f)
                    # Garante retrocompatibilidade preenchendo chaves novas da v4.0.0
                    for key, value in default_state.items():
                        loaded.setdefault(key, value)
                    # Garante que novas categorias da v4 (ex: Codigo) existam
                    for cat, exts in self.DEFAULT_CATEGORY_MAP.items():
                        loaded["category_map"].setdefault(cat, exts)
                    self.config_data = loaded
                    return self.config_data
            except (json.JSONDecodeError, OSError, UnicodeDecodeError, ValueError) as e:
                print(f"Aviso: Nao foi possivel ler user_config.json ({e}). Usando padroes.")

        self.config_data = default_state
        self.save_config()
        return self.config_data

    def save_config(self) -> None:
        """Salva as configuracoes atuais no disco em formato JSON."""
        with open(self.config_path, "w", encoding="utf-8") as f:
            json.dump(self.config_data, f, indent=4, ensure_ascii=False)

    def is_project_directory(self, folder_path: Path) -> bool:
        """Verifica se um diretorio contem marcadores de projeto (ex: .git, package.json)."""
        if not self.config_data.get("protect_project_folders", True):
            return False

        if not folder_path.exists() or not folder_path.is_dir():
            return False

        markers = {m.lower() for m in self.config_data.get("project_markers", self.DEFAULT_PROJECT_MARKERS)}
        try:
            for item in folder_path.iterdir():
                if item.name.lower() in markers:
                    return True
        except OSError:
            return False

        return False

    def get_category_map(self) -> Dict[str, List[str]]:
        return self.config_data.get("category_map", self.DEFAULT_CATEGORY_MAP)

    def get_active_layers(self) -> List[str]:
        layers = self.config_data.get("active_layers", ["categoria", "ano", "mes"])
        return layers if layers else ["categoria"]

    def set_active_layers(self, layers: List[str]) -> None:
        valid_layers = [layer.lower() for layer in layers if layer.lower() in self.AVAILABLE_LAYER_TOKENS]
        self.config_data["active_layers"] = valid_layers if valid_layers else ["categoria"]
        self.save_config()