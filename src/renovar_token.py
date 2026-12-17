"""Imprime un token renovado por 60 días más. Lo usa el workflow de GitHub los domingos.

- Tokens IGAA… (Instagram login): se renuevan solos con el token.
- Tokens EAA… (Facebook / Unified login): necesitan META_APP_ID y META_APP_SECRET.
"""
import os
import sys

import requests

from src.instagram import InstagramError, renovar_token


def renovar_token_facebook(token, app_id, app_secret, version="v25.0"):
    r = requests.get(f"https://graph.facebook.com/{version}/oauth/access_token", params={
        "grant_type": "fb_exchange_token", "client_id": app_id,
        "client_secret": app_secret, "fb_exchange_token": token.strip(),
    }, timeout=30).json()
    if "access_token" not in r:
        raise InstagramError(r.get("error", {}).get("message", "No se pudo renovar el token."))
    return r["access_token"]


if __name__ == "__main__":
    token = os.environ.get("IG_TOKEN", "")
    if token.startswith("IG"):
        sys.stdout.write(renovar_token(token))
    else:
        app_id, secret = os.environ.get("META_APP_ID"), os.environ.get("META_APP_SECRET")
        if not (app_id and secret):
            print("Faltan META_APP_ID y META_APP_SECRET para renovar este token.", file=sys.stderr)
            sys.exit(1)
        sys.stdout.write(renovar_token_facebook(token, app_id, secret))
