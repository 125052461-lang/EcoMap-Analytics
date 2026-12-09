# EcoMap Analytics
Dashboard de registros de aves de Querétaro mediante eBird API 2.0.

## Ejecutar en Windows
1. Abre PowerShell dentro de esta carpeta.
2. `python -m pip install -r requirements.txt`
3. Copia `secrets.toml.ejemplo` a `.streamlit/secrets.toml` y sustituye el valor por tu llave privada.
4. `python -m streamlit run app.py`

## Publicar
Crea un repositorio público en GitHub. Sube app.py, requirements.txt, .gitignore, secrets.toml.ejemplo y README.md. Nunca subas secrets.toml real. En https://share.streamlit.io crea una app con ese repositorio y app.py como archivo principal. En Advanced settings / Secrets pega la línea mi_token con tu llave real. Comprueba que abre desde datos móviles.

## Verificación
La app consulta 30 días completos mediante el endpoint histórico, con caché de 24 horas. Verifica que Base limpia muestre al menos 200 registros y revisa los filtros. No se han probado llamadas autenticadas durante la creación del paquete. El reporte final necesita una captura y lecturas de los datos obtenidos realmente.

Documentación: https://documenter.getpostman.com/view/664302/S1ENwy59?version=latest
