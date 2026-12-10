from pathlib import Path
from PIL import Image, ImageDraw


def _create_vertical_gradient(size: int, top_color: tuple, bottom_color: tuple) -> Image.Image:
    """Cria um gradiente vertical suave em alta definicao sem usar PixelAccess."""
    strip = Image.new("RGBA", (1, size))
    gradient_pixels = []
    for y in range(size):
        ratio = y / (size - 1)
        r = int(top_color[0] * (1 - ratio) + bottom_color[0] * ratio)
        g = int(top_color[1] * (1 - ratio) + bottom_color[1] * ratio)
        b = int(top_color[2] * (1 - ratio) + bottom_color[2] * ratio)
        gradient_pixels.append((r, g, b, 255))

    strip.putdata(gradient_pixels)
    return strip.resize((size, size), Image.Resampling.NEAREST)


def _draw_master_icon(size: int = 1024) -> Image.Image:
    """Desenha o icone oficial em 1024x1024 ocupando toda a area util com detalhes nitidos."""
    canvas = Image.new("RGBA", (size, size), (0, 0, 0, 0))

    # 1. Base Squircle (estilo Windows 11 / macOS) ocupando quase todo o quadro
    pad = 28
    radius = 220
    mask = Image.new("L", (size, size), 0)
    mask_draw = ImageDraw.Draw(mask)
    mask_draw.rounded_rectangle([pad, pad, size - pad, size - pad], radius=radius, fill=255)

    bg_grad = _create_vertical_gradient(size, (26, 34, 48), (13, 17, 23))
    canvas.paste(bg_grad, (0, 0), mask)

    draw = ImageDraw.Draw(canvas)
    # Borda externa sutil metalica
    draw.rounded_rectangle(
        [pad, pad, size - pad, size - pad],
        radius=radius,
        outline=(56, 70, 94, 255),
        width=14,
    )

    # 2. Corpo Traseiro da Pasta (Azul Marinho Profundo)
    draw.rounded_rectangle([130, 210, 460, 380], radius=42, fill=(29, 78, 216, 255))
    draw.rounded_rectangle([130, 265, 894, 790], radius=64, fill=(30, 64, 175, 255))

    # 3. Tres Camadas / Cartoes de Arquivos Organizados (Dando profundidade e detalhe)
    # Camada 1 (Ciano / Azul claro)
    draw.rounded_rectangle([185, 315, 839, 460], radius=32, fill=(56, 189, 248, 255))
    draw.rounded_rectangle([230, 352, 430, 376], radius=12, fill=(224, 242, 254, 220))

    # Camada 2 (Branco Gelo com linhas de documento)
    draw.rounded_rectangle([185, 380, 839, 540], radius=32, fill=(241, 245, 249, 255))
    draw.rounded_rectangle([235, 418, 520, 444], radius=12, fill=(148, 163, 184, 255))

    # 4. Aba Frontal da Pasta (Azul Cobalto Vibrante)
    draw.rounded_rectangle([130, 455, 894, 810], radius=64, fill=(37, 99, 235, 255))
    # Linha de brilho superior na dobra da pasta
    draw.line([(180, 462), (844, 462)], fill=(147, 197, 253, 255), width=10)
    # Detalhe minimalista de alca/etiqueta central na pasta
    draw.rounded_rectangle([422, 595, 602, 632], radius=18, fill=(29, 78, 216, 255))

    # 5. Badge de Automacao e Velocidade (Canto inferior direito, grande e legivel)
    bx1, by1, bx2, by2 = 605, 575, 925, 895
    # Sombra externa do badge
    draw.ellipse([bx1 - 10, by1 + 10, bx2 + 10, by2 + 24], fill=(9, 13, 20, 180))
    # Circulo principal escuro com aro ciano brilhante
    draw.ellipse([bx1, by1, bx2, by2], fill=(15, 23, 42, 255), outline=(56, 189, 248, 255), width=18)

    # Raio dourado centralizado e bem definido
    lightning = [
        (782, 632),
        (696, 742),
        (758, 742),
        (736, 838),
        (834, 722),
        (770, 722),
    ]
    draw.polygon(lightning, fill=(251, 191, 36, 255))

    return canvas


def generate_official_icon() -> None:
    assets_dir = Path("assets")
    assets_dir.mkdir(parents=True, exist_ok=True)

    master = _draw_master_icon(1024)

    # Salva tambem um PNG de alta definicao para uso futuro na interface
    png_output = assets_dir / "logo.png"
    master.resize((256, 256), Image.Resampling.LANCZOS).save(png_output, format="PNG")

    # Gera cada camada do .ICO individualmente com filtro LANCZOS (zero pixelizacao)
    target_sizes = [256, 128, 64, 48, 32, 24, 16]
    resized_layers = [
        master.resize((s, s), Image.Resampling.LANCZOS) for s in target_sizes
    ]

    icon_output = assets_dir / "icon.ico"
    resized_layers[0].save(
        icon_output,
        format="ICO",
        append_images=resized_layers[1:],
    )
    print(f"Icone HD gerado sem pixelizacao em: {icon_output.resolve()}")


if __name__ == "__main__":
    generate_official_icon()