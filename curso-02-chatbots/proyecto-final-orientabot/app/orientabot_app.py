"""OrientaBot · interfaz web (Proyecto Final). Streamlit NO carga modelos: le pregunta a la API.

  usuario ⇄ esta app ⇄ API Flask ⇄ agente ⇄ chatbot y visión

Correr desde codigo/:
    ../../../.venv/bin/streamlit run app/orientabot_app.py
Si la API no está prendida, la app la prende (ver arranque.py).

Privacidad: por defecto NO se guarda nada de la conversación. Con GUARDAR_LOGS=1
(solo en tu máquina) se escriben logs/conversaciones/*.jsonl, como en el Avance 2.
"""
import json
import os
import sys
import time
import uuid
from io import BytesIO
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))   # para encontrar orientabot/

import streamlit as st
from PIL import Image, ImageOps

import cliente_api
from api import memoria
from arranque import asegurar_api
from orientabot.bot.registro import Registro
from orientabot.config import DATOS
from orientabot.vision.clases import CLASES

GUARDAR = os.environ.get('GUARDAR_LOGS') == '1'
RECURSOS = Path(__file__).parent / 'recursos'
# Avatar del usuario: su foto si existe app/recursos/usuario.jpg; si no, un emoji.
AVATAR_USUARIO = str(RECURSOS / 'usuario.jpg') if (RECURSOS / 'usuario.jpg').exists() else '🧑‍🎓'
# Colores inspirados en Tecmilenio (los mismos de .streamlit/config.toml)
AZUL, VERDE, CELESTE = '#2C425D', '#C4D53C', '#24A2DC'

st.set_page_config(page_title='OrientaBot', page_icon=str(RECURSOS / 'orientabot.svg'), layout='centered')

# Logo: si existe app/recursos/logo.png (puesto por el usuario), se usa; si no, el ícono propio.
logo_usuario = RECURSOS / 'logo.png'
st.logo(str(logo_usuario if logo_usuario.exists() else RECURSOS / 'orientabot.svg'),
        icon_image=str(RECURSOS / 'orientabot.svg'))

# Cosmética: encabezado con degradado, burbujas del chat y botones.
st.markdown(f'''
<style>
  .banner {{ background: linear-gradient(110deg, {AZUL} 0%, {AZUL} 55%, {CELESTE} 100%);
            color: white; padding: 18px 22px; border-radius: 14px; margin-bottom: 6px;
            border-bottom: 5px solid {VERDE}; }}
  .banner h1 {{ color: white; margin: 0; font-size: 2.0rem; }}
  .banner p  {{ color: #dfe8f1; margin: 4px 0 0; font-size: 0.95rem; }}
  [data-testid="stChatMessage"]:has([data-testid="stChatMessageAvatarUser"]),
  [data-testid="stChatMessage"]:has(img[alt="user avatar"]) {{
            background: #F4F8E3; border-left: 4px solid {VERDE}; }}
  [data-testid="stChatMessage"]:has([data-testid="stChatMessageAvatarAssistant"]) {{
            background: #EEF3F8; border-left: 4px solid {AZUL}; }}
  [data-testid="stSidebar"] .stButton button {{ border: 1px solid {AZUL}33; text-align: left; }}
  [data-testid="stSidebar"] .stButton button:hover {{ border-color: {VERDE}; color: {AZUL}; }}
  .aviso {{ font-size: 0.75rem; color: #6b7a8a; }}
</style>''', unsafe_allow_html=True)


# =====================================================================
# Estado de la sesión: st.session_state sobrevive entre clics (Streamlit
# vuelve a correr TODO el script en cada interacción).
# =====================================================================
def nueva_conversacion():
    """Sesión nueva = el agente empieza con la memoria vacía."""
    st.session_state.sesion = uuid.uuid4().hex       # nadie puede adivinarla
    st.session_state.historial = []                  # lo que se dibuja en el chat
    st.session_state.registro = Registro() if GUARDAR else None
    st.session_state.feedback_hecho = set()


if 'sesion' not in st.session_state:
    nueva_conversacion()


def reiniciar():
    try:
        cliente_api.olvidar(st.session_state.sesion)
    except cliente_api.ErrorAPI:
        pass                                         # si no contesta, la sesión vence sola
    nueva_conversacion()


