# BuildCalc Studio

Herramienta web de estimación preliminar de costos de construcción, desarrollada por Karen Jazmin Baez. Une arquitectura y desarrollo web para facilitar una primera aproximación al presupuesto de una obra.

## Funcionalidades

- Cálculo por superficie, sistema constructivo, nivel, tarifa definida por sistema y superficies adicionales; USD o ARS mediante cotización automática del dólar blue o manual.
- Desglose orientativo de materiales (50 %), mano de obra (40 %) y otros (10 %).
- Exportación de presupuestos en PDF.
- API JSON con validación de datos.
- Bosquejos conceptuales de texto con IA (opcional, desactivado por defecto).

**Referencias suministradas para BuildCalc (USD/m²):** tradicional base 1.300 y premium 1.700; en seco con contenedor base 700 y premium 1.100; cocheras, pérgolas y decks 300. Cotización automática de venta del dólar blue según Ámbito Financiero, vía DolarApi (caché de 5 minutos), con alternativa manual si no está disponible. El PDF conserva la cotización utilizada. Los porcentajes son simplificaciones y no reemplazan cómputos ni cotizaciones profesionales.

## Diseño

Interfaz en negro y gris grafito, adaptable a escritorio y móvil. La portada incluye una imagen arquitectónica ilustrativa de una vivienda de dos plantas generada con IA; la imagen nocturna ya formaba parte del proyecto. No representan obras ejecutadas por la autora.

## Tecnologías

Python, Flask, JavaScript, HTML, CSS, Bootstrap, fpdf2 y Gunicorn.

## Ejecutar localmente

Requiere Python 3.10 o superior.

```bash
git clone https://github.com/KarenJBaez/BuildCalc.git
cd BuildCalc
python -m venv .venv
```

Activar el entorno en Windows (PowerShell): `.\.venv\Scripts\Activate.ps1`; en Linux/macOS: `source .venv/bin/activate`.

```bash
pip install -r requirements.txt
python app.py
```

Abrir http://127.0.0.1:5000. No requiere clave API para la calculadora ni para el PDF.

## Estructura

```text
app.py                Rutas Flask
presupuesto_core.py   Cálculo y validación
presupuesto_pdf.py    Exportación PDF
bosquejo_ia.py        Integración de IA opcional
templates/            Interfaz HTML
statics/              CSS, JavaScript y recursos
tests/                Pruebas automatizadas
```

## Pruebas

```bash
python -m unittest discover -s tests -v
```

## Despliegue

Ver [DEPLOY.md](DEPLOY.md) para instrucciones de Render. Mantener la función de IA desactivada en la demo pública hasta implementar autenticación y límites de uso. Nunca subir claves de API.

Proyecto de portfolio en desarrollo.
