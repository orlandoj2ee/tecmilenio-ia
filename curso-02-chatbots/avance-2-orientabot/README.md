# Avance 2 · OrientaBot multimodal (NLP + visión)

Clasificador de intenciones (TF-IDF de caracteres + SVM) que sustituye a las reglas del Avance 1,
CNN con transfer learning (EfficientNet-B0) que reconoce 5 tipos de documento, y la integración
de los dos en el mismo gestor de diálogo.

| Resultado | Valor |
|---|---|
| Intenciones, 200 preguntas del Avance 1 | reglas 65 % → **SVM 90 %** |
| Intenciones, preguntas con dedazos | 43 % → **86 %** |
| Documentos, test RVL-CDIP (500) | accuracy **81.6 %**, F1 81.5 % |
| Documentos, test mexicano sintético (200) | accuracy 75.5 % |

## Reproducir

```bash
pip install -r requirements.txt
# Texto (instrucciones 2 a 5): todo está en datos/
python scripts/paso_02_generar_dataset.py
python scripts/paso_05a_ablacion.py
python scripts/paso_05b_evaluar.py
# Imágenes (instrucciones 6 a 8): bajar el subconjunto de RVL-CDIP (~1.1 GB)
mkdir -p datos/rvl_cdip_parquet && cd datos/rvl_cdip_parquet
B=https://huggingface.co/api/datasets/jinhybr/rvl_cdip_400_train_val_test/parquet/default
for s in train/0 train/1 validation/0 test/0; do curl -sL -o "$(echo $s | tr / _).parquet" "$B/$s.parquet"; done
cd ../..
python scripts/paso_06_preparar_imagenes.py
python scripts/paso_06b_documentos_mexicanos.py   # usa las fuentes Purisa y Z003 (Linux)
python scripts/paso_07_entrenar_cnn.py            # ~25 min en CPU; el modelo elegido ya viene en modelos/
python scripts/paso_08_evaluar_cnn.py
# Integración (instrucción 9): conversación texto + imagen en una sola ejecución
python scripts/paso_09_demo_integracion.py
# App web local (chat + foto): http://localhost:8501
streamlit run app/orientabot_app.py
```

Los modelos de ResNet50 no se suben (94 MB cada uno); se regeneran con `paso_07`.

---

## Mapa del código

## 📂 Carpetas

| Carpeta | Qué tiene |
|---|---|
| `orientabot/` | **El código.** Se importa. Aquí navegas con Ctrl+clic |
| `scripts/` | **Lo que se corre.** Uno por instrucción |
| `datos/` | Entrada: CSV y TXT |
| `resultados/` | Salida: reportes, imágenes, tablas |
| `modelos/` | Modelos entrenados |

---

## 🧭 Orden para leer el código

**Texto** (`orientabot/texto/`), en el orden en que se aplica:

| # | Archivo | Qué hace |
|---|---|---|
| 1 | `tecnica_01_tokenizacion.py` | Parte la frase en palabras |
| 2 | `tecnica_02_normalizacion.py` | Minúsculas, sin acentos, **glosario** |
| 3 | `tecnica_03_stopwords.py` | Quita palabras vacías |
| 4 | `tecnica_04_reduccion.py` | Stemming o lematización |
| 5 | `pipeline.py` | **Une las 4** → `preprocesar(texto)` |
| 6 | `representacion.py` | Texto → números (BoW / TF-IDF) |
| 7 | `clasificador.py` | Números → intención (NB / SVM + umbral) |

Apoyo:
- `glosario.py` → lee `datos/spanglish.txt`
- `utilidades.py` → `quitar_acentos()`

**Datos** (`orientabot/datasets/`):

| Archivo | Qué hace |
|---|---|
| `frases_intenciones.py` | Las 440 frases escritas (solo datos) |
| `intenciones.py` | Arma el train y revisa **fuga** |
| `estudiantes.py` | Copia del Avance 1: los **dedazos** |
| `cargar.py` | Lee los CSV |
| `documentos_mx.py` | Genera documentos mexicanos sintéticos |