def procesar(texto, archivo=None, imagen=None, origen=None):
    """Un turno: le pregunta a la API y agrega la respuesta al historial."""
    st.session_state.historial.append({'rol': 'user', 'texto': texto or '*(solo imagen)*',
                                       'imagen': imagen})
    inicio = time.time()
    try:
        r = cliente_api.preguntar(st.session_state.sesion, texto, archivo)
    except cliente_api.ErrorAPI as error:            # mensaje claro, nunca un traceback
        st.session_state.historial.append({'rol': 'assistant', 'texto': f'⚠️ {error}'})
        return
    r['ms_total'] = round((time.time() - inicio) * 1000)
    mensaje = {'rol': 'assistant', 'texto': r['respuesta'], 'detalle': r}
    if st.session_state.registro:
        mensaje['turno'] = st.session_state.registro.registrar_turno(
            texto, r, None, None, imagen=imagen, imagen_origen=origen, segundos=r['ms_total'] / 1000)
    st.session_state.historial.append(mensaje)


def abrir(nombre, datos):
    """Bytes → (archivo para la API, miniatura para el chat). Si no se puede abrir, sin miniatura."""
    try:
        imagen = ImageOps.exif_transpose(Image.open(BytesIO(datos)))
        imagen.thumbnail((800, 800))
    except Exception:
        imagen = None                                # la API dirá con claridad qué pasó
    return (nombre, datos), imagen


# Conversación de demostración: texto, seguimiento, sinónimo, imagen que coincide y que no.
MX = DATOS / 'imagenes_mx'
DEMO = [('Quiero enviar documentos', None),
        ('Ocupo info de becas porfa', None),
        ('La que tengo', None),
        ('¿y el promedio?', None),
        ('Ya llené la solicitud de beca', MX / 'formulario/mx_04_formulario_escaneo.png'),
        ('Necesito entregar mi constancia de estudios', MX / 'formulario/mx_05_formulario_inscripcion_escaneo.png'),
        ('Va mi constancia', MX / 'carta/mx_06_carta_escaneo.png')]


def correr_demo():
    reiniciar()
    for texto, ruta in DEMO:
        archivo, imagen = abrir(ruta.name, ruta.read_bytes()) if ruta else (None, None)
        procesar(texto, archivo, imagen, f'demo: {ruta.name}' if ruta else None)


@st.cache_resource(show_spinner=False)         # una vez por servidor, no por usuario
def precargar():
    if not asegurar_api():
        raise RuntimeError('API no disponible')    # cache_resource no guarda errores: se reintenta
    return True


# =====================================================================
# Barra lateral: qué hace el bot, ejemplos y opciones
# =====================================================================
with st.sidebar:
    st.header('🎓 OrientaBot')
    st.write('Asistente de **trámites escolares**. Escribe tu duda y, si quieres, '
             '**adjunta la foto** de un documento con el clip 📎.')
    st.markdown('**Temas:** inscripción, horarios, becas, constancias, Control Escolar, biblioteca.')
    st.markdown('**Documentos:** ' + ', '.join(CLASES) + '.')

    st.subheader('Probar con un ejemplo')
    st.caption('Clic para enviar la frase:')
    for frase in ['Ocupo info de becas porfa', '¿Dónde checo mi horario?',
                  'Necesito una constancia de estudios', 'Ya pagué la reinscripción']:
        if st.button(frase, key=f'ej_{frase}', use_container_width=True):
            st.session_state.pendiente = frase
    st.button('▶️ Conversación de demostración', on_click=correr_demo, use_container_width=True,
              help='Corre 7 turnos: texto, seguimiento, sinónimo e imágenes')

    adjunto = None
    carpeta_mx = DATOS / 'imagenes_mx'
    if carpeta_mx.exists():
        st.caption('Documentos de prueba (test mexicano sintético):')
        ejemplos = {f'{c} · {r.stem[3:]}': r          # mx_03_carta_foto → '03_carta_foto'
                    for c in CLASES for r in sorted((carpeta_mx / c).glob('*.png'))[:3]}
        eleccion = st.selectbox('Adjuntar un ejemplo', ['(ninguno)'] + list(ejemplos))
        adjunto = ejemplos.get(eleccion)
        if adjunto:
            st.image(str(adjunto), caption='Se enviará con tus próximos mensajes')

    mostrar_detalle = st.toggle('Mostrar cómo decide el bot', value=True)
    st.button('🔄 Nueva conversación', on_click=reiniciar, key='reset_lateral')
    st.caption('🔒 No guardamos tus mensajes ni tus imágenes. 👍/👎 es anónimo.' if not GUARDAR else
               '📝 Modo de prueba: esta conversación se guarda en logs/.')
    st.markdown('<p class="aviso">Proyecto académico de la Maestría en IA (MBIA2602). '
                'No es un servicio oficial de Tecmilenio: las respuestas son orientativas.</p>',
                unsafe_allow_html=True)

