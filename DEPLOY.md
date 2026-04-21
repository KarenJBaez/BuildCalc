# Deploy de BuildCalc

La app es **Flask** + estáticos. En producción se recomienda **Gunicorn** (ya definido en `Procfile` y `render.yaml`).

## Render (sugerido)

1. Subí el repo a **GitHub** (o GitLab / Bitbucket conectado a Render).
2. En [Render](https://render.com): **New** → **Blueprint** y elegí el repo, o **Web Service** con:
   - **Runtime**: Python 3
   - **Build command**: `pip install -r requirements.txt`
   - **Start command**: `gunicorn --bind 0.0.0.0:$PORT app:app`
3. Variables de entorno (opcional):
   - `OPENAI_API_KEY`: para el botón “Bosquejo con IA”. Sin esto, el presupuesto y el PDF siguen funcionando.
   - `OPENAI_MODEL`: por defecto se usa `gpt-4o-mini`.
4. Deploy: Render asigna `PORT` automáticamente; no hace falta fijarlo a mano.

## PDF y fuentes

En **Linux** (Render) suele existir `/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf`. En **Windows** local se usa una fuente del sistema (por ejemplo Arial). Opcionalmente podés colocar `statics/fonts/DejaVuSans.ttf` en el repo para unificar entornos.

## Probar localmente en modo producción

```powershell
pip install -r requirements.txt
$env:PORT=8000
gunicorn --bind 127.0.0.1:8000 app:app
```

## Seguridad

- La clave de OpenAI **solo** en variables de entorno del servidor, nunca en el frontend ni en el repositorio.

## Desarrollo local con `.env`

Creá un archivo `.env` en la raíz del proyecto (podés partir de `.env.example`). Flask carga esas variables al arrancar (`python-dotenv`). En producción seguí usando el panel del host para las variables.
