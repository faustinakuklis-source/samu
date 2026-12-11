# SamurAI · Panel diario de Instagram

Todos los días a las 8:00 (hora de Argentina), este proyecto:

1. Trae las estadísticas de **@samurai.latam**: seguidores, alcance, interacciones y el rendimiento de cada posteo.
2. Analiza qué funciona: formato, día y horario.
3. Le pide a Claude, siguiendo el manual de marca de SamurAI (voz, módulos, casos reales y CTA a la demo):
   - el **informe del día** (resumen, aprendizajes y alertas),
   - **5 ideas nuevas**,
   - los domingos, el **plan de la semana** con cada posteo listo: gancho, guion o slides, caption, hashtags e indicaciones de diseño.
4. Publica todo en un **panel web** que podés abrir desde el celu.

Hasta que cargues el token de Instagram funciona en **modo demo**, con estadísticas de ejemplo.

---

## Qué necesitás

| Dato | Dónde se consigue | Dónde va |
|---|---|---|
| Token de Instagram (el EAA… extendido a 60 días) | Meta for Developers → Login URL de tu app, o Generate token. Después: developers.facebook.com/tools/debug/accesstoken → Extend Access Token | Secret `IG_TOKEN` |
| API key de Anthropic | console.anthropic.com → API Keys | Secret `ANTHROPIC_API_KEY` |
| ID de la cuenta de Instagram de samurai.latam | Abrí `https://graph.facebook.com/v25.0/me?fields=id,username&access_token=TU_TOKEN` y copiá el `id` | `config/ajustes.json` → `ig_user_id` (no es secreto) |

**Nunca pegues el token ni la API key dentro de los archivos.** Van solo en los *Secrets* de GitHub.

---

## Cómo ponerlo en marcha

### Opción A: con Claude Code (la más fácil)
Abrí Claude Code dentro de esta carpeta y pedile:

> Subí este proyecto a un repositorio nuevo de GitHub llamado samurai-panel, activá GitHub Pages desde la carpeta /docs de la rama main y corré el workflow "SamurAI diario" una vez.

Después cargá los secrets (paso 2 de la opción B).

### Opción B: a mano desde la web de GitHub
1. **Creá el repositorio.** En github.com tocá **New repository**, ponele `samurai-panel` y creálo.
   Subí todos los archivos con **"uploading an existing file"**.
   Ojo: en Mac la carpeta `.github` está oculta. Para verla en Finder apretá **Cmd + Shift + .** y no te olvides de subirla.
2. **Cargá los secrets.** En el repo andá a **Settings → Secrets and variables → Actions → New repository secret** y creá:
   - `IG_TOKEN`: el token de Instagram.
   - `ANTHROPIC_API_KEY`: tu clave de Anthropic.
3. **Activá el panel web.** Andá a **Settings → Pages → Source: Deploy from a branch** y elegí la rama `main`, carpeta `/docs`. Guardá.
   El panel queda en `https://TU-USUARIO.github.io/samurai-panel/`.
4. **Correlo por primera vez.** Andá a **Actions → SamurAI diario → Run workflow**. En unos 2 minutos el panel ya se actualiza.

Desde ahí corre solo todos los días.

---

## Para ajustar

- **`config/marca.md`**: voz, módulos, casos y números de SamurAI. Claude **solo usa los números que están ahí**: cuando haya un caso nuevo o cambie un dato (por ejemplo, la cantidad de clientes), actualizalo ahí.
- **`config/ajustes.json`**: ID de la cuenta, cuántos posteos por semana, formatos, temas (los 5 módulos + Marca, con sus colores), qué día se arma el plan y qué modelo de Claude se usa.
- **Rehacer el plan de la semana:** Actions → SamurAI diario → Run workflow → tildá "Rehacer el plan de la semana".

## Para tener en cuenta

- **Privacidad:** si el repositorio es público, el panel y las estadísticas también lo son (aunque nadie va a dar con el link si no se lo pasás). GitHub Pages en repos privados necesita un plan pago de GitHub.
- **El token de Instagram vence a los 60 días.** Para que se renueve solo todos los domingos, cargá además estos secrets:
  - `META_APP_ID`: `1012679491913296` (el ID de tu app de Meta).
  - `META_APP_SECRET`: Meta for Developers → App settings → Basic → App secret.
  - `GH_PAT`: un *Personal access token* de GitHub (Settings → Developer settings → Fine-grained tokens, con permiso **Secrets: read and write** sobre este repo).
  Si no los cargás, cada 2 meses tenés que generar un token nuevo y reemplazar `IG_TOKEN`.
- **Costo de Claude:** son unas pocas llamadas por día. Con pocos dólares de crédito alcanza para meses.
- **Historial:** las estadísticas de cada día se guardan en `data/historial/`. El gráfico de seguidores se va completando con el tiempo.

## Probarlo en tu compu

```bash
pip install -r requirements.txt
python main.py --demo          # panel con datos de ejemplo → abrí docs/index.html
```