# =====================================================================
# Encabezado con botón de reset
# =====================================================================
col_titulo, col_reset = st.columns([6, 1], vertical_alignment='center')
with col_titulo:
    st.markdown('<div class="banner"><h1>🎓 OrientaBot</h1>'
                '<p>Tu asistente de trámites escolares · texto y documentos</p></div>',
                unsafe_allow_html=True)
with col_reset:
    st.button('🔄 Reset', on_click=reiniciar, help='Empieza una conversación nueva (memoria vacía)',
              key='reset_arriba')
st.caption('Proyecto Final · agente híbrido + NLP (SVM) + visión (EfficientNet-B0)')

with st.spinner('Cargando modelos…'):
    try:
        precargar()
    except RuntimeError:
        st.error('El servicio de OrientaBot no está disponible. Intenta de nuevo en un momento.')
        st.button('Reintentar')
        st.stop()                                  # no dibuja el chat: no serviría

def tablero():
    """Monitoreo básico: se piden los contadores a la API cada vez que se dibuja."""
    try:
        m = cliente_api.metricas()
    except cliente_api.ErrorAPI as error:
        st.warning(str(error))
        return
    a, b = st.columns(2)
    a.metric('Peticiones', m['peticiones'])
    b.metric('Fallidas', m['fallidas'])
    a.metric('👍', m['bien'])
    b.metric('👎', m['mal'])
    agente = m['rutas'].get('/agente', {})
    if agente.get('p50_ms') is not None:
        a.metric('p50 agente', f'{agente["p50_ms"]:.0f} ms')
        b.metric('p95 agente', f'{agente["p95_ms"]:.0f} ms')
    if m['confianza_texto'] is not None:
        a.metric('Confianza texto', f'{m["confianza_texto"]:.0%}')
    if m['confianza_imagen'] is not None:
        b.metric('Confianza imagen', f'{m["confianza_imagen"]:.0%}')
    # RAM: la de la API viene de /metricas; la de Streamlit la mide este mismo proceso.
    api, app, caja = m.get('memoria_api'), memoria.proceso(), m.get('memoria_contenedor')
    if api and app:
        a.metric('RAM API', f'{api["mb"]} MB', help=f'Pico: {api["pico_mb"]} MB')
        b.metric('RAM Streamlit', f'{app["mb"]} MB', help=f'Pico: {app["pico_mb"]} MB')
    if caja:
        st.caption(f'Contenedor: {caja["mb"]} MB de {caja["limite_mb"]} MB'
                   + (f' · pico {caja["pico_mb"]} MB' if caja['pico_mb'] else ''))
    if m['intenciones']:
        st.caption('Intenciones')
        st.bar_chart(m['intenciones'], horizontal=True, height=200)
    if m['errores']:
        st.caption('Errores')
        st.dataframe(m['errores'])
    st.caption(f'Desde que prendió la API ({m["segundos_activo"] // 60} min). '
               'Solo contadores: ningún texto ni imagen.')


with st.sidebar:
    if st.toggle('📊 Monitoreo'):
        tablero()


