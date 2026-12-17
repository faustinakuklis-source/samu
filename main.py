"""SamurAI · panel diario de Instagram.

Uso:
  python main.py            corre con datos reales (necesita IG_TOKEN y ANTHROPIC_API_KEY)
  python main.py --demo     usa datos de ejemplo para ver cómo queda el panel
  python main.py --plan     fuerza a rehacer el plan de la semana
"""
import argparse
import datetime as dt
import json
import os
import pathlib
import sys
from zoneinfo import ZoneInfo

from src.analisis import DIAS, analizar
from src.panel import generar_panel

RAIZ = pathlib.Path(__file__).parent
DATA = RAIZ / "data"


def leer_json(ruta, defecto=None):
    try:
        return json.loads(pathlib.Path(ruta).read_text(encoding="utf-8"))
    except (FileNotFoundError, json.JSONDecodeError):
        return defecto


def guardar_json(ruta, datos):
    ruta = pathlib.Path(ruta)
    ruta.parent.mkdir(parents=True, exist_ok=True)
    ruta.write_text(json.dumps(datos, ensure_ascii=False, indent=2), encoding="utf-8")


def traer_datos_reales(ajustes, hoy, tz):
    from src.instagram import Instagram
    token = os.environ.get("IG_TOKEN", "")
    user_id = os.environ.get("IG_USER_ID") or ajustes.get("ig_user_id")
    if not token.startswith("IG") and not user_id:
        raise RuntimeError("Con un token que empieza con EAA hace falta el ID de la cuenta de "
                           "Instagram: cargalo en config/ajustes.json (ig_user_id) o en el secret IG_USER_ID.")
    ig = Instagram(token, user_id, ajustes["api_version"])
    ayer = hoy - dt.timedelta(days=1)
    perfil = ig.perfil()
    snapshot = {"fecha": ayer.isoformat(), "perfil": perfil, "cuenta": ig.insights_cuenta(ayer, tz)}
    guardar_json(DATA / "historial" / f"{ayer.isoformat()}.json", snapshot)
    posteos = ig.posteos(ajustes["posteos_a_analizar"])
    guardar_json(DATA / "posteos.json", posteos)
    historial = [leer_json(f) for f in sorted((DATA / "historial").glob("*.json"))]
    return perfil, posteos, [h for h in historial if h]


def fin_del_plan(plan):
    """Último día que cubre el plan: el campo "fin" si lo tiene, si no, una semana."""
    if plan.get("fin"):
        return dt.date.fromisoformat(plan["fin"])
    return dt.date.fromisoformat(plan["inicio"]) + dt.timedelta(days=6)


def plan_fijo_vigente(hoy):
    """Un plan armado a mano ("fijo": true) en data/plan_semana.json, si todavía no venció."""
    plan = leer_json(DATA / "plan_semana.json")
    if plan and plan.get("fijo") and hoy <= fin_del_plan(plan):
        return plan
    return None


def inicio_del_plan(plan, hoy, dia_plan):
    """Devuelve desde qué fecha hay que armar un plan nuevo, o None si el actual sirve."""
    if not plan or not plan.get("semana"):
        return hoy
    if hoy > fin_del_plan(plan):
        return hoy
    if plan.get("fijo"):  # plan armado a mano: no se toca hasta su fecha de fin
        return None
    if DIAS[hoy.weekday()] == dia_plan:
        proximo = hoy + dt.timedelta(days=1)
        if plan["inicio"] < proximo.isoformat():
            return proximo
    return None


def correr_demo_fechas(contenido, hoy):
    """En modo demo corre las fechas del plan de ejemplo para que arranque hoy."""
    plan = contenido["plan"]
    delta = hoy - dt.date.fromisoformat(plan["inicio"])
    plan["inicio"] = hoy.isoformat()
    for p in plan["semana"]:
        f = dt.date.fromisoformat(p["fecha"]) + delta
        p["fecha"], p["dia"] = f.isoformat(), DIAS[f.weekday()]
    return contenido


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--demo", action="store_true")
    ap.add_argument("--plan", action="store_true")
    args = ap.parse_args()

    ajustes = leer_json(RAIZ / "config" / "ajustes.json")
    marca = (RAIZ / "config" / "marca.md").read_text(encoding="utf-8")
    tz = ZoneInfo(ajustes["zona_horaria"])
    hoy = dt.datetime.now(tz).date()

    if args.demo:
        ej = leer_json(RAIZ / "ejemplo" / "datos_ejemplo.json")
        perfil, posteos, historial = ej["perfil"], ej["posteos"], ej["historial"]
    else:
        try:
            perfil, posteos, historial = traer_datos_reales(ajustes, hoy, tz)
        except Exception as e:  # noqa: BLE001
            sys.exit(f"No se pudieron traer los datos de Instagram: {e}")

    analisis = analizar(posteos, historial, tz)

    clave = os.environ.get("ANTHROPIC_API_KEY")
    if clave:
        import anthropic
        from src.generador import generar_diario, generar_plan
        cliente = anthropic.Anthropic(api_key=clave)
        modelo = ajustes["modelo"]
        plan_ruta = DATA / "plan_semana.json"
        plan = leer_json(plan_ruta)
        if args.demo and not plan_fijo_vigente(hoy):
            plan_ruta = DATA / "plan_demo.json"
            plan = leer_json(plan_ruta)
        inicio = hoy if args.plan else inicio_del_plan(plan, hoy, ajustes["dia_del_plan"])
        if inicio:
            print(f"Armando el plan de la semana desde {inicio}…")
            plan = generar_plan(cliente, modelo, marca, ajustes, analisis, hoy, inicio, plan)
            guardar_json(plan_ruta, plan)
        print("Escribiendo el informe de hoy…")
        diario = generar_diario(cliente, modelo, marca, ajustes, analisis, hoy, plan)
        contenido = {"plan": plan, "diario": diario}
    elif args.demo:
        contenido = correr_demo_fechas(leer_json(RAIZ / "ejemplo" / "contenido_ejemplo.json"), hoy)
        fijo = plan_fijo_vigente(hoy)
        if fijo:
            contenido["plan"] = fijo
            contenido["diario"]["alerta"] = ""
    else:
        sys.exit("Falta ANTHROPIC_API_KEY para generar ideas y posteos.")

    datos = {
        "generado": dt.datetime.now(tz).strftime("%d/%m/%Y %H:%M"),
        "hoy": hoy.isoformat(),
        "demo": args.demo,
        "cuenta": perfil.get("username", ajustes["cuenta"]),
        "marca": ajustes.get("marca", ""),
        "temas": ajustes.get("temas", {}),
        "perfil": perfil,
        **analisis,
        "plan": contenido["plan"],
        "diario": contenido["diario"],
    }
    salida = generar_panel(datos, RAIZ / "docs" / "index.html")
    print(f"Panel listo: {salida}")


if __name__ == "__main__":
    main()
