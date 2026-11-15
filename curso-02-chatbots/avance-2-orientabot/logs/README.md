# Logs de conversaciones de OrientaBot

Cada conversación de la app (`app/orientabot_app.py`) se guarda aquí, con **cada pregunta**,
**cada decisión del bot** y el **feedback** del usuario (👍/👎 + comentario).

**Para qué sirven:** revisar con Claude qué respondió el bot, por qué, y qué mejorar.

## 🗂️ Carpetas

| Carpeta | Qué tiene |
|---|---|
| `conversaciones/` | Un archivo `.jsonl` por conversación: `AAAA-MM-DD_HHMM_<id>.jsonl` |
| `imagenes/` | **Miniatura** de 128 px de cada imagen enviada (ilegible, por privacidad) |
| `revision.md` | Reporte generado por `scripts/revisar_logs.py` |

## ▶️ Cómo pedirle a Claude que revise

1. Usa la app y marca 👎 (con comentario) lo que esté mal.
2. Corre desde `codigo/`:
   ```bash
   ../../../.venv/bin/python scripts/revisar_logs.py
   ```
3. Dile a Claude: **"revisa `logs/revision.md` y propón mejoras"**.

## 📄 Formato: JSON Lines

Una línea = un evento. Campos comunes: `hora`, `conversacion` (id), `evento`.

| `evento` | Cuándo |
|---|---|
| `inicio` | Empieza una conversación. `modelos` = fecha de los modelos usados |
| `turno` | El usuario escribe (y/o adjunta) y el bot responde |
| `feedback` | 👍/👎 sobre un turno: `turno`, `calificacion` (`bien`/`mal`), `comentario` |
| `reset` | El usuario reinicia. `turnos` = cuántos hubo |
| `error` | Algo falló: `donde`, `mensaje` |

### Campos de un `turno`

| Campo | Significado |
|---|---|
| `turno` | Número de turno dentro de la conversación (1, 2, 3…) |
| `usuario.texto` | Lo que escribió el usuario |
| `usuario.imagen` | Ruta de la miniatura de la imagen (o `null`) |
| `usuario.imagen_origen` | `subida: nombre.png` o `ejemplo: mx_….png` |
| `decision_texto.intencion_modelo` | Lo que dijo el **SVM** (ya con su umbral de 0.20) |
| `decision_texto.confianza` | Probabilidad de la intención más probable (0 a 1) |
| `decision_texto.top3` | Las 3 intenciones más probables: **entre qué dudó** |
| `decision_texto.modo_contexto` | `nuevo` · `seguimiento` (usó el tema anterior) · `retoma` (volvió a una rama recordada) · `duda` (confianza < 0.50 sin contexto → fallback) |
| `decision_texto.intencion_final` | La intención que **usó** el bot (puede diferir de la del modelo por el contexto) |
| `decision_texto.nodo_arbol` | Rama del árbol del Avance 1 donde quedó (o `null`) |
| `decision_imagen.documento` | Lo que dijo la **CNN**: carta, comprobante, formulario, manuscrito, otro |
| `decision_imagen.confianza` | Probabilidad del documento (< 0.50 → el bot pide otra foto) |
| `decision_imagen.probabilidades` | Las 5 probabilidades |
| `decision_imagen.interpretacion` | Cómo relacionó el documento con el trámite (✓ coincide · ⚠️ no coincide…) |
| `contexto_antes` / `contexto_despues` | Memoria del bot: `tema`, `nodo`, `contexto`, `ramas` recordadas |
| `respuesta` | Lo que contestó el bot |
| `segundos` | Tiempo de respuesta |

## 🔎 Qué buscar al revisar

- **`intencion_modelo` ≠ `intencion_final`**: el contexto corrigió (o estropeó) al modelo.
- **Confianza < 0.50**: el modelo dudó; el `top3` dice entre qué.
- **`modo_contexto = duda`**: el bot no entendió y respondió con el fallback.
- **👎 con comentario**: lo que el usuario esperaba. Es la señal más valiosa.
- **Imagen con confianza < 0.50** o interpretación ⚠️.
