"""Videos verticales cortos para Reels y TikTok (21/12, pedido de Emiliano: «que los carruseles sean videos cortos»).

En Metricool los reels llegaron 10 a 15 veces más lejos que las fotos y carruseles (12/12: 131 personas contra 2 a 9).
Arma un MP4 1080×1920 a partir de imágenes (las placas 4:5 de siempre), con fundidos y un acercamiento suave, y una
pista de audio en silencio (TikTok le suma música con autoAddMusic). Usa ffmpeg; no lo usa la app de Streamlit.

    python napo_video.py carrusel <carpeta con JPG> <salida.mp4>
"""
from __future__ import annotations

import io
import subprocess
import sys
from pathlib import Path

from PIL import Image

ANCHO, ALTO, FPS = 1080, 1920, 30
FONDO_ARRIBA, FONDO_ABAJO = (30, 47, 184), (11, 16, 48)


def _fondo() -> Image.Image:
    img = Image.new("RGB", (ANCHO, ALTO))
    px = img.load()
    for y in range(ALTO):
        t = y / ALTO
        color = tuple(int(FONDO_ARRIBA[i] * (1 - t) + FONDO_ABAJO[i] * t) for i in range(3))
        for x in range(ANCHO):
            px[x, y] = color
    return img


_FONDO = None


def en_vertical(placa: Image.Image, zoom: float = 1.0) -> Image.Image:
    """La placa 4:5 centrada en un fondo 9:16 con el degradé de Lepo (zona segura para los botones de TikTok)."""
    global _FONDO
    if _FONDO is None:
        _FONDO = _fondo()
    lienzo = _FONDO.copy()
    ancho = int(ANCHO * zoom)
    alto = int(placa.height * ancho / placa.width)
    chica = placa.convert("RGB").resize((ancho, alto), Image.LANCZOS)
    lienzo.paste(chica, ((ANCHO - ancho) // 2, (ALTO - alto) // 2 - 40))
    return lienzo


def video(escenas: list[tuple[Image.Image, float]], salida: str, fundido: float = 0.35, acercar: bool = True) -> str:
    """escenas = [(imagen 4:5, segundos)] → MP4 vertical. Fundido entre escenas y acercamiento suave (1,00 → 1,03)."""
    cmd = ["ffmpeg", "-y", "-loglevel", "error", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{ANCHO}x{ALTO}", "-r", str(FPS),
           "-i", "-", "-f", "lavfi", "-i", "anullsrc=r=44100:cl=stereo", "-shortest", "-c:v", "libx264", "-preset", "medium",
           "-crf", "20", "-pix_fmt", "yuv420p", "-c:a", "aac", "-b:a", "64k", "-movflags", "+faststart", salida]
    proc = subprocess.Popen(cmd, stdin=subprocess.PIPE)
    anterior = None
    for imagen, segundos in escenas:
        n = max(1, int(segundos * FPS))
        cache = {}
        for k in range(n):
            z = 1.0 + (0.03 * k / n if acercar else 0)
            clave = round(z, 3)
            if clave not in cache:
                cache = {clave: en_vertical(imagen, z)}
            cuadro = cache[clave]
            if anterior is not None and k < fundido * FPS:
                cuadro = Image.blend(anterior, cuadro, (k + 1) / (fundido * FPS))
            proc.stdin.write(cuadro.tobytes())
        anterior = cache[clave]
    proc.stdin.close()
    if proc.wait() != 0:
        raise RuntimeError("ffmpeg falló")
    return salida


def segundos_de_lectura(imagen_jpg: str) -> float:
    """Portada y cierre, 2,5 s; cada placa, 3,8 s (tiempo para leer ~35 palabras)."""
    nombre = Path(imagen_jpg).name
    return 2.5 if ("portada" in nombre or "cierre" in nombre) else 3.8


def video_carrusel(carpeta: str, salida: str) -> str:
    archivos = sorted(str(p) for p in Path(carpeta).glob("*.jpg"))
    return video([(Image.open(a), segundos_de_lectura(a)) for a in archivos], salida)


def video_dolares(filas: list, cuando, brecha: str, salida: str, semana: bool = False) -> str:
    """Reel «Así cerró el dólar hoy» (o «en la semana»): los dólares aparecen de a uno y queda la placa (~8 s)."""
    from napo_imagen import imagen_dolares_dia
    escenas = [(Image.open(io.BytesIO(imagen_dolares_dia(filas, cuando, brecha, mostrar=0, semana=semana))), 0.9)]
    for i in range(1, len(filas) + 1):
        escenas.append((Image.open(io.BytesIO(imagen_dolares_dia(filas, cuando, brecha, mostrar=i, semana=semana))), 0.7))
    escenas.append((Image.open(io.BytesIO(imagen_dolares_dia(filas, cuando, brecha, semana=semana))), 3.5))
    return video(escenas, salida, fundido=0.2, acercar=False)



def poner_voz(video_mudo: str, guion: str, salida: str, velocidad: str = "+20%") -> str:
    """Le pone la voz de Lepo (la del sitio) a un video mudo (28/12, pedido de Emiliano: «hay publicaciones que salen sin
    música»). Si la voz dura más que el video, la última imagen queda quieta hasta que termina. Devuelve "" si salió bien
    o el motivo si no hubo voz (el video queda como estaba)."""
    import os
    import tempfile

    import napo_reportes
    from napo_voz import preparar_para_voz
    antes = napo_reportes.VELOCIDAD_VOZ
    napo_reportes.VELOCIDAD_VOZ = velocidad
    try:
        audio, error = napo_reportes.generar_audio(preparar_para_voz(guion))
    finally:
        napo_reportes.VELOCIDAD_VOZ = antes
    if not audio:
        return error or "sin voz"
    with tempfile.TemporaryDirectory() as tmp:
        voz = os.path.join(tmp, "voz.mp3")
        with open(voz, "wb") as f:
            f.write(audio)
        dur = lambda a: float(subprocess.run(["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0", a],
                                             capture_output=True, text=True, check=True).stdout.strip())
        extra = max(0.0, dur(voz) - dur(video_mudo) + 0.8)
        final = os.path.join(tmp, "final.mp4")
        subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-i", video_mudo, "-i", voz, "-map", "0:v", "-map", "1:a",
                        "-vf", f"tpad=stop_mode=clone:stop_duration={extra:.2f}", "-c:v", "libx264", "-pix_fmt", "yuv420p",
                        "-preset", "veryfast", "-crf", "22", "-c:a", "aac", "-b:a", "128k", "-af", "apad", "-shortest",
                        "-movflags", "+faststart", final], check=True)
        os.replace(final, salida)
    return ""


if __name__ == "__main__":
    if len(sys.argv) == 4 and sys.argv[1] == "carrusel":
        print(video_carrusel(sys.argv[2], sys.argv[3]))
    else:
        print(__doc__)
