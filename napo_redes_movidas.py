"""Placa «Los CEDEARs que más se movieron hoy» para redes (23/12, pedido de Emiliano: el dólar solo los viernes y de
lunes a jueves algo que se mueva; «más que acciones argentinas, los CEDEARs, que es lo que la gente más ve»).

    python napo_redes_movidas.py <carpeta>   → placa.jpg, reel.mp4 y textos.json

Datos de BYMA vía Data912 (precio en pesos y variación del día), solo los CEDEARs de Lepo y entre los 30 más operados
(monto = precio × volumen), así no aparece uno con dos operaciones sueltas. Feriado, fin de semana o sin operaciones:
no arma nada. Informa, no recomienda.
"""
from __future__ import annotations

import json
import os
import sys
from datetime import datetime, timedelta, timezone

TZ = timezone(timedelta(hours=-3))
URL = "https://data912.com/live/arg_cedears"


def fmt_pesos(v: float) -> str:
    return "$ " + f"{v:,.0f}".replace(",", ".") if v >= 100 else "$ " + f"{v:,.2f}".replace(",", "X").replace(".", ",").replace("X", ".")


def fmt_pct(v: float) -> str:
    return f"{v:+.1f}%".replace(".", ",")


def elegir(filas: list[dict], activos: dict, cuantos: int = 5, top: int = 30) -> tuple[list, list]:
    """(suben, bajan) entre los CEDEARs de Lepo más operados. `filas` = lista de Data912."""
    de_lepo = {}
    for t, a in activos.items():
        if a.get("tipo") != "CEDEAR":
            continue
        local = a["yahoo"].removesuffix(".BA")
        de_lepo[{"BA-C": "BA.C", "DIS": "DISN"}.get(local, local)] = (t, a["nombre"])
    validas = []
    for f in filas:
        sym = str(f.get("symbol", ""))
        if sym not in de_lepo:
            continue
        try:
            c, v, p = float(f.get("c") or 0), float(f.get("v") or 0), float(f.get("pct_change"))
        except (TypeError, ValueError):
            continue
        if c > 0 and v > 0 and abs(p) < 40:
            validas.append((c * v, de_lepo[sym][0], de_lepo[sym][1], c, p))
    validas = sorted(validas, reverse=True)[:top]
    orden = sorted(validas, key=lambda x: x[4], reverse=True)
    def fila(x):
        return (x[1], x[2], fmt_pesos(x[3]), fmt_pct(x[4]))
    suben = [fila(x) for x in orden if x[4] >= 0.05][:cuantos]
    bajan = [fila(x) for x in reversed(orden) if x[4] <= -0.05][:cuantos]
    return suben, bajan


def textos(suben: list, bajan: list, ahora: datetime) -> dict:
    dia = ahora.strftime("%d/%m")
    s = "\n".join(f"▲ {n} ({t}): {v}" for t, n, _, v in suben)
    b = "\n".join(f"▼ {n} ({t}): {v}" for t, n, _, v in bajan)
    instagram = (f"🌎 Los CEDEARs que más se movieron hoy, {dia}\n\nSubieron más:\n{s}\n\nBajaron más:\n{b}"
                 "\n\nVariación del día en pesos, en BYMA, entre los 30 CEDEARs más operados."
                 "\n\n🎧 El mercado del día, para escuchar en un minuto: link en la bio."
                 "\n\nFuente: BYMA vía Data912. Datos con posible demora. Lepo informa, no recomienda."
                 "\n\n#cedears #acciones #bolsa #inversiones #finanzas #argentina")
    corto = " · ".join(f"{t} {v}" for t, _, _, v in suben + bajan)
    tiktok = (f"🌎 Los CEDEARs que más se movieron hoy, {dia}: {corto}. En pesos, en BYMA. Todo el mercado, para escuchar "
              "en un minuto: lepofinanzas.com.ar · Lepo informa, no recomienda. #cedears #acciones #bolsa #argentina")
    alt = ("Placa de Lepo: los CEDEARs que más se movieron hoy. Subieron: " + "; ".join(f"{n} {v}" for _, n, _, v in suben)
           + ". Bajaron: " + "; ".join(f"{n} {v}" for _, n, _, v in bajan) + ".")
    # 29/12: el Short de YouTube sale a la mañana siguiente (a la noche Metricool se queda sin cupo de subidas): sin «hoy»
    dia_largo = _dia_largo(ahora)
    youtube = (f"🌎 Los CEDEARs que más se movieron el {dia_largo}: {corto}. En pesos, en BYMA. Todo el mercado, para "
               "escuchar en un minuto: lepofinanzas.com.ar · Lepo informa, no recomienda. #cedears #acciones #bolsa #argentina #shorts")
    return {"instagram": instagram, "tiktok": tiktok, "titulo": f"Los CEDEARs que más se movieron hoy, {dia} 🌎", "alt": alt,
            "youtube": youtube, "youtube_titulo": f"Los CEDEARs que más se movieron el {dia_largo} 🌎"}


def _dia_largo(ahora: datetime) -> str:
    dias = ["lunes", "martes", "miércoles", "jueves", "viernes", "sábado", "domingo"]
    meses = ["enero", "febrero", "marzo", "abril", "mayo", "junio", "julio", "agosto", "septiembre", "octubre",
             "noviembre", "diciembre"]
    return f"{dias[ahora.weekday()]} {ahora.day} de {meses[ahora.month - 1]}"


