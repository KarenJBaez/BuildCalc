# Deploy de BuildCalc

La app es **Flask** + estáticos. En producción se recomienda **Gunicorn** (ya definido en `Procfile` y `render.yaml`).

## Render (sugerido)

1. Subí el repo a **GitHub** (o GitLab / Bitbucket conectado a Render).
2. En [Render](https://render.com): **New** → **Blueprint** y elegí el repo, o **Web Service** con:
   - **Runtime**: Python 3
   - **Build command**: `pip install -r requirements.txt`
   - **Start command**: `gunicorn --bind 0.0.0.0:$PORT app:app`
3. Variables de entorno (opcional):
   - `ENABLE_AI`: dejar en `false` en la demo pública. Activar solo en una instancia privada o con autenticación y límites de uso.
   - `OPENAI_API_KEY`: necesaria junto con `ENABLE_AI=true` para el bosquejo. Sin esto, el presupuesto y el PDF siguen funcionando.
   - `OPENAI_MODEL`: por defecto se usa `gpt-4o-mini`.
4. Deploy: Render asigna `PORT` automáticamente; no hace falta fijarlo a mano.

## PDF y fuentes

En **Linux** (Render) suele existir `/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf`. En **Windows** local se usa una fuente del sistema (por ejemplo Arial). Opcionalmente podés colocar `statics/fonts/DejaVuSans.ttf` en el repo para unificar entornos.

## Probar localmente (Windows)

```powershell
pip install -r requirements.txt
python app.py
```

## Seguridad

- No habilitar IA en un endpoint público sin autenticación y límites de uso: cada solicitud puede generar costos.

- La clave de OpenAI **solo** en variables de entorno del servidor, nunca en el frontend ni en el repositorio.

## Desarrollo local con `.env`

Creá un archivo `.env` en la raíz del proyecto (podés partir de `.env.example`). Flask carga esas variables al arrancar (`python-dotenv`). En producción seguí usando el panel del host para las variables.
