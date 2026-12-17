"""Conexión con la API de Instagram (cuentas profesionales)."""
import datetime as dt

import requests


class InstagramError(Exception):
    pass


METRICAS_CUENTA = [
    "reach", "views", "accounts_engaged", "total_interactions",
    "likes", "comments", "shares", "saves", "profile_links_taps",
]

METRICAS_POST = {
    "FEED": ["reach", "views", "likes", "comments", "saved", "shares", "total_interactions"],
    "REELS": ["reach", "views", "likes", "comments", "saved", "shares",
              "total_interactions", "ig_reels_avg_watch_time"],
}


class Instagram:
    def __init__(self, token, user_id=None, version="v25.0"):
        if not token:
            raise InstagramError("Falta el token de Instagram (IG_TOKEN).")
        self.token = token.strip()
        self.user_id = (user_id or "me").strip()
        # Los tokens de "Instagram login" empiezan con IG; los de Facebook login no.
        host = "graph.instagram.com" if self.token.startswith("IG") else "graph.facebook.com"
        self.base = f"https://{host}/{version}"

    def _get(self, ruta, **params):
        params["access_token"] = self.token
        r = requests.get(f"{self.base}/{ruta}", params=params, timeout=30)
        try:
            data = r.json()
        except ValueError:
            raise InstagramError(f"Respuesta inválida de Instagram (HTTP {r.status_code}).")
        if "error" in data:
            raise InstagramError(data["error"].get("message", "Error desconocido de Instagram."))
        return data

    def _insights(self, ruta, metricas, **params):
        """Pide varias métricas; si alguna no está disponible, las pide de a una."""
        try:
            items = self._get(ruta, metric=",".join(metricas), **params).get("data", [])
        except InstagramError:
            items = []
            for m in metricas:
                try:
                    items += self._get(ruta, metric=m, **params).get("data", [])
                except InstagramError:
                    pass
        salida = {}
        for item in items:
            if "total_value" in item:
                valor = item["total_value"].get("value", 0)
            else:
                valor = sum(v.get("value", 0) for v in item.get("values", [])
                            if isinstance(v.get("value"), (int, float)))
            salida[item["name"]] = valor
        return salida

    def perfil(self):
        return self._get(self.user_id, fields="username,name,followers_count,follows_count,media_count")

    def insights_cuenta(self, dia: dt.date, tz):
        desde = int(dt.datetime.combine(dia, dt.time(), tzinfo=tz).timestamp())
        return self._insights(f"{self.user_id}/insights", METRICAS_CUENTA, period="day",
                              metric_type="total_value", since=desde, until=desde + 86400)

    def posteos(self, limite=30):
        campos = ("id,caption,media_type,media_product_type,permalink,timestamp,"
                  "like_count,comments_count,thumbnail_url,media_url")
        data = self._get(f"{self.user_id}/media", fields=campos, limit=min(limite, 50)).get("data", [])
        for p in data:
            tipo = p.get("media_product_type", "FEED")
            p["insights"] = self._insights(f"{p['id']}/insights",
                                           METRICAS_POST.get(tipo, METRICAS_POST["FEED"]))
        return data


def renovar_token(token):
    """Extiende 60 días un token de Instagram login (tiene que tener más de 24 h)."""
    r = requests.get("https://graph.instagram.com/refresh_access_token",
                     params={"grant_type": "ig_refresh_token", "access_token": token.strip()},
                     timeout=30).json()
    if "access_token" not in r:
        raise InstagramError(r.get("error", {}).get("message", "No se pudo renovar el token."))
    return r["access_token"]
