"""Convierte los datos crudos de Instagram en métricas fáciles de leer."""
import datetime as dt
from collections import defaultdict

DIAS = ["lunes", "martes", "miércoles", "jueves", "viernes", "sábado", "domingo"]


def formato(p):
    if p.get("media_product_type") == "REELS":
        return "reel"
    if p.get("media_type") == "CAROUSEL_ALBUM":
        return "carrusel"
    if p.get("media_type") == "VIDEO":
        return "video"
    return "foto"


def franja(hora):
    if 6 <= hora < 12:
        return "mañana (6-12)"
    if 12 <= hora < 18:
        return "tarde (12-18)"
    if 18 <= hora < 24:
        return "noche (18-24)"
    return "madrugada (0-6)"


def enriquecer(p, tz):
    ins = p.get("insights", {})
    likes = ins.get("likes", p.get("like_count", 0)) or 0
    comentarios = ins.get("comments", p.get("comments_count", 0)) or 0
    guardados = ins.get("saved", 0) or 0
    compartidos = ins.get("shares", 0) or 0
    interacciones = ins.get("total_interactions") or (likes + comentarios + guardados + compartidos)
    alcance = ins.get("reach", 0) or 0
    fecha = dt.datetime.strptime(p["timestamp"], "%Y-%m-%dT%H:%M:%S%z").astimezone(tz)
    return {
        "id": p.get("id"),
        "formato": formato(p),
        "fecha": fecha.date().isoformat(),
        "dia": DIAS[fecha.weekday()],
        "hora": fecha.strftime("%H:%M"),
        "franja": franja(fecha.hour),
        "caption": (p.get("caption") or "")[:280],
        "link": p.get("permalink"),
        "imagen": p.get("thumbnail_url") or p.get("media_url"),
        "alcance": alcance,
        "vistas": ins.get("views", 0) or 0,
        "likes": likes,
        "comentarios": comentarios,
        "guardados": guardados,
        "compartidos": compartidos,
        "interacciones": interacciones,
        "engagement": round(interacciones / alcance * 100, 2) if alcance else 0.0,
    }


def _agrupar(posts, clave, orden=None):
    grupos = defaultdict(list)
    for p in posts:
        grupos[p[clave]].append(p)
    filas = []
    for k, ps in grupos.items():
        filas.append({
            clave: k,
            "posteos": len(ps),
            "alcance": round(sum(p["alcance"] for p in ps) / len(ps)),
            "engagement": round(sum(p["engagement"] for p in ps) / len(ps), 2),
            "guardados": round(sum(p["guardados"] for p in ps) / len(ps), 1),
        })
    if orden:
        filas.sort(key=lambda f: orden.index(f[clave]) if f[clave] in orden else 99)
    else:
        filas.sort(key=lambda f: -f["engagement"])
    return filas


def analizar(posteos_crudos, historial, tz):
    posts = [enriquecer(p, tz) for p in posteos_crudos]
    posts.sort(key=lambda p: p["fecha"] + p["hora"], reverse=True)
    con_alcance = [p for p in posts if p["alcance"] > 0]
    ranking = sorted(con_alcance, key=lambda p: -p["engagement"])

    serie = [{
        "fecha": h["fecha"],
        "seguidores": h.get("perfil", {}).get("followers_count"),
        "alcance": h.get("cuenta", {}).get("reach", 0),
        "interacciones": h.get("cuenta", {}).get("total_interactions", 0),
        "vistas": h.get("cuenta", {}).get("views", 0),
    } for h in sorted(historial, key=lambda h: h["fecha"])]

    ult7 = serie[-7:]
    seguidores = [s["seguidores"] for s in serie if s["seguidores"] is not None]
    delta = seguidores[-1] - seguidores[-8] if len(seguidores) >= 8 else (
        seguidores[-1] - seguidores[0] if seguidores else 0)

    hace7 = (dt.date.fromisoformat(serie[-1]["fecha"]) - dt.timedelta(days=6)).isoformat() if serie else ""

    kpis = {
        "seguidores": seguidores[-1] if seguidores else None,
        "seguidores_7d": delta,
        "alcance_7d": sum(s["alcance"] or 0 for s in ult7),
        "interacciones_7d": sum(s["interacciones"] or 0 for s in ult7),
        "engagement_prom": round(sum(p["engagement"] for p in con_alcance) / len(con_alcance), 2)
        if con_alcance else 0,
        "posteos_7d": sum(1 for p in posts if p["fecha"] >= hace7),
    }

    return {
        "kpis": kpis,
        "serie": serie,
        "por_formato": _agrupar(con_alcance, "formato"),
        "por_dia": _agrupar(con_alcance, "dia", DIAS),
        "por_franja": _agrupar(con_alcance, "franja",
                               ["mañana (6-12)", "tarde (12-18)", "noche (18-24)", "madrugada (0-6)"]),
        "top": ranking[:5],
        "peores": ranking[-3:][::-1] if len(ranking) > 5 else [],
        "recientes": posts[:12],
    }
