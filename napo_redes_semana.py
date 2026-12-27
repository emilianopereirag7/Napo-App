"""«La semana en 5 números» (24/12, pedido de Emiliano): video del domingo con la voz de Lepo (la misma del sitio).

    python napo_redes_semana.py <carpeta>

Junta solo datos reales de la última semana (si uno falta, el video va con menos números):
  1. dólar MEP (ArgentinaDatos): cierre y variación contra el último dato de 7 días antes o más
  2. riesgo país (ArgentinaDatos)
  3. S&P 500 y Nasdaq (Yahoo)
  4 y 5. el CEDEAR de Lepo que más subió y el que más bajó en la semana (en pesos, Yahoo .BA), entre los 30 más
     operados de la última rueda (Data912), para que no aparezcan rarezas.
Deja en <carpeta>: placa.jpg, voz.mp3, reel.mp4 (con la voz) y textos.json. Lepo informa, no recomienda.
"""
from __future__ import annotations

import json
import os
import subprocess
import sys
from concurrent.futures import ThreadPoolExecutor
from datetime import date, datetime, timedelta, timezone

import requests

TZ = timezone(timedelta(hours=-3))
AD = "https://api.argentinadatos.com/v1"
DATA912 = "https://data912.com/live/arg_cedears"
_MESES = ["enero", "febrero", "marzo", "abril", "mayo", "junio", "julio", "agosto", "septiembre", "octubre",
          "noviembre", "diciembre"]


def num(v: float, dec: int = 0) -> str:
    return f"{v:,.{dec}f}".replace(",", "X").replace(".", ",").replace("X", ".")


def pct(v: float) -> str:
    return f"{v:+.1f}%".replace(".", ",")


def semanal(serie: list[tuple[date, float]]) -> tuple[date, float, float] | None:
    """(fecha del último dato, último valor, variación % contra el último dato de 7 días antes o más)."""
    serie = sorted((f, v) for f, v in serie if v)
    if len(serie) < 2:
        return None
    fin, ultimo = serie[-1]
    previos = [(f, v) for f, v in serie if f <= fin - timedelta(days=7)]
    if not previos:
        return None
    return fin, ultimo, (ultimo / previos[-1][1] - 1) * 100


def _ad(ruta: str, campo: str) -> list[tuple[date, float]]:
    from napo_datos import cotizacion_rota
    datos = [x for x in requests.get(f"{AD}{ruta}", timeout=30).json() if not cotizacion_rota(x)]
    return [(date.fromisoformat(str(x["fecha"])[:10]), float(x[campo])) for x in datos[-60:] if x.get(campo)]


def _yahoo(simbolo: str, con_volumen: bool = False) -> list:
    r = requests.get(f"https://query1.finance.yahoo.com/v8/finance/chart/{simbolo}", params={"range": "1mo", "interval": "1d"},
                     headers={"User-Agent": "Mozilla/5.0"}, timeout=20).json()["chart"]["result"][0]
    off = r.get("meta", {}).get("gmtoffset", 0)
    q = r["indicators"]["quote"][0]
    dias = [datetime.fromtimestamp(t + off, timezone.utc).date() for t in r["timestamp"]]
    if con_volumen:
        return [(f, c, v or 0) for f, c, v in zip(dias, q["close"], q.get("volume") or [0] * len(dias)) if c]
    return [(f, c) for f, c in zip(dias, q["close"]) if c]


def cedears_de_la_semana(activos: dict, filas: list[dict], top: int = 30) -> list[tuple[str, str, float]]:
    """[(ticker, nombre, variación semanal %)] de los CEDEARs de Lepo más operados en la última rueda."""
    de_lepo = {}
    for t, a in activos.items():
        if a.get("tipo") == "CEDEAR":
            local = a["yahoo"].removesuffix(".BA")
            de_lepo[{"BA-C": "BA.C", "DIS": "DISN"}.get(local, local)] = t
    operados = []
    for f in filas:
        t = de_lepo.get(str(f.get("symbol", "")))
        try:
            if t and float(f.get("c") or 0) > 0 and float(f.get("v") or 0) > 0:
                operados.append((float(f["c"]) * float(f["v"]), t))
        except (TypeError, ValueError):
            pass
    if operados:
        elegidos = [t for _, t in sorted(operados, reverse=True)[:top]]
        con_monto = False
    else:  # 27/12: sábado y domingo Data912 da volumen 0 → se ordena por lo operado en la semana según Yahoo
        elegidos = list(de_lepo.values())
        con_monto = True

    def uno(t):
        try:
            serie = _yahoo(activos[t]["yahoo"], con_volumen=True)
            s = semanal([(f, c) for f, c, _ in serie])
            if not s or abs(s[2]) >= 40:
                return None
            monto = sum(c * v for f, c, v in serie if f > s[0] - timedelta(days=7))
            return (monto, (t, activos[t]["nombre"], s[2]))
        except Exception:
            return None
    with ThreadPoolExecutor(8) as ex:
        resultados = [x for x in ex.map(uno, elegidos) if x]
    if con_monto:
        resultados = sorted(resultados, key=lambda x: x[0], reverse=True)[:top]
    return [x[1] for x in resultados]


