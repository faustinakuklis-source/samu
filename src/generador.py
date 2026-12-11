"""Le pide a Claude el análisis, las ideas y los posteos de la semana."""
import datetime as dt
import json
import re

from src.analisis import DIAS

SISTEMA = """Sos el estratega de contenido y redactor de Instagram de la marca descripta abajo.
Escribís en español rioplatense, con voseo. Respetás al pie de la letra el manual de marca:
su tono, lo que NO hace y su sistema visual.
Tomás decisiones a partir de los datos: repetís lo que funciona y corregís lo que no.
Nunca inventás números, clientes, casos, precios ni promesas: usás solo los datos del manual y de Instagram.
Respondés SOLO con un objeto JSON válido, sin texto antes ni después."""


def _json(texto):
    texto = re.sub(r"^```(?:json)?|```$", "", texto.strip(), flags=re.M).strip()
    inicio, fin = texto.find("{"), texto.rfind("}")
    return json.loads(texto[inicio:fin + 1])


def _llamar(cliente, modelo, prompt, max_tokens):
    msg = cliente.messages.create(
        model=modelo, max_tokens=max_tokens, system=SISTEMA,
        messages=[{"role": "user", "content": prompt}],
    )
    return _json("".join(b.text for b in msg.content if b.type == "text"))


def _contexto(marca, ajustes, analisis, hoy):
    datos = {k: analisis[k] for k in ("kpis", "por_formato", "por_dia", "por_franja")}
    datos["mejores_posteos"] = [
        {k: p[k] for k in ("formato", "fecha", "dia", "hora", "caption", "alcance", "engagement", "guardados")}
        for p in analisis["top"]]
    datos["peores_posteos"] = [
        {k: p[k] for k in ("formato", "fecha", "dia", "hora", "caption", "alcance", "engagement")}
        for p in analisis["peores"]]
    return f"""# MANUAL DE MARCA
{marca}

# AJUSTES
Cuenta: @{ajustes['cuenta']}
Posteos por semana: {ajustes['posteos_por_semana']}
Formatos que usa: {', '.join(ajustes['formatos'])}
Temas / pilares (cada posteo lleva uno): {', '.join(ajustes['temas'])}
Hoy es {DIAS[hoy.weekday()]} {hoy.isoformat()} (Argentina). Tené en cuenta la época del año,
fechas especiales cercanas y el clima.

# DATOS DE INSTAGRAM (últimos posteos y días)
{json.dumps(datos, ensure_ascii=False, indent=1)}
"""


def generar_plan(cliente, modelo, marca, ajustes, analisis, hoy, inicio, plan_anterior=None):
    fechas = [(inicio + dt.timedelta(days=i)) for i in range(7)]
    anteriores = ""
    if plan_anterior:
        anteriores = "\n# POSTEOS DE LA SEMANA ANTERIOR (no los repitas)\n" + "\n".join(
            f"- {p.get('titulo')}" for p in plan_anterior.get("semana", []))
    prompt = _contexto(marca, ajustes, analisis, hoy) + anteriores + f"""

# TAREA
Armá el plan de Instagram para la semana del {fechas[0].isoformat()} al {fechas[-1].isoformat()}:
exactamente {ajustes['posteos_por_semana']} posteos, en los días y horarios que mejor funcionan según los datos.
Cada posteo tiene que estar listo para producir y publicar.

Devolvé este JSON:
{{
  "semana": [
    {{
      "fecha": "AAAA-MM-DD",
      "hora": "HH:MM",
      "formato": "reel | carrusel | historia",
      "tema": "uno de los temas / pilares",
      "titulo": "nombre corto interno del posteo",
      "objetivo": "alcance | comunidad | guardados | venta",
      "gancho": "lo primero que se ve o se escucha (primeros 2 segundos o portada)",
      "desarrollo": ["para reel: escena por escena con segundos y texto en pantalla; para carrusel: texto de cada slide; para historia: cada pantalla y su sticker"],
      "caption": "texto completo para pegar en Instagram, con saltos de línea \\n",
      "hashtags": ["#..."],
      "visual": "indicaciones de diseño siguiendo el manual (colores en HEX, qué palabra lleva el resaltado, sello, CTA)",
      "por_que": "qué dato o aprendizaje justifica este posteo"
    }}
  ]
}}"""
    plan = _llamar(cliente, modelo, prompt, 9000)
    plan["inicio"] = inicio.isoformat()
    plan["generado"] = hoy.isoformat()
    for p in plan["semana"]:
        p["dia"] = DIAS[dt.date.fromisoformat(p["fecha"]).weekday()]
    plan["semana"].sort(key=lambda p: p["fecha"] + p.get("hora", ""))
    return plan


def generar_diario(cliente, modelo, marca, ajustes, analisis, hoy, plan):
    semana = "\n".join(f"- {p['fecha']} {p['formato']}: {p['titulo']}" for p in plan.get("semana", []))
    prompt = _contexto(marca, ajustes, analisis, hoy) + f"""

# PLAN DE ESTA SEMANA (ya definido)
{semana}

# TAREA
Escribí el informe de hoy y 5 ideas NUEVAS que no estén en el plan.
Devolvé este JSON:
{{
  "resumen": "2 o 3 oraciones en lenguaje simple: cómo viene la cuenta y qué cambió",
  "aprendizajes": ["3 aprendizajes concretos sacados de los datos, cada uno con su número"],
  "alerta": "algo que requiere atención hoy, o cadena vacía",
  "ideas": [
    {{"titulo": "...", "formato": "reel | carrusel | historia", "gancho": "...", "por_que": "..."}}
  ]
}}"""
    return _llamar(cliente, modelo, prompt, 2500)