def dibujar_detalle(r):
    """Las decisiones: contexto, texto → intención, imagen → documento, interpretación."""
    with st.expander('¿Cómo lo decidí?'):
        capa = {'reactiva': '⚡ reactiva (regla, sin modelos)',
                'deliberativa': '🧠 deliberativa (planear → ejecutar → reflexionar)'}[r['capa']]
        st.markdown(f'**Agente:** capa {capa}')
        if r['plan']:
            st.markdown('**Plan:** ' + ' → '.join(r['plan']))
        st.caption(f'{r["ms"]:.0f} ms en el agente · {r["ms_total"]} ms en total')
        if r['fallas']:
            st.warning('Falló: ' + ', '.join(r['fallas']))
        modo = {'nuevo': '🆕 tema nuevo', 'arbol': '🌳 sigo en el mismo trámite', 'seguimiento': '🔗 seguimiento del tema anterior',
                'retoma': '↩️ retomé donde nos quedamos', 'duda': '❓ no estuve seguro'}.get(r.get('modo'))
        if modo:
            st.markdown(f'**Contexto:** {modo}')
        if r.get('intencion'):
            # La confianza es del SVM. Si el contexto o la duda cambiaron la intención,
            # se muestran las dos: el porcentaje nunca debe quedar junto a otra intención.
            svm = r.get('intencion_modelo') or r['intencion']
            if svm == r['intencion']:
                texto = f'**1. Texto** → intención **{svm}** (confianza {r["confianza"]:.0%})'
            else:
                texto = (f'**1. Texto** → el SVM dijo **{svm}** (confianza {r["confianza"]:.0%}) '
                         f'→ intención final **{r["intencion"]}**')
            st.markdown(texto + (f' · rama del árbol: `{r["nodo"]}`' if r.get('nodo') else ''))
            if r.get('top3'):
                st.caption('Top 3 del modelo: ' + ' · '.join(f'{k} {v:.0%}' for k, v in
                                                                sorted(r['top3'].items(), key=lambda x: -x[1])))
        if r.get('documento'):
            st.markdown(f'**2. Imagen** → **{r["documento"]}** (confianza {r["confianza_imagen"]:.0%})')
            st.bar_chart(r['probas_imagen'], horizontal=True, height=180)
            if r.get('interpretacion'):
                st.markdown(f'**3. Interpretación** → {r["interpretacion"]}')
        if st.toggle('Ver los mensajes entre componentes', key=f'traza_{r["peticion"]}'):
            st.dataframe([{'fase': p['fase'], 'de': p['de'], 'para': p['para'],
                           'datos': json.dumps(p['datos'], ensure_ascii=False), 'ms': p.get('ms')}
                          for p in r['traza']], hide_index=True)


def pedir_feedback(m):
    """👍/👎 por respuesta. Es anónimo: la API solo suma 1 al contador de esa intención."""
    peticion = m['detalle']['peticion']
    calificacion = st.feedback('thumbs', key=f'fb_{peticion}')
    if calificacion is not None and peticion not in st.session_state.feedback_hecho:
        valor = 'bien' if calificacion == 1 else 'mal'       # thumbs: 1 = 👍, 0 = 👎
        comentario = ''
        if GUARDAR and valor == 'mal':                       # el texto libre, solo en modo de prueba
            comentario = st.text_input('¿Qué esperabas que respondiera? (Enter para guardar)',
                                       key=f'com_{peticion}')
            if not comentario:
                return
        try:
            cliente_api.calificar(peticion, valor)
            if m.get('turno'):
                st.session_state.registro.registrar_feedback(m['turno'], valor, comentario)
            st.toast('Gracias por calificar.')
        except cliente_api.ErrorAPI as error:
            st.toast(f'⚠️ {error}')
        st.session_state.feedback_hecho.add(peticion)        # un solo intento por respuesta


# Volver a dibujar la conversación completa
for m in st.session_state.historial:
    with st.chat_message(m['rol'], avatar=AVATAR_USUARIO if m['rol'] == 'user' else str(RECURSOS / 'orientabot.svg')):
        if m.get('imagen') is not None:
            st.image(m['imagen'], width=180)
        st.markdown(m['texto'])
        if m.get('detalle') and mostrar_detalle:
            dibujar_detalle(m['detalle'])
        if m.get('detalle'):                         # los avisos de error no se califican
            pedir_feedback(m)

# Entrada: texto + (opcional) foto adjunta con el clip, o una frase de ejemplo
entrada = st.chat_input('Escribe tu consulta…', accept_file=True,
                        file_type=['png', 'jpg', 'jpeg', 'webp'])
pendiente = st.session_state.pop('pendiente', None)
if entrada or pendiente:
    texto = (entrada.text or '') if entrada else pendiente
    archivo, imagen, origen = None, None, None
    if entrada and entrada.files:                          # foto subida por el usuario
        subido = entrada.files[0]
        (archivo, imagen), origen = abrir(subido.name, subido.getvalue()), 'subida'
    elif adjunto:                                          # ejemplo elegido en la barra
        (archivo, imagen), origen = abrir(adjunto.name, adjunto.read_bytes()), f'ejemplo: {adjunto.name}'

    if not texto.strip() and archivo is None:
        st.warning('Escribe una consulta o adjunta una foto.')
    else:
        procesar(texto, archivo, imagen, origen)
        st.rerun()
