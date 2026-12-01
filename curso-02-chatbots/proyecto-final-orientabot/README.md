# Proyecto Final · OrientaBot

Asistente de **trámites escolares**: entiende texto, clasifica documentos y los coordina un **agente híbrido**.

Proyecto académico. **No** es un servicio oficial de Tecmilenio.

## Arquitectura

```
usuario ⇄ Streamlit ⇄ HTTP/JSON ⇄ API Flask ⇄ agente ⇄ chatbot (TF-IDF + SVM)
          app/                     api/        │      ⇄ visión  (EfficientNet-B0)
                                               └ memoria, plan, reflexión y traza
```

| Carpeta | Qué hace |
|---|---|
| `app/` | Interfaz web. No carga modelos: le pregunta a la API |
| `api/` | API REST: validación, sesiones, límite y monitoreo |
| `orientabot/agente/` | Agente: reactivo + planear, ejecutar, reflexionar |
| `orientabot/texto/` | Preprocesamiento y clasificador de intenciones |
| `orientabot/vision/` | Clasificador de documentos |
| `orientabot/bot/` | Árboles de diálogo y contexto |
| `pruebas/` | 40 pruebas automáticas |
| `scripts/` | Entrenamiento y evaluación (Avance 2) |

## API

| Ruta | Recibe | Entrega |
|---|---|---|
| `GET /health` | — | Estado |
| `POST /chatbot` | JSON `{texto}` | Intención y confianza |
| `POST /predict-image` | archivo `imagen` | Documento y probabilidades |
| `POST /agente` | `sesion`, `texto`, `imagen` | Respuesta completa y traza |
| `DELETE /agente/<sesion>` | — | Olvida la conversación |
| `POST /feedback` | JSON `{peticion, valor}` | Cuenta un 👍/👎 anónimo |
| `GET /metricas` | — | Contadores anónimos |

Los errores siempre son JSON: `{"ok": false, "error": {"codigo", "mensaje"}}`.

## Correr (Python 3.12)

```bash
python3.12 -m venv .venv
.venv/bin/pip install -r requirements.txt
.venv/bin/streamlit run app/orientabot_app.py     # prende la API sola
.venv/bin/python -m unittest discover pruebas     # pruebas
```

Solo la API: `.venv/bin/python -m api.servidor`

## Variables de entorno

| Variable | Por defecto | Para qué |
|---|---|---|
| `API_URL` | (vacía) | Usar una API en otro servidor |
| `PUERTO_API` | 5000 | Puerto de la API local |
| `LIMITE_SESION` / `LIMITE_GLOBAL` | 30 / 300 | Mensajes por minuto |
| `GUARDAR_LOGS` | 0 | `1` guarda conversaciones (solo pruebas locales) |

## Memoria

La API predice con **ONNX Runtime** (`modelos/cnn.onnx`), sin PyTorch, y con un solo hilo para la CNN.
Tras 300 fotos con 4 usuarios: de 596 MB a 269 MB. Las 700 predicciones comparadas son iguales.
Para entrenar o exportar (`scripts/paso_10_exportar_onnx.py`) sí hacen falta `torch`, `torchvision` y `onnx`.

## Privacidad

Por defecto **no** se guardan mensajes ni imágenes. El monitoreo solo cuenta.
Los documentos de `datos/imagenes_mx/` son **sintéticos**.
