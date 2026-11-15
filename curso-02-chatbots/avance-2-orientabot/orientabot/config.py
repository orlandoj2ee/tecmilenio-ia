"""Rutas del proyecto, en un solo lugar.

Si mueves una carpeta, solo cambias este archivo.
"""
from pathlib import Path

# parents[1]: de orientabot/config.py sube 2 niveles → la carpeta codigo/
RAIZ = Path(__file__).resolve().parents[1]

DATOS = RAIZ / 'datos'            # entrada: CSV y TXT
RESULTADOS = RAIZ / 'resultados'  # salida: reportes, imágenes, tablas
MODELOS = RAIZ / 'modelos'        # modelos entrenados (.joblib)

SEMILLA = 42                      # misma semilla en todo el proyecto: resultados reproducibles