**Visión** (`orientabot/vision/`):

| Archivo | Qué hace |
|---|---|
| `clases.py` | Las 5 clases y los mensajes del bot |
| `transformaciones.py` | Padding, tamaño, aumento, normalizar |
| `datos.py` | Carga las imágenes en memoria |
| `modelos.py` | EfficientNet-B0 / ResNet50 y qué se congela |
| `entrenamiento.py` | Ciclo de entrenamiento |
| `prediccion.py` | Clasifica **una** imagen |

**Bot** (`orientabot/bot/`):

| Archivo | Qué hace |
|---|---|
| `gestor_avance1.py` | El chatbot del Avance 1 (árboles, memoria) con el motor intercambiable |
| `asistente.py` | **OrientaBotMultimodal:** SVM + CNN + interpretación |
| `contexto.py` | Memoria entre mensajes: seguimiento, ramas recordadas, duda |
| `registro.py` | Log `.jsonl` de cada conversación con las decisiones y el feedback |

**Configuración:** `orientabot/config.py` → rutas de las carpetas.

---

## ▶️ Scripts (correr desde `codigo/`)

| Instrucción | Script | Qué produce |
|---|---|---|
| 2 | `scripts/paso_02_generar_dataset.py` | `datos/intenciones_train.csv`, `datos/test_spanglish.csv` |
| 3 | `scripts/paso_03_preprocesamiento.py` | Ejemplos de las 4 técnicas (en pantalla) |
| 4 | `scripts/paso_04_representacion.py` | Prueba del dedazo (en pantalla) |
| 5a | `scripts/paso_05a_ablacion.py` | `resultados/resultados_ablacion.csv` (~30 s) |
| 5b | `scripts/paso_05b_evaluar.py` | Reporte, matriz de confusión y modelo |
| 6 | `scripts/paso_06_preparar_imagenes.py` | `datos/imagenes/` (3,000 PNG, ~1 min) |
| 6b | `scripts/paso_06b_documentos_mexicanos.py` | `datos/imagenes_mx/` (200 PNG) |
| 7 | `scripts/paso_07_entrenar_cnn.py` | 4 CNN en `modelos/` (~25 min en total) |
| 8 | `scripts/paso_08_evaluar_cnn.py` | Las 5 evidencias, matrices de confusión |
| 9 | `scripts/paso_09_demo_integracion.py` | **Conversación texto + imagen** |
| App | `streamlit run app/orientabot_app.py` | **Chat web local** en http://localhost:8501 |
| Logs | `scripts/revisar_logs.py` | Resume `logs/conversaciones/` en `logs/revision.md` |

⚠️ La app se recarga sola si cambia `app/orientabot_app.py`, pero **no** si cambian los módulos de `orientabot/`: en ese caso hay que **reiniciar** Streamlit (Ctrl+C y volver a correrlo).


---

## 💻 Abrirlo en IntelliJ / PyCharm

1. **File → Open** → la carpeta `avance-2-orientabot/`.
2. **Intérprete:** un entorno con `requirements.txt` instalado.
3. Clic derecho en `avance-2-orientabot/` → **Mark Directory as → Sources Root**.
4. Ya funciona:
   - **Ctrl+clic** en una función → te lleva a ella.
   - **Ctrl+B** → ir a la definición.
   - **Alt+F7** → dónde se usa.
   - Clic derecho en un script → **Run**.

---

## 🔗 Cómo se conectan

```
scripts/paso_05b_evaluar.py
   └─ texto/clasificador.py       crear_modelo()
        ├─ texto/pipeline.py      preprocesar()
        │    ├─ tecnica_01_tokenizacion.py
        │    ├─ tecnica_02_normalizacion.py ── glosario.py ── datos/spanglish.txt
        │    ├─ tecnica_03_stopwords.py
        │    └─ tecnica_04_reduccion.py
        └─ texto/representacion.py
```