def juntar(ahora: datetime) -> tuple[list, list[str], date | None]:
    """(items para la placa, frases para la voz, último día con datos)."""
    from napo_config import ACTIVOS
    items, frases, ultimo_dia = [], [], None

    def sube(v):
        return True if v > 0.05 else False if v < -0.05 else None
    try:
        f, v, var = semanal(_ad("/cotizaciones/dolares/bolsa", "venta"))
        items.append(("Dólar MEP", f"$ {num(v, 2)}", pct(var), sube(var), "venta, al cierre de la semana"))
        frases.append(f"Uno. El dólar MEP: {num(v)} pesos, {'sube' if var > 0 else 'baja'} {num(abs(var), 1)}%.")
        ultimo_dia = f
    except Exception:
        pass
    try:
        f, v, var = semanal(_ad("/finanzas/indices/riesgo-pais", "valor"))
        items.append(("Riesgo país", f"{num(v)} puntos", pct(var), None, "mide cuánto paga la Argentina por endeudarse"))
        frases.append(f"Dos. El riesgo país: {num(v)} puntos, {'sube' if var > 0 else 'baja'} {num(abs(var), 1)}%.")
    except Exception:
        pass
    try:
        sp, nq = semanal(_yahoo("^GSPC")), semanal(_yahoo("^IXIC"))
        ultimo_dia = max(ultimo_dia, sp[0]) if ultimo_dia else sp[0]  # la última rueda (el MEP puede venir atrasado)
        items.append(("Wall Street", f"S&P 500 {pct(sp[2])}", f"Nasdaq {pct(nq[2])}", sube(sp[2] + nq[2]),
                      "variación de la semana"))
        frases.append(f"Tres. Wall Street: el S&P 500 {'sube' if sp[2] > 0 else 'baja'} {num(abs(sp[2]), 1)}% y el Nasdaq "
                      f"{num(abs(nq[2]), 1)}%." if (sp[2] > 0) == (nq[2] > 0) else
                      f"Tres. Wall Street: el S&P 500 {'sube' if sp[2] > 0 else 'baja'} {num(abs(sp[2]), 1)}% y el Nasdaq "
                      f"{'sube' if nq[2] > 0 else 'baja'} {num(abs(nq[2]), 1)}%.")
    except Exception:
        pass
    try:
        filas = requests.get(DATA912, timeout=30).json()
        sem = sorted(cedears_de_la_semana(ACTIVOS, filas), key=lambda x: x[2])
        if len(sem) >= 5:
            t, n, v = sem[-1]
            items.append(("El CEDEAR que más subió", f"{t} · {n}", pct(v), True, "en pesos, en BYMA"))
            frases.append(f"Cuatro. El CEDEAR que más subió: {n}, {num(abs(v), 1)}%.")
            t, n, v = sem[0]
            items.append(("El CEDEAR que más bajó", f"{t} · {n}", pct(v), False, "en pesos, en BYMA"))
            frases.append(f"Cinco. El que más bajó: {n}, {num(abs(v), 1)}%.")
    except Exception:
        pass
    return items, frases, ultimo_dia


def rango_de(fin: date) -> str:
    ini = fin - timedelta(days=fin.weekday())
    if ini.month == fin.month:
        return f"Del {ini.day} al {fin.day} de {_MESES[fin.month - 1]}"
    return f"Del {ini.day} de {_MESES[ini.month - 1]} al {fin.day} de {_MESES[fin.month - 1]}"


