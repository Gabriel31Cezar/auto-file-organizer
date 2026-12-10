import threading
import tkinter as tk
from pathlib import Path
from tkinter import filedialog, messagebox
from typing import Any, Dict, List, Set

import customtkinter as ctk
from PIL import Image, ImageTk

from app.core.analyzer import DirectoryAnalyzer
from app.core.config_manager import ConfigManager
from app.core.history_logger import HistoryLogger
from app.core.organizer import organize_selected_files
from app.core.scheduler import WindowsTaskScheduler
from app.utils.resource_path import get_resource_path

ctk.set_appearance_mode("Dark")
ctk.set_default_color_theme("blue")


class App(ctk.CTk):
    """Interface principal unificada e moderna do Auto File Organizer v4.0.0."""

    ITEMS_PER_PAGE = 100

    def __init__(self):
        super().__init__()

        self.title("Auto File Organizer v4.0.0")
        self.geometry("1040x680")
        self.minsize(960, 620)

        # Aplica o icone oficial em Alta Definicao (iconphoto evita o downgrade 16x16 do Tkinter)
        logo_png = get_resource_path("assets/logo.png")
        icon_ico = get_resource_path("assets/icon.ico")

        if logo_png.exists():
            try:
                pil_logo = Image.open(logo_png).resize((64, 64), Image.Resampling.LANCZOS)
                icon_photo: Any = ImageTk.PhotoImage(pil_logo)
                self._app_icon_photo = icon_photo
                self.iconphoto(True, icon_photo)
            except (tk.TclError, OSError):
                pass

        if icon_ico.exists():
            try:
                self.iconbitmap(str(icon_ico))
            except (tk.TclError, OSError):
                pass

        self.config_manager = ConfigManager()
        self.all_files: List[Dict[str, Any]] = []
        self.filtered_files: List[Dict[str, Any]] = []
        self.selected_paths: Set[str] = set()
        self.current_page: int = 0
        self.active_filter_label: str = "Todos"

        self.category_entries: Dict[str, ctk.CTkEntry] = {}
        self.layer_tokens: List[str] = list(self.config_manager.get_active_layers())

        self._build_layout()
        self._show_view("organize")

    # =========================================================================
    # ESTRUTURA PRINCIPAL (SIDEBAR + ÁREA DE CONTEÚDO)
    # =========================================================================
    def _build_layout(self) -> None:
        self.grid_columnconfigure(1, weight=1)
        self.grid_rowconfigure(0, weight=1)

        # --- SIDEBAR LATERAL ---
        self.sidebar = ctk.CTkFrame(self, width=220, corner_radius=0, fg_color="#14181F")
        self.sidebar.grid(row=0, column=0, sticky="nsew")
        self.sidebar.grid_rowconfigure(6, weight=1)

        brand_title = ctk.CTkLabel(
            self.sidebar,
            text="Auto File Organizer",
            font=ctk.CTkFont(size=18, weight="bold"),
            text_color="#F8FAFC",
        )
        brand_title.grid(row=0, column=0, padx=20, pady=(24, 2), sticky="w")

        version_badge = ctk.CTkLabel(
            self.sidebar,
            text="v4.0.0  •  High Performance",
            font=ctk.CTkFont(size=11, weight="bold"),
            text_color="#38BDF8",
        )
        version_badge.grid(row=1, column=0, padx=20, pady=(0, 24), sticky="w")

        self.nav_btn_organize = ctk.CTkButton(
            self.sidebar,
            text="  Organizar & Selecionar",
            height=40,
            corner_radius=8,
            anchor="w",
            font=ctk.CTkFont(size=13, weight="bold"),
            command=lambda: self._show_view("organize"),
        )
        self.nav_btn_organize.grid(row=2, column=0, padx=14, pady=6, sticky="ew")

        self.nav_btn_layers = ctk.CTkButton(
            self.sidebar,
            text="  Camadas & Regras",
            height=40,
            corner_radius=8,
            anchor="w",
            font=ctk.CTkFont(size=13, weight="bold"),
            command=lambda: self._show_view("layers"),
        )
        self.nav_btn_layers.grid(row=3, column=0, padx=14, pady=6, sticky="ew")

        self.nav_btn_schedule = ctk.CTkButton(
            self.sidebar,
            text="  Agendamento & Undo",
            height=40,
            corner_radius=8,
            anchor="w",
            font=ctk.CTkFont(size=13, weight="bold"),
            command=lambda: self._show_view("schedule"),
        )
        self.nav_btn_schedule.grid(row=4, column=0, padx=14, pady=6, sticky="ew")

        # Card informativo na base da sidebar
        info_card = ctk.CTkFrame(self.sidebar, fg_color="#1E242E", corner_radius=10)
        info_card.grid(row=7, column=0, padx=14, pady=18, sticky="ew")

        ctk.CTkLabel(
            info_card,
            text="Hierarquia Ativa:",
            font=ctk.CTkFont(size=11, weight="bold"),
            text_color="#94A3B8",
        ).pack(padx=12, pady=(10, 2), anchor="w")

        self.sidebar_layers_label = ctk.CTkLabel(
            info_card,
            text=self._format_layers_preview(),
            font=ctk.CTkFont(size=11),
            text_color="#E2E8F0",
            wraplength=170,
            justify="left",
        )
        self.sidebar_layers_label.pack(padx=12, pady=(0, 10), anchor="w")

        # --- CONTAINER DE PÁGINAS ---
        self.content_container = ctk.CTkFrame(self, corner_radius=0, fg_color="#0F1218")
        self.content_container.grid(row=0, column=1, sticky="nsew")
        self.content_container.grid_columnconfigure(0, weight=1)
        self.content_container.grid_rowconfigure(0, weight=1)

        self.view_organize = ctk.CTkFrame(self.content_container, fg_color="transparent")
        self.view_layers = ctk.CTkFrame(self.content_container, fg_color="transparent")
        self.view_schedule = ctk.CTkFrame(self.content_container, fg_color="transparent")

        self._build_organize_view()
        self._build_layers_view()
        self._build_schedule_view()

    def _show_view(self, view_name: str) -> None:
        for view in (self.view_organize, self.view_layers, self.view_schedule):
            view.grid_forget()

        inactive_fg = "transparent"
        active_fg = "#2563EB"

        self.nav_btn_organize.configure(fg_color=active_fg if view_name == "organize" else inactive_fg)
        self.nav_btn_layers.configure(fg_color=active_fg if view_name == "layers" else inactive_fg)
        self.nav_btn_schedule.configure(fg_color=active_fg if view_name == "schedule" else inactive_fg)

        if view_name == "organize":
            self.view_organize.grid(row=0, column=0, sticky="nsew", padx=22, pady=18)
        elif view_name == "layers":
            self.view_layers.grid(row=0, column=0, sticky="nsew", padx=22, pady=18)
        elif view_name == "schedule":
            self._refresh_scheduler_status()
            self.view_schedule.grid(row=0, column=0, sticky="nsew", padx=22, pady=18)

    # =========================================================================
    # VIEW 1: ORGANIZAR & SELECIONAR (ALTA VELOCIDADE + PAGINAÇÃO)
    # =========================================================================
    def _build_organize_view(self) -> None:
        self.view_organize.grid_columnconfigure(0, weight=1)
        self.view_organize.grid_rowconfigure(3, weight=1)

        # Card 1: Seletor de Diretório
        dir_card = ctk.CTkFrame(self.view_organize, fg_color="#171C24", corner_radius=12, border_width=1, border_color="#262E3B")
        dir_card.grid(row=0, column=0, sticky="ew", pady=(0, 12))
        dir_card.grid_columnconfigure(0, weight=1)

        self.path_entry = ctk.CTkEntry(
            dir_card,
            placeholder_text="Selecione a pasta que deseja analisar e organizar...",
            height=38,
            border_color="#2D3748",
        )
        self.path_entry.grid(row=0, column=0, padx=(14, 8), pady=12, sticky="ew")

        self.browse_button = ctk.CTkButton(
            dir_card,
            text="Procurar Pasta",
            width=125,
            height=38,
            fg_color="#2D3748",
            hover_color="#3B475C",
            command=self.select_folder,
        )
        self.browse_button.grid(row=0, column=1, padx=4, pady=12)

        self.analyze_button = ctk.CTkButton(
            dir_card,
            text="Analisar Agora",
            width=135,
            height=38,
            font=ctk.CTkFont(weight="bold"),
            fg_color="#2563EB",
            hover_color="#1D4ED8",
            command=self.start_analysis_thread,
        )
        self.analyze_button.grid(row=0, column=2, padx=(4, 14), pady=12)

        # Card 2: Métricas Rápidas
        metrics_row = ctk.CTkFrame(self.view_organize, fg_color="transparent")
        metrics_row.grid(row=1, column=0, sticky="ew", pady=(0, 10))
        for i in range(4):
            metrics_row.grid_columnconfigure(i, weight=1)

        self.metric_total_val = self._create_metric_card(metrics_row, 0, "Arquivos Elegíveis", "0")
        self.metric_size_val = self._create_metric_card(metrics_row, 1, "Volume Total", "0 B")
        self.metric_selected_val = self._create_metric_card(metrics_row, 2, "Marcados p/ Mover", "0")
        self.metric_projects_val = self._create_metric_card(metrics_row, 3, "Projetos Detectados", "0")

        # Card 3: Barra de Filtros Semânticos + Busca
        filter_card = ctk.CTkFrame(self.view_organize, fg_color="#171C24", corner_radius=12, border_width=1, border_color="#262E3B")
        filter_card.grid(row=2, column=0, sticky="ew", pady=(0, 10))

        top_filter = ctk.CTkFrame(filter_card, fg_color="transparent")
        top_filter.pack(fill="x", padx=12, pady=(10, 6))

        self.search_entry = ctk.CTkEntry(
            top_filter,
            placeholder_text="Buscar por nome ou extensão (ex: .pdf, .cr2, POO)...",
            width=320,
            height=32,
        )
        self.search_entry.pack(side="left", padx=(0, 8))
        self.search_entry.bind("<KeyRelease>", lambda _e: self._apply_filters())

        ctk.CTkButton(
            top_filter,
            text="Marcar Filtrados",
            width=120,
            height=32,
            fg_color="#1E3A8A",
            hover_color="#1D4ED8",
            command=self._select_filtered,
        ).pack(side="left", padx=4)

        ctk.CTkButton(
            top_filter,
            text="Desmarcar Filtrados",
            width=135,
            height=32,
            fg_color="#334155",
            hover_color="#475569",
            command=self._deselect_filtered,
        ).pack(side="left", padx=4)

        # Chips de Grupos Semânticos
        self.chips_frame = ctk.CTkFrame(filter_card, fg_color="transparent")
        self.chips_frame.pack(fill="x", padx=12, pady=(2, 10))
        self._render_semantic_chips({})

        # Card 4: Lista Paginada de Alta Performance
        list_card = ctk.CTkFrame(self.view_organize, fg_color="#171C24", corner_radius=12, border_width=1, border_color="#262E3B")
        list_card.grid(row=3, column=0, sticky="nsew", pady=(0, 10))
        list_card.grid_columnconfigure(0, weight=1)
        list_card.grid_rowconfigure(1, weight=1)

        list_header = ctk.CTkFrame(list_card, fg_color="#1E2530", corner_radius=8)
        list_header.grid(row=0, column=0, sticky="ew", padx=10, pady=(10, 4))

        self.page_info_label = ctk.CTkLabel(
            list_header,
            text="Nenhum arquivo carregado. Selecione uma pasta e clique em Analisar.",
            font=ctk.CTkFont(size=12, weight="bold"),
            text_color="#CBD5E1",
        )
        self.page_info_label.pack(side="left", padx=12, pady=6)

        self.btn_next_page = ctk.CTkButton(
            list_header, text="Próxima >", width=85, height=26, command=self._next_page
        )
        self.btn_next_page.pack(side="right", padx=(4, 10), pady=5)

        self.btn_prev_page = ctk.CTkButton(
            list_header, text="< Anterior", width=85, height=26, command=self._prev_page
        )
        self.btn_prev_page.pack(side="right", padx=4, pady=5)

        self.scroll_list = ctk.CTkScrollableFrame(list_card, fg_color="transparent")
        self.scroll_list.grid(row=1, column=0, sticky="nsew", padx=8, pady=(0, 8))

        # Rodapé: Progresso e Botão Executar
        footer = ctk.CTkFrame(self.view_organize, fg_color="transparent")
        footer.grid(row=4, column=0, sticky="ew")
        footer.grid_columnconfigure(0, weight=1)

        self.progress_bar = ctk.CTkProgressBar(footer, height=10)
        self.progress_bar.grid(row=0, column=0, sticky="ew", pady=(0, 6))
        self.progress_bar.set(0)

        bottom_bar = ctk.CTkFrame(footer, fg_color="transparent")
        bottom_bar.grid(row=1, column=0, sticky="ew")

        self.status_label = ctk.CTkLabel(
            bottom_bar,
            text="Pronto para analisar.",
            font=ctk.CTkFont(size=12),
            text_color="#94A3B8",
        )
        self.status_label.pack(side="left")

        self.execute_button = ctk.CTkButton(
            bottom_bar,
            text="Organizar Arquivos Marcados",
            height=40,
            width=240,
            font=ctk.CTkFont(size=13, weight="bold"),
            fg_color="#16A34A",
            hover_color="#15803D",
            command=self.start_organization_thread,
        )
        self.execute_button.pack(side="right")

    @staticmethod
    def _create_metric_card(parent, col: int, title: str, initial_value: str) -> ctk.CTkLabel:
        card = ctk.CTkFrame(parent, fg_color="#171C24", corner_radius=10, border_width=1, border_color="#262E3B")
        pad_left = 0 if col == 0 else 5
        pad_right = 0 if col == 3 else 5
        card.grid(row=0, column=col, sticky="ew", padx=(pad_left, pad_right))

        ctk.CTkLabel(card, text=title, font=ctk.CTkFont(size=11), text_color="#94A3B8").pack(
            padx=12, pady=(8, 0), anchor="w"
        )
        val_lbl = ctk.CTkLabel(card, text=initial_value, font=ctk.CTkFont(size=17, weight="bold"), text_color="#F8FAFC")
        val_lbl.pack(padx=12, pady=(0, 8), anchor="w")
        return val_lbl

    def _render_semantic_chips(self, semantic_counts: Dict[str, int]) -> None:
        for widget in self.chips_frame.winfo_children():
            widget.destroy()

        groups = ["Todos"] + list(self.config_manager.SEMANTIC_FILTER_GROUPS.keys())
        for grp in groups:
            count = len(self.all_files) if grp == "Todos" else semantic_counts.get(grp, 0)
            is_selected = self.active_filter_label == grp
            btn = ctk.CTkButton(
                self.chips_frame,
                text=f"{grp} ({count})",
                height=28,
                corner_radius=14,
                font=ctk.CTkFont(size=11, weight="bold" if is_selected else "normal"),
                fg_color="#2563EB" if is_selected else "#232B38",
                hover_color="#1D4ED8",
                command=lambda g=grp: self._set_semantic_filter(g),
            )
            btn.pack(side="left", padx=(0, 6))

    # =========================================================================
    # VIEW 2: CAMADAS DINÂMICAS, NOMES DE PASTAS E MODO IN-PLACE
    # =========================================================================
    def _build_layers_view(self) -> None:
        self.view_layers.grid_columnconfigure(0, weight=1)

        # Card 1: Construtor de Camadas Dinâmicas
        layers_card = ctk.CTkFrame(self.view_layers, fg_color="#171C24", corner_radius=12, border_width=1, border_color="#262E3B")
        layers_card.grid(row=0, column=0, sticky="ew", pady=(0, 14))

        ctk.CTkLabel(
            layers_card,
            text="Hierarquia Dinâmica de Subpastas (Camadas)",
            font=ctk.CTkFont(size=16, weight="bold"),
        ).pack(padx=16, pady=(14, 2), anchor="w")

        ctk.CTkLabel(
            layers_card,
            text="Escolha um perfil pronto ou personalize a ordem exata em que as subpastas serão criadas:",
            font=ctk.CTkFont(size=12),
            text_color="#94A3B8",
        ).pack(padx=16, pady=(0, 10), anchor="w")

        # Presets prontos
        preset_row = ctk.CTkFrame(layers_card, fg_color="transparent")
        preset_row.pack(fill="x", padx=16, pady=4)

        ctk.CTkLabel(preset_row, text="Perfis Prontos:", font=ctk.CTkFont(size=12, weight="bold")).pack(side="left", padx=(0, 10))
        self.preset_menu = ctk.CTkOptionMenu(
            preset_row,
            values=list(self.config_manager.LAYER_PRESETS.keys()),
            width=360,
            command=self._apply_layer_preset,
        )
        self.preset_menu.pack(side="left")

        # Tokens para adicionar camada
        add_row = ctk.CTkFrame(layers_card, fg_color="transparent")
        add_row.pack(fill="x", padx=16, pady=(10, 6))

        ctk.CTkLabel(add_row, text="Adicionar Camada:", font=ctk.CTkFont(size=12, weight="bold")).pack(side="left", padx=(0, 10))
        for token in self.config_manager.AVAILABLE_LAYER_TOKENS:
            ctk.CTkButton(
                add_row,
                text=f"+ {token.capitalize()}",
                width=95,
                height=28,
                fg_color="#232B38",
                hover_color="#2563EB",
                command=lambda t=token: self._add_layer_token(t),
            ).pack(side="left", padx=3)

        ctk.CTkButton(
            add_row,
            text="Limpar",
            width=75,
            height=28,
            fg_color="#7F1D1D",
            hover_color="#991B1B",
            command=self._clear_layers,
        ).pack(side="right")

        # Visualizador de Camadas Ativas + Preview
        self.active_layers_box = ctk.CTkFrame(layers_card, fg_color="#10141C", corner_radius=8)
        self.active_layers_box.pack(fill="x", padx=16, pady=8)

        self.layers_chain_label = ctk.CTkLabel(
            self.active_layers_box,
            text="",
            font=ctk.CTkFont(size=13, weight="bold"),
            text_color="#38BDF8",
        )
        self.layers_chain_label.pack(padx=12, pady=(8, 2), anchor="w")

        self.layers_preview_path_label = ctk.CTkLabel(
            self.active_layers_box,
            text="",
            font=ctk.CTkFont(size=12),
            text_color="#A7F3D0",
        )
        self.layers_preview_path_label.pack(padx=12, pady=(0, 8), anchor="w")
        self._refresh_layers_ui()

        # Card 2: Proteção de Projetos (Ignorar vs In-Place)
        proj_card = ctk.CTkFrame(self.view_layers, fg_color="#171C24", corner_radius=12, border_width=1, border_color="#262E3B")
        proj_card.grid(row=1, column=0, sticky="ew", pady=(0, 14))

        ctk.CTkLabel(
            proj_card,
            text="Comportamento em Pastas de Projetos (.git, package.json, requirements.txt)",
            font=ctk.CTkFont(size=14, weight="bold"),
        ).pack(padx=16, pady=(12, 6), anchor="w")

        self.project_mode_var = ctk.StringVar(value=self.config_manager.config_data.get("project_mode", "ignore"))
        mode_row = ctk.CTkFrame(proj_card, fg_color="transparent")
        mode_row.pack(fill="x", padx=16, pady=(0, 12))

        ctk.CTkRadioButton(
            mode_row,
            text="Ignorar projetos (Manter intacto)",
            variable=self.project_mode_var,
            value="ignore",
            command=self._save_project_mode,
        ).pack(side="left", padx=(0, 24))

        ctk.CTkRadioButton(
            mode_row,
            text="Organizar Internamente (Modo In-Place dentro do projeto)",
            variable=self.project_mode_var,
            value="in_place",
            command=self._save_project_mode,
        ).pack(side="left")

        # Card 3: Personalizar Nomes das Categorias
        names_card = ctk.CTkFrame(self.view_layers, fg_color="#171C24", corner_radius=12, border_width=1, border_color="#262E3B")
        names_card.grid(row=2, column=0, sticky="ew")

        ctk.CTkLabel(
            names_card,
            text="Personalizar Nomes das Categorias:",
            font=ctk.CTkFont(size=14, weight="bold"),
        ).pack(padx=16, pady=(12, 6), anchor="w")

        grid_names = ctk.CTkFrame(names_card, fg_color="transparent")
        grid_names.pack(fill="x", padx=16, pady=(0, 14))

        categories = list(self.config_manager.get_category_map().keys()) + ["Outros"]
        for idx, cat in enumerate(categories):
            col = idx % 4
            row = idx // 4
            ctk.CTkLabel(grid_names, text=f"{cat}:", font=ctk.CTkFont(size=11), text_color="#94A3B8").grid(
                row=row * 2, column=col, padx=6, pady=(4, 0), sticky="w"
            )
            entry = ctk.CTkEntry(grid_names, width=165, height=30)
            entry.insert(0, cat)
            entry.grid(row=row * 2 + 1, column=col, padx=6, pady=(0, 6), sticky="w")
            self.category_entries[cat] = entry

    # =========================================================================
    # VIEW 3: AGENDAMENTO EM SEGUNDO PLANO & UNDO
    # =========================================================================
    def _build_schedule_view(self) -> None:
        self.view_schedule.grid_columnconfigure(0, weight=1)

        # Card Agendamento Windows
        sched_card = ctk.CTkFrame(self.view_schedule, fg_color="#171C24", corner_radius=12, border_width=1, border_color="#262E3B")
        sched_card.grid(row=0, column=0, sticky="ew", pady=(0, 16))

        ctk.CTkLabel(
            sched_card,
            text="Automação em Segundo Plano (Windows Task Scheduler)",
            font=ctk.CTkFont(size=16, weight="bold"),
        ).pack(padx=16, pady=(14, 4), anchor="w")

        self.sched_status_label = ctk.CTkLabel(
            sched_card,
            text="Status: Verificando...",
            font=ctk.CTkFont(size=12, weight="bold"),
            text_color="#38BDF8",
        )
        self.sched_status_label.pack(padx=16, pady=(0, 12), anchor="w")

        row_freq = ctk.CTkFrame(sched_card, fg_color="transparent")
        row_freq.pack(fill="x", padx=16, pady=6)

        ctk.CTkLabel(row_freq, text="Frequência:", font=ctk.CTkFont(size=12)).pack(side="left", padx=(0, 8))
        self.sched_freq_menu = ctk.CTkOptionMenu(
            row_freq,
            values=["DAILY (Diário)", "ONLOGON (Ao iniciar o Windows)", "HOURLY (A cada hora)"],
            width=240,
        )
        self.sched_freq_menu.pack(side="left", padx=(0, 16))

        ctk.CTkLabel(row_freq, text="Horário (HH:MM):", font=ctk.CTkFont(size=12)).pack(side="left", padx=(0, 8))
        self.sched_time_entry = ctk.CTkEntry(row_freq, width=80)
        self.sched_time_entry.insert(0, "18:00")
        self.sched_time_entry.pack(side="left")

        btn_row = ctk.CTkFrame(sched_card, fg_color="transparent")
        btn_row.pack(fill="x", padx=16, pady=(12, 16))

        ctk.CTkButton(
            btn_row,
            text="Ativar Agendamento na Pasta Selecionada",
            height=36,
            fg_color="#2563EB",
            hover_color="#1D4ED8",
            command=self._activate_schedule,
        ).pack(side="left", padx=(0, 10))

        ctk.CTkButton(
            btn_row,
            text="Desativar Agendamento",
            height=36,
            fg_color="#334155",
            hover_color="#475569",
            command=self._deactivate_schedule,
        ).pack(side="left")

        # Card Reversão Transacional (Undo)
        undo_card = ctk.CTkFrame(self.view_schedule, fg_color="#171C24", corner_radius=12, border_width=1, border_color="#262E3B")
        undo_card.grid(row=1, column=0, sticky="ew")

        ctk.CTkLabel(
            undo_card,
            text="Segurança e Reversão Transacional (Undo)",
            font=ctk.CTkFont(size=16, weight="bold"),
        ).pack(padx=16, pady=(14, 4), anchor="w")

        ctk.CTkLabel(
            undo_card,
            text="Restaura 100% dos arquivos da última organização para seus caminhos exatos de origem e limpa pastas vazias.",
            font=ctk.CTkFont(size=12),
            text_color="#94A3B8",
        ).pack(padx=16, pady=(0, 12), anchor="w")

        self.undo_button = ctk.CTkButton(
            undo_card,
            text="Desfazer Última Organização (Undo)",
            height=40,
            width=260,
            font=ctk.CTkFont(size=13, weight="bold"),
            fg_color="#B91C1C",
            hover_color="#991B1B",
            command=self.start_undo_thread,
        )
        self.undo_button.pack(padx=16, pady=(0, 16), anchor="w")

    # =========================================================================
    # LÓGICA DE CAMADAS E CONFIGURAÇÕES
    # =========================================================================
    def _format_layers_preview(self) -> str:
        return " / ".join(f"{{{t}}}" for t in self.layer_tokens)

    def _refresh_layers_ui(self) -> None:
        chain_str = self._format_layers_preview()
        self.layers_chain_label.configure(text=f"Ordem Atual:  {chain_str}")
        self.sidebar_layers_label.configure(text=chain_str)

        sample_map = {
            "categoria": "Imagens",
            "extensao": "CR2",
            "ano": "2026",
            "mes": "12-Dezembro",
            "data": "2026-12-10",
            "semestre": "2026-2",
        }
        example_path = "/".join(sample_map.get(t, t) for t in self.layer_tokens)
        self.layers_preview_path_label.configure(text=f"Exemplo de destino:  PastaAlvo/{example_path}/IMG_0421.CR2")

    def _apply_layer_preset(self, preset_name: str) -> None:
        tokens = self.config_manager.LAYER_PRESETS.get(preset_name, ["categoria", "ano", "mes"])
        self.layer_tokens = list(tokens)
        self.config_manager.set_active_layers(self.layer_tokens)
        self._refresh_layers_ui()

    def _add_layer_token(self, token: str) -> None:
        if token not in self.layer_tokens:
            self.layer_tokens.append(token)
            self.config_manager.set_active_layers(self.layer_tokens)
            self._refresh_layers_ui()

    def _clear_layers(self) -> None:
        self.layer_tokens = ["categoria"]
        self.config_manager.set_active_layers(self.layer_tokens)
        self._refresh_layers_ui()

    def _save_project_mode(self) -> None:
        self.config_manager.config_data["project_mode"] = self.project_mode_var.get()
        self.config_manager.save_config()

    # =========================================================================
    # LÓGICA DE VARREDURA, FILTROS E PAGINAÇÃO
    # =========================================================================
    def select_folder(self) -> None:
        folder_selected = filedialog.askdirectory()
        if folder_selected:
            self.path_entry.delete(0, "end")
            self.path_entry.insert(0, folder_selected)
            self.status_label.configure(text="Pasta selecionada. Clique em 'Analisar Agora'.", text_color="#38BDF8")

    def start_analysis_thread(self) -> None:
        target_path = self.path_entry.get().strip()
        if not target_path or not Path(target_path).exists():
            messagebox.showwarning("Aviso", "Selecione uma pasta válida primeiro.")
            return

        self._set_ui_state("disabled")
        self.status_label.configure(text="Escaneando arquivos e tamanhos...", text_color="#FBBF24")
        self.progress_bar.configure(mode="indeterminate")
        self.progress_bar.start()

        threading.Thread(target=self._run_analysis_worker, args=(target_path,), daemon=True).start()

    def _run_analysis_worker(self, target_path: str) -> None:
        try:
            analyzer = DirectoryAnalyzer(self.config_manager)
            data = analyzer.analyze_directory(target_path)
            self.after(0, self._on_analysis_complete, data)
        except Exception as e:
            self.after(0, self._on_operation_error, str(e))

    def _on_analysis_complete(self, data: Dict[str, Any]) -> None:
        self._stop_progress_bar()
        self._set_ui_state("normal")

        self.all_files = data["files"]
        self.selected_paths = {str(f["path"]) for f in self.all_files}
        self.active_filter_label = "Todos"

        self.metric_total_val.configure(text=str(data["total_files"]))
        self.metric_size_val.configure(text=data["total_size_formatted"])
        self.metric_projects_val.configure(text=str(len(data["project_folders_detected"])))

        self._render_semantic_chips(data["semantic_breakdown"])
        self._apply_filters()
        self.status_label.configure(text="Análise concluída com sucesso.", text_color="#4ADE80")

    def _set_semantic_filter(self, group_name: str) -> None:
        self.active_filter_label = group_name
        for widget in self.chips_frame.winfo_children():
            if isinstance(widget, ctk.CTkButton):
                is_curr = widget.cget("text").startswith(f"{group_name} (")
                widget.configure(
                    fg_color="#2563EB" if is_curr else "#232B38",
                    font=ctk.CTkFont(size=11, weight="bold" if is_curr else "normal"),
                )
        self._apply_filters()

    def _apply_filters(self) -> None:
        query = self.search_entry.get().strip().lower()
        result = []

        for f in self.all_files:
            if self.active_filter_label != "Todos":
                if self.active_filter_label not in f.get("semantic_groups", []):
                    continue

            if query:
                if query not in f["name"].lower() and query not in f["extension"].lower():
                    continue

            result.append(f)

        self.filtered_files = result
        self.current_page = 0
        self._render_current_page()
        self._update_selected_counter()

    def _render_current_page(self) -> None:
        for widget in self.scroll_list.winfo_children():
            widget.destroy()

        total = len(self.filtered_files)
        if total == 0:
            self.page_info_label.configure(text="Nenhum arquivo corresponde ao filtro atual.")
            return

        total_pages = max(1, (total + self.ITEMS_PER_PAGE - 1) // self.ITEMS_PER_PAGE)
        start_idx = self.current_page * self.ITEMS_PER_PAGE
        end_idx = min(start_idx + self.ITEMS_PER_PAGE, total)

        self.page_info_label.configure(
            text=f"Exibindo {start_idx + 1}–{end_idx} de {total} arquivos  (Página {self.current_page + 1}/{total_pages})"
        )

        for file_info in self.filtered_files[start_idx:end_idx]:
            path_str = str(file_info["path"])
            var = ctk.BooleanVar(value=path_str in self.selected_paths)

            tag_inplace = " [In-Place]" if "in_place_root" in file_info else ""
            label_text = (
                f"{file_info['name']}  •  {file_info['size_formatted']}  "
                f"({file_info['relative_path']})  ➜  [{file_info['suggested_category']}{tag_inplace}]"
            )

            chk = ctk.CTkCheckBox(
                self.scroll_list,
                text=label_text,
                variable=var,
                font=ctk.CTkFont(size=11),
                command=lambda p=path_str, v=var: self._toggle_single_file(p, v),
            )
            chk.pack(anchor="w", padx=8, pady=3)

    def _toggle_single_file(self, path_str: str, var: ctk.BooleanVar) -> None:
        if var.get():
            self.selected_paths.add(path_str)
        else:
            self.selected_paths.discard(path_str)
        self._update_selected_counter()

    def _select_filtered(self) -> None:
        for f in self.filtered_files:
            self.selected_paths.add(str(f["path"]))
        self._render_current_page()
        self._update_selected_counter()

    def _deselect_filtered(self) -> None:
        for f in self.filtered_files:
            self.selected_paths.discard(str(f["path"]))
        self._render_current_page()
        self._update_selected_counter()

    def _update_selected_counter(self) -> None:
        self.metric_selected_val.configure(text=str(len(self.selected_paths)))

    def _next_page(self) -> None:
        total_pages = max(1, (len(self.filtered_files) + self.ITEMS_PER_PAGE - 1) // self.ITEMS_PER_PAGE)
        if self.current_page + 1 < total_pages:
            self.current_page += 1
            self._render_current_page()

    def _prev_page(self) -> None:
        if self.current_page > 0:
            self.current_page -= 1
            self._render_current_page()

    # =========================================================================
    # EXECUÇÃO DA ORGANIZAÇÃO, AGENDAMENTO E UNDO
    # =========================================================================
    def start_organization_thread(self) -> None:
        target_path = self.path_entry.get().strip()
        if not target_path or not Path(target_path).exists():
            messagebox.showwarning("Aviso", "Selecione uma pasta válida primeiro.")
            return

        selected_items = [f for f in self.all_files if str(f["path"]) in self.selected_paths]
        if not selected_items:
            messagebox.showwarning("Aviso", "Marque pelo menos um arquivo para organizar.")
            return

        custom_names = {
            cat: entry.get().strip() if entry.get().strip() else cat
            for cat, entry in self.category_entries.items()
        }

        self._set_ui_state("disabled")
        self.status_label.configure(text=f"Organizando {len(selected_items)} arquivo(s)...", text_color="#FBBF24")
        self.progress_bar.configure(mode="determinate")
        self.progress_bar.set(0)

        threading.Thread(
            target=self._run_organization_worker,
            args=(target_path, selected_items, custom_names, list(self.layer_tokens)),
            daemon=True,
        ).start()

    def _run_organization_worker(
        self,
        target_path: str,
        selected_items: List[Dict[str, Any]],
        custom_names: Dict[str, str],
        layers: List[str],
    ) -> None:
        try:
            summary = organize_selected_files(
                target_path=target_path,
                selected_files=selected_items,
                custom_folder_names=custom_names,
                custom_layers=layers,
                progress_callback=self._update_progress,
            )
            total_moved = sum(summary.values())
            self.after(0, self._on_organization_complete, total_moved)
        except Exception as e:
            self.after(0, self._on_operation_error, str(e))

    def _on_organization_complete(self, total_moved: int) -> None:
        self._set_ui_state("normal")
        self.status_label.configure(text=f"Concluído! {total_moved} arquivo(s) organizado(s).", text_color="#4ADE80")
        messagebox.showinfo("Sucesso", f"Organização v4.0.0 concluída!\nArquivos movidos: {total_moved}")
        self.start_analysis_thread()

    def _refresh_scheduler_status(self) -> None:
        _, status_text = WindowsTaskScheduler.get_task_status()
        self.sched_status_label.configure(text=f"Status: {status_text}")

    def _activate_schedule(self) -> None:
        target_path = self.path_entry.get().strip()
        if not target_path or not Path(target_path).exists():
            messagebox.showwarning("Aviso", "Selecione primeiro a pasta na aba 'Organizar & Selecionar'.")
            return

        freq_raw = self.sched_freq_menu.get().split()[0]
        time_val = self.sched_time_entry.get().strip() or "18:00"
        ok, msg = WindowsTaskScheduler.create_or_update_task(target_path, freq_raw, time_val)
        self._refresh_scheduler_status()
        if ok:
            messagebox.showinfo("Agendamento Ativo", msg)
        else:
            messagebox.showerror("Erro no Agendamento", msg)

    def _deactivate_schedule(self) -> None:
        ok, msg = WindowsTaskScheduler.remove_task()
        self._refresh_scheduler_status()
        if ok:
            messagebox.showinfo("Agendamento Removido", msg)
        else:
            messagebox.showwarning("Aviso", msg)

    def start_undo_thread(self) -> None:
        self._set_ui_state("disabled")
        self.status_label.configure(text="Revertendo última organização...", text_color="#FBBF24")
        self.progress_bar.configure(mode="determinate")
        self.progress_bar.set(0)

        threading.Thread(target=self._run_undo_worker, daemon=True).start()

    def _run_undo_worker(self) -> None:
        try:
            logger = HistoryLogger()
            result = logger.undo_session(progress_callback=self._update_progress)
            self.after(0, self._on_undo_complete, result["restored"])
        except Exception as e:
            self.after(0, self._on_operation_error, str(e))

    def _on_undo_complete(self, restored_count: int) -> None:
        self._set_ui_state("normal")
        self.status_label.configure(text=f"Undo concluído: {restored_count} arquivo(s) restaurado(s).", text_color="#4ADE80")
        messagebox.showinfo("Reversão Concluída", f"Operação desfeita!\nArquivos restaurados: {restored_count}")

    def _update_progress(self, current: int, total: int) -> None:
        progress = current / total if total > 0 else 1.0
        self.after(0, lambda: self.progress_bar.set(progress))

    def _stop_progress_bar(self) -> None:
        self.progress_bar.stop()
        self.progress_bar.configure(mode="determinate")
        self.progress_bar.set(0)

    def _on_operation_error(self, error_msg: str) -> None:
        self._stop_progress_bar()
        self._set_ui_state("normal")
        self.status_label.configure(text="Erro na operação.", text_color="#F87171")
        messagebox.showerror("Erro", f"Ocorreu uma falha: {error_msg}")

    def _set_ui_state(self, state: str) -> None:
        self.analyze_button.configure(state=state)
        self.browse_button.configure(state=state)
        self.execute_button.configure(state=state)
        self.undo_button.configure(state=state)