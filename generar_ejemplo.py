"""Genera datos_ejemplo.json (datos INVENTADOS, solo para ver el panel en modo demo)."""
import datetime as dt
import json
import pathlib
import random

random.seed(7)
hoy = dt.date(2026, 12, 11)

captions = {
    "reel": [
        "Facturar no es ganar. Mirá cuánto te queda de verdad en cada venta.",
        "35 de 400 publicaciones perdían plata. Nadie se había dado cuenta.",
        "Así te avisa SamurAI antes de que se corte el stock en Full.",
        "De sellers, para sellers: cómo nació SamurAI.",
        "ACOS de 14% a 8% en dos meses. Te contamos cómo.",
        "SamurAI te avisa. Vos decidís.",
        "Qué hace la Central de Promociones mientras dormís.",
        "Responder preguntas en menos de 5 minutos, todos los días.",
        "Un día en la cuenta de un importador.",
        "60 envíos mal cobrados. $450.000 recuperados.",
    ],
    "carrusel": [
        "5 costos que tu planilla no está sumando (Flex, devoluciones, IIBB…).",
        "Cómo leer tu margen real en Mercado Libre.",
        "Promociones: cuándo te convienen y cuándo te comen el margen.",
        "Checklist para no quedarte sin stock en Full.",
        "Los 5 módulos de SamurAI, explicados en 1 minuto.",
        "Mercado Ads: qué pausar primero.",
        "Qué mira un agente de IA en tu cuenta todos los días.",
        "Preguntas frecuentes sobre seguridad: tu contraseña queda en Mercado Libre.",
    ],
    "foto": [
        "Partner certificado Gold de Mercado Libre.",
        "+25 clientes en más de 6 países.",
        "Finalistas de los Premios ITBA ILAN 2026.",
        "Te devolvemos el control.",
        "Agendá una demo de 30 minutos con un fundador.",
        "Usuarios ilimitados. Sin permanencia.",
    ],
}

posteos = []
for formato, lista in captions.items():
    for c in lista:
        dias_atras = random.randint(1, 44)
        fecha = hoy - dt.timedelta(days=dias_atras)
        noche = random.random() < 0.35
        hora = random.choice([19, 20]) if noche else random.choice([9, 10, 12, 13])
        ts = dt.datetime(fecha.year, fecha.month, fecha.day, hora, random.choice([0, 15, 30]),
                         tzinfo=dt.timezone(dt.timedelta(hours=-3)))
        boost = 1.3 if fecha.weekday() in (1, 2, 3) else (0.7 if fecha.weekday() >= 5 else 1.0)
        boost *= 0.85 if noche else 1.15
        if formato == "reel":
            alcance = int(random.uniform(1400, 3600) * boost)
            likes, coms = int(alcance * random.uniform(.035, .05)), int(alcance * .004)
            saved, shares = int(alcance * .006), int(alcance * .012)
            tipo, mtype = "REELS", "VIDEO"
        elif formato == "carrusel":
            alcance = int(random.uniform(800, 1700) * boost)
            likes, coms = int(alcance * random.uniform(.05, .07)), int(alcance * .006)
            saved, shares = int(alcance * random.uniform(.025, .04)), int(alcance * .01)
            tipo, mtype = "FEED", "CAROUSEL_ALBUM"
        else:
            alcance = int(random.uniform(400, 900) * boost)
            likes, coms = int(alcance * random.uniform(.025, .035)), int(alcance * .002)
            saved, shares = int(alcance * .003), int(alcance * .002)
            tipo, mtype = "FEED", "IMAGE"
        posteos.append({
            "id": str(random.randint(10**16, 10**17)), "caption": c, "media_type": mtype,
            "media_product_type": tipo, "permalink": "https://www.instagram.com/samurai.latam/",
            "timestamp": ts.astimezone(dt.timezone.utc).strftime("%Y-%m-%dT%H:%M:%S+0000"),
            "insights": {"reach": alcance, "views": int(alcance * random.uniform(1.4, 2.2)),
                         "likes": likes, "comments": coms, "saved": saved, "shares": shares,
                         "total_interactions": likes + coms + saved + shares},
        })

historial, seg = [], 980
for i in range(30, 0, -1):
    f = hoy - dt.timedelta(days=i)
    seg += random.randint(0, 6)
    alcance = int(random.uniform(700, 1900) * (1.3 if f.weekday() in (1, 2, 3) else (0.65 if f.weekday() >= 5 else 1)))
    historial.append({"fecha": f.isoformat(),
                      "perfil": {"username": "samurai.latam", "followers_count": seg},
                      "cuenta": {"reach": alcance, "views": int(alcance * 1.9),
                                 "total_interactions": int(alcance * random.uniform(.05, .08))}})

perfil = {"username": "samurai.latam", "name": "SamurAI", "followers_count": seg,
          "follows_count": 204, "media_count": 41}
salida = pathlib.Path(__file__).parent / "datos_ejemplo.json"
salida.write_text(json.dumps({"perfil": perfil, "posteos": posteos, "historial": historial},
                             ensure_ascii=False, indent=1), encoding="utf-8")
print("ok", len(posteos), seg)