def textos(items: list, rango: str) -> dict:
    lineas = "\n".join(f"{i}. {e}: {v}{' (' + x + ')' if x else ''}" for i, (e, v, x, _, _) in enumerate(items, 1))
    return {
        "instagram": f"📊 La semana en {len(items)} números · {rango.lower()}\n\n{lineas}\n\n🎧 Contado con la voz de Lepo, la "
                     "misma del sitio. El mercado del día, para escuchar en un minuto: link en la bio.\n\nFuentes: DolarApi, "
                     "ArgentinaDatos, Yahoo Finance y BYMA. Datos con posible demora. Lepo informa, no recomienda.\n\n"
                     "#dolar #riesgopais #cedears #wallstreet #finanzas #argentina",
        "tiktok": f"📊 La semana en {len(items)} números, {rango.lower()}: " + " · ".join(f"{e} {v}{' ' + x if x else ''}"
                                                                                   for e, v, x, _, _ in items)
                  + ". Todo el mercado, para escuchar: lepofinanzas.com.ar · Lepo informa, no recomienda. #finanzas #argentina",
        "titulo": f"La semana en {len(items)} números 📊",
    }


def _duracion(archivo: str) -> float:
    salida = subprocess.run(["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0", archivo],
                            capture_output=True, text=True).stdout.strip()
    return float(salida or 0)


def main(carpeta: str, ahora: datetime | None = None) -> int:
    ahora = ahora or datetime.now(TZ)
    items, frases, fin = juntar(ahora)
    if len(items) < 3 or not fin:
        print(f"Pocos datos ({len(items)}): no se arma el video.")
        return 1
    os.makedirs(carpeta, exist_ok=True)
    rango = rango_de(fin)
    import io

    from PIL import Image

    from napo_imagen import imagen_semana_numeros
    with open(os.path.join(carpeta, "placa.jpg"), "wb") as f:
        f.write(imagen_semana_numeros(items, rango))
    with open(os.path.join(carpeta, "textos.json"), "w", encoding="utf-8") as f:
        json.dump(textos(items, rango), f, ensure_ascii=False, indent=1)
    # la voz de Lepo (la misma del sitio: es-AR-ElenaNeural, preparar_para_voz)
    from napo_reportes import generar_audio
    from napo_voz import preparar_para_voz
    if len(frases) < 5:  # si faltó algún dato, sin numerar (así no salta del «Dos» al «Cuatro»)
        frases = [x.split(". ", 1)[1] if x.split(". ", 1)[0] in ("Uno", "Dos", "Tres", "Cuatro", "Cinco") else x for x in frases]
    guion = (f"La semana en {len(items)} números, con Lepo. " + " ".join(frases)
             + " Lepo informa, no recomienda.")
    import napo_reportes
    napo_reportes.VELOCIDAD_VOZ = "+20%"  # la misma voz del sitio, un poco más rápida para redes (que sea cortito)
    audio, error = generar_audio(preparar_para_voz(guion))
    voz = os.path.join(carpeta, "voz.mp3")
    if audio:
        with open(voz, "wb") as f:
            f.write(audio)
    total = _duracion(voz) if audio else 14.0
    # escenas: título, cada número cuando la voz llega a él (por largo de cada frase), y la placa completa al final
    largos = [len(x) for x in frases]
    intro = total * 0.12
    resto = max(1.0, total - intro - 2.5)
    escenas = [(Image.open(io.BytesIO(imagen_semana_numeros(items, rango, mostrar=0))), intro)]
    pasos = [resto * x / sum(largos) for x in largos]
    if len(pasos) > len(items):  # los dos CEDEARs: dos frases, dos números
        pasos = pasos[:len(items)]
    for i, seg in enumerate(pasos, 1):
        escenas.append((Image.open(io.BytesIO(imagen_semana_numeros(items, rango, mostrar=i))), seg))
    escenas.append((Image.open(io.BytesIO(imagen_semana_numeros(items, rango))), 2.5 + 0.6))
    from napo_video import video
    mudo = os.path.join(carpeta, "mudo.mp4")
    video(escenas, mudo, fundido=0.2, acercar=False)
    reel = os.path.join(carpeta, "reel.mp4")
    if audio:
        subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-i", mudo, "-i", voz, "-map", "0:v", "-map", "1:a",
                        "-c:v", "copy", "-c:a", "aac", "-b:a", "128k", "-af", "apad", "-shortest", "-movflags", "+faststart",
                        reel], check=True)
        os.remove(mudo)
    else:
        os.replace(mudo, reel)
        print(f"Ojo: sin voz ({error}); el video va mudo.")
    print("Listo: " + " · ".join(f"{e} {v} {x}".strip() for e, v, x, _, _ in items))
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1]) if len(sys.argv) > 1 else print(__doc__) or 2)