def guion_voz(suben: list, bajan: list, ahora: datetime | None = None) -> str:
    """Lo que dice la voz de Lepo en el reel (28/12: nada mudo en redes). Con fecha (29/12) dice «el martes 29 de
    diciembre» en vez de «hoy», porque el Short de YouTube sale a la mañana siguiente."""
    s = "; ".join(f"{n}, {v}" for _, n, _, v in suben)
    b = "; ".join(f"{n}, {v}" for _, n, _, v in bajan)
    cuando = f"el {_dia_largo(ahora)}" if ahora else "hoy"
    return (f"Los CEDEARs que más se movieron {cuando}, con Lepo. Subieron más: {s}. Bajaron más: {b}. "
            "Variación en pesos, en la bolsa argentina. Todo el mercado, para escuchar, en lepofinanzas punto com punto a erre. "
            "Lepo informa, no recomienda.")


def guardar_historia(placa: str, salida: str) -> None:
    """La placa 4:5 dentro de un fondo 9:16 para la historia de Instagram (28/12: subida directa, Instagram la agrandaba y
    cortaba los costados). Queda lejos de la barra de arriba y del «Enviar mensaje» de abajo."""
    try:
        from PIL import Image, ImageDraw, ImageFilter

        import napo_video as v
        fondo = v._fondo().convert("RGBA")
        img = Image.open(placa).convert("RGB")
        ancho = int(v.ANCHO * 0.9); alto = int(img.height * ancho / img.width)
        img = img.resize((ancho, alto), Image.LANCZOS)
        x, y = (v.ANCHO - ancho) // 2, (v.ALTO - alto) // 2 - 30
        sombra = Image.new("RGBA", fondo.size, (0, 0, 0, 0))
        ImageDraw.Draw(sombra).rounded_rectangle((x + 6, y + 16, x + ancho - 6, y + alto + 10), 44, fill=(0, 0, 0, 120))
        fondo.alpha_composite(sombra.filter(ImageFilter.GaussianBlur(18)))
        mascara = Image.new("L", (ancho, alto), 0)
        ImageDraw.Draw(mascara).rounded_rectangle((0, 0, ancho - 1, alto - 1), 44, fill=255)
        fondo.paste(img, (x, y), mascara)
        fondo.convert("RGB").save(salida, quality=92)
    except Exception as e:
        print(f"Sin historia vertical ({e}).")


def main(carpeta: str, filas: list | None = None, ahora: datetime | None = None) -> int:
    ahora = ahora or datetime.now(TZ)
    if ahora.weekday() >= 5:
        print("Fin de semana: no hay rueda, no se arma la placa.")
        return 1
    from napo_config import DIAS_SIN_RUEDA
    if ahora.strftime("%Y-%m-%d") in DIAS_SIN_RUEDA:
        print("Feriado o día no laborable (sin rueda): no se arma la placa.")
        return 1
    try:
        from napo_calendario import es_feriado_nacional
        if es_feriado_nacional(ahora.date()):
            print("Feriado: no hay rueda, no se arma la placa.")
            return 1
    except Exception:
        pass
    if filas is None:
        import requests
        filas = requests.get(URL, timeout=30).json()
    from napo_config import ACTIVOS
    suben, bajan = elegir(filas, ACTIVOS)
    if len(suben) + len(bajan) < 4:
        print(f"Pocos datos de hoy ({len(suben)} suben, {len(bajan)} bajan): no se arma la placa.")
        return 1
    # día sin rueda que no figura como feriado (24/12, 31/12): Data912 repite la rueda anterior → no publicar lo mismo
    huella = [[t, v] for t, _, _, v in suben + bajan]
    ultimo = os.path.join(os.path.dirname(os.path.abspath(carpeta)), "ultimo.json")
    if os.path.exists(ultimo):
        try:
            if json.load(open(ultimo, encoding="utf-8")).get("huella") == huella:
                print("Los mismos datos que la última placa (¿no hubo rueda hoy?): no se arma la placa.")
                return 1
        except Exception:
            pass
    os.makedirs(carpeta, exist_ok=True)
    with open(ultimo, "w", encoding="utf-8") as f:
        json.dump({"fecha": ahora.strftime("%Y-%m-%d"), "huella": huella}, f, ensure_ascii=False)
    from napo_imagen import imagen_movidas_dia
    with open(os.path.join(carpeta, "placa.jpg"), "wb") as f:
        f.write(imagen_movidas_dia(suben, bajan, ahora))
    with open(os.path.join(carpeta, "textos.json"), "w", encoding="utf-8") as f:
        json.dump(textos(suben, bajan, ahora), f, ensure_ascii=False, indent=1)
    guardar_historia(os.path.join(carpeta, "placa.jpg"), os.path.join(carpeta, "historia.jpg"))
    try:
        import io

        from PIL import Image

        from napo_video import video
        total = len(suben) + len(bajan)
        escenas = [(Image.open(io.BytesIO(imagen_movidas_dia(suben, bajan, ahora, mostrar=0))), 0.9)]
        escenas += [(Image.open(io.BytesIO(imagen_movidas_dia(suben, bajan, ahora, mostrar=i))), 0.45) for i in range(1, total)]
        escenas.append((Image.open(io.BytesIO(imagen_movidas_dia(suben, bajan, ahora))), 3.5))
        reel = os.path.join(carpeta, "reel.mp4")
        video(escenas, reel, fundido=0.15, acercar=False)
        from napo_video import poner_voz
        falta = poner_voz(reel, guion_voz(suben, bajan, ahora), reel)
        if falta:
            print(f"Ojo: sin voz ({falta}); el reel va mudo.")
    except Exception as e:
        print(f"Sin reel ({e}): se publica la foto.")
    print("Listo: " + " · ".join(f"{t} {v}" for t, _, _, v in suben + bajan))
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1] if len(sys.argv) > 1 else "."))
