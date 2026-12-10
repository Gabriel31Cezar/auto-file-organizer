# 📁 Auto File Organizer

[📥 **Baixar Executável (.exe) - Versão 4.0.0**](https://github.com/Gabriel31Cezar/auto-file-organizer/releases/latest)

O **Auto File Organizer** é uma aplicação desktop de alta performance para Microsoft Windows desenvolvida em Python para triagem, organização inteligente e automação de diretórios, combinando leitura paralela de metadados EXIF, suporte nativo a fotografias RAW, hierarquia de pastas personalizável, proteção de projetos e reversão transacional segura (**Undo**).

---

## 🚀 Novidades do Update 4.0.0 (Unified High-Performance & RAW Edition)

A versão **v4.0.0** inaugura uma nova arquitetura visual e de desempenho, projetada para processar milhares de arquivos pesados e fotografias profissionais em segundos:

- 🎨 **Interface Unificada com Sidebar & Identidade Oficial HD:** Adeus às janelas pop-up sobrepostas — toda a experiência agora acontece em uma única janela moderna em modo escuro (*Deep Dark*) com navegação lateral, cards de métricas em tempo real (contagem de arquivos e volume em MB/GB) e ícone próprio em alta definição.
- 📷 **Suporte Nativo a Fotos RAW & Leitura EXIF Paralela:** Reconhecimento completo de formatos profissionais (`.raw`, `.cr2`, `.cr3`, `.nef`, `.arw`, `.dng`, `.raf`, `.orf`, `.rw2`, `.pef`, `.srw`) com extração ultrarrápida de cabeçalhos EXIF distribuída em múltiplas *threads* (`ThreadPoolExecutor`).
- ⚡ **Movimentação Instantânea & Lista Paginada (60 FPS):** Substituição por movimentação direta via `os.replace()` no mesmo disco e renderização paginada (100 itens por página), permitindo analisar e organizar 3.000+ arquivos pesados sem travar a interface.
- 🧩 **Motor de Camadas Dinâmicas & Grupos Semânticos:** Liberdade total para personalizar a hierarquia de pastas combinando *tokens* (`{categoria}`, `{extensao}`, `{ano}`, `{mes}`, `{data}`, `{semestre}`) com preview em tempo real, além de chips de filtro semântico (`Documentos`, `Apresentações`, `Planilhas`, `Fotos RAW`, `Imagens`, `Compactados`, `Código`).
- 🛡️ **Modo In-Place para Pastas de Projetos:** Escolha entre manter pastas de código intactas (`.git`, `package.json`, `requirements.txt`) ou organizá-las internamente sem misturar arquivos na raiz principal.
- ⏰ **Agendamento em Segundo Plano (Windows Task Scheduler):** Automação nativa para organizar diretórios automaticamente (diariamente em horário agendado, a cada hora ou ao iniciar o Windows) via modo silencioso `--auto`, mantendo 100% de compatibilidade com a reversão transacional (**Undo**).

---

## 🆕 Novidades do Update 3.0.0 (Custom & Safe Control)

A versão **v3.0.0** trouxe um salto de performance, flexibilidade e segurança para a organização de arquivos:

- 🔍 **Análise Prévia & Seleção Interativa (Preview):** Escaneamento em segundo plano que lista todos os arquivos encontrados em subpastas com *checkboxes*, permitindo selecionar exatamente o que mover ou filtrar por extensão (ex: `.pdf`).
- 🏷️ **Personalização dos Nomes das Pastas:** Liberdade para renomear os diretórios de destino da 1ª camada (ex: alterar `Documentos` para `01_Documentos_Trabalho`) antes de organizar.
- 🔄 **Sistema Transacional de Reversão (Undo):** Registro automático em log `.json` de cada movimentação para desfazer e restaurar 100% dos arquivos às suas localizações originais com auto-limpeza de pastas vazias.
- 🛡️ **Proteção Automática de Pastas de Projetos:** Reconhecimento de marcadores de desenvolvimento (`.git`, `package.json`, `requirements.txt`, etc.) para não desestruturar pastas organizadas manualmente pelo usuário.
- ⚡ **Alta Performance Multithread:** Escaneamento assíncrono e renderização em lote na interface gráfica, processando diretórios pesados (1.000+ arquivos) sem travar ou congelar a janela do Windows.

---

## ⚙️ Funcionalidades das Versões 2.0.0 e 1.0.0

- **Classificação por Categoria:** Mapeamento e organização automática de ficheiros (Imagens, Documentos, Vídeos, Áudios, Compactados, Instaladores e Outros) em subpastas dedicadas.
- **Varredura Recursiva Profunda (v2.0.0):** Organização completa de ficheiros espalhados em múltiplas subpastas aninhadas, consolidando a estrutura sem deixar arquivos esquecidos.
- **Organização Temporal Universal (v2.0.0):** Organização de **todos os tipos de ficheiros** por Ano e Mês (ex: `Documentos/2026/10-Outubro/`), utilizando metadados EXIF para fotografias e a data de modificação do sistema operacional para os demais documentos.
- **Tratamento de Duplicados & Segurança:** Renomeação automática com sufixo numérico (`ficheiro_1.pdf`) para evitar sobrescrita acidental, trava antiloop para não reprocessar pastas já organizadas e limpeza automática de diretórios vazios remanescentes.
- **Executável Standalone:** Distribuição em arquivo único `.exe` compilado via PyInstaller sem necessidade de instalar o Python.

---

## 🛠️ Tecnologias Utilizadas

- **Linguagem:** Python 3.10+ (compatível com Python 3.12 / 3.14)
- **Interface Gráfica:** CustomTkinter
- **Processamento de Imagens & EXIF:** Pillow (`PIL`) + `concurrent.futures` (`ThreadPoolExecutor`)
- **Gerenciamento de Arquivos & SO:** `pathlib`, `os`, `shutil` e `schtasks` (Windows Task Scheduler)
- **Compilação Standalone:** PyInstaller

---

## 💻 Como Executar o Código-Fonte

### Pré-requisitos
- Python 3.10 ou superior instalado na máquina.

### Instalação e Execução

1. Clone o repositório:
   ```bash
   git clone https://github.com/Gabriel31Cezar/auto-file-organizer.git
   cd auto-file-organizer
   ```

2. Crie e ative um ambiente virtual:
   ```bash
   python -m venv .venv
   .venv\Scripts\activate
   ```

3. Instale as dependências:
   ```bash
   pip install -r requirements.txt
   ```

4. Execute a aplicação:
   ```bash
   python main.py
   ```

*(Opcional) Para execução silenciosa em segundo plano via linha de comando:*
```bash
python main.py --auto "C:\Caminho\Da\Pasta"
```

---

## 📦 Como Compilar o Executável (`.exe`)

Para gerar o ficheiro executável autônomo dentro da pasta `dist/`, execute o script de compilação:

```bash
python build.py
```

---

## 👤 Autor

Desenvolvido por **Gabriel Cezar**.