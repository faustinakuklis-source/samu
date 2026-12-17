"""Arma el panel HTML a partir de la plantilla."""
import json
import pathlib

PLANTILLA = pathlib.Path(__file__).parent / "plantilla.html"


def generar_panel(datos, salida):
    html = PLANTILLA.read_text(encoding="utf-8")
    js = json.dumps(datos, ensure_ascii=False).replace("</", "<\\/")
    html = html.replace("/*__DATOS__*/null", js)
    salida = pathlib.Path(salida)
    salida.parent.mkdir(parents=True, exist_ok=True)
    salida.write_text(html, encoding="utf-8")
    return salida
