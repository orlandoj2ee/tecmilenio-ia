"""OrientaBot · app web local con Streamlit (chat + subir foto de un documento).

Correr desde codigo/:
    ../../../.venv/bin/streamlit run app/orientabot_app.py
Se abre en el navegador: http://localhost:8501

Usa las mismas piezas del Avance 2: OrientaBotMultimodal (SVM + CNN + contexto + gestor
del Avance 1). Cada conversación se guarda en logs/conversaciones/*.jsonl con las
decisiones del bot y el 👍/👎 del usuario (ver logs/README.md).
"""
import sys
import time
from io import BytesIO
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))   # para encontrar orientabot/

import streamlit as st
from PIL import Image, ImageOps

from orientabot.bot.asistente import OrientaBotMultimodal
from orientabot.bot.registro import Registro, estado_del_bot
from orientabot.config import DATOS
from orientabot.vision.clases import CLASES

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
    """Bot con memoria vacía + archivo de log nuevo."""
    st.session_state.bot = OrientaBotMultimodal()
    st.session_state.historial = []           # lo que se dibuja en el chat
    st.session_state.registro = Registro()    # un .jsonl por conversación
    st.session_state.feedback_hecho = set()   # turnos que ya tienen 👍/👎 registrado


if 'bot' not in st.session_state:
    nueva_conversacion()


def reiniciar():
    st.session_state.registro.registrar('reset', turnos=st.session_state.registro.turno)
    nueva_conversacion()


def procesar(texto, imagen=None, origen=None):
    """Un turno: el bot responde, se registra en el log y se agrega al historial."""
    st.session_state.historial.append({'rol': 'user', 'texto': texto or '*(solo imagen)*',
                                       'imagen': imagen})
    bot = st.session_state.bot
    antes = estado_del_bot(bot)
    inicio = time.time()
    try:
        r = bot.responder(texto, imagen=imagen)
        turno = st.session_state.registro.registrar_turno(
            texto, r, antes, estado_del_bot(bot), imagen=imagen, imagen_origen=origen,
            segundos=time.time() - inicio)
        st.session_state.historial.append({'rol': 'assistant', 'texto': r['respuesta'] or 'Recibí la imagen.',
                                           'detalle': r, 'turno': turno})
    except Exception as error:                     # el Final pide avisar si algo falla
        st.session_state.registro.registrar('error', donde='responder', texto=texto, mensaje=str(error))
        st.session_state.historial.append(
            {'rol': 'assistant', 'texto': f'⚠️ Ocurrió un error al procesar tu mensaje: `{error}`'})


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
        imagen = Image.open(ruta) if ruta and ruta.exists() else None
        procesar(texto, imagen, f'demo: {ruta.name}' if imagen else None)


@st.cache_resource                            # carga los modelos UNA vez
def precargar():
    """Primera respuesta lenta → la hacemos aquí para que el chat responda rápido."""
    OrientaBotMultimodal().responder('hola')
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
    st.caption(f'Log: `{st.session_state.registro.archivo.name}`')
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
st.caption('Avance 2 · NLP (SVM) + visión (EfficientNet-B0) · corre en tu computadora')

with st.spinner('Cargando modelos…'):
    precargar()


def dibujar_detalle(r):
    """Las decisiones: contexto, texto → intención, imagen → documento, interpretación."""
    with st.expander('¿Cómo lo decidí?'):
        modo = {'nuevo': '🆕 tema nuevo', 'seguimiento': '🔗 seguimiento del tema anterior',
                'retoma': '↩️ retomé donde nos quedamos', 'duda': '❓ no estuve seguro'}.get(r.get('modo'))
        if modo:
            st.markdown(f'**Contexto:** {modo}')
        if r.get('intencion'):
            st.markdown(f'**1. Texto** → intención **{r["intencion"]}** '
                        f'(confianza {r["confianza"]:.0%})'
                        + (f' · rama del árbol: `{r["nodo"]}`' if r.get('nodo') else ''))
            if r.get('top3'):
                st.caption('Top 3 del modelo: ' + ' · '.join(f'{k} {v:.0%}' for k, v in r['top3'].items()))
        if r.get('documento'):
            st.markdown(f'**2. Imagen** → **{r["documento"]}** (confianza {r["confianza_imagen"]:.0%})')
            st.bar_chart(r['probas_imagen'], horizontal=True, height=180)
            st.markdown(f'**3. Interpretación** → {r["interpretacion"]}')


def pedir_feedback(m):
    """👍/👎 + comentario opcional. Se guarda UNA vez por turno en el log."""
    turno = m['turno']
    calificacion = st.feedback('thumbs', key=f'fb_{st.session_state.registro.id}_{turno}')
    if calificacion is not None and turno not in st.session_state.feedback_hecho:
        valor = 'bien' if calificacion == 1 else 'mal'
        comentario = ''
        if valor == 'mal':
            comentario = st.text_input('¿Qué esperabas que respondiera? (opcional, Enter para guardar)',
                                       key=f'com_{st.session_state.registro.id}_{turno}')
            if not comentario:
                return                                 # esperamos el comentario (o que lo deje vacío)
        st.session_state.registro.registrar_feedback(turno, valor, comentario)
        st.session_state.feedback_hecho.add(turno)
        st.toast('Gracias, quedó guardado en el log.')


# Volver a dibujar la conversación completa
for m in st.session_state.historial:
    with st.chat_message(m['rol'], avatar=AVATAR_USUARIO if m['rol'] == 'user' else str(RECURSOS / 'orientabot.svg')):
        if m.get('imagen') is not None:
            st.image(m['imagen'], width=180)
        st.markdown(m['texto'])
        if m.get('detalle') and mostrar_detalle:
            dibujar_detalle(m['detalle'])
        if m['rol'] == 'assistant' and m.get('turno'):
            pedir_feedback(m)

# Entrada: texto + (opcional) foto adjunta con el clip, o una frase de ejemplo
entrada = st.chat_input('Escribe tu consulta…', accept_file=True,
                        file_type=['png', 'jpg', 'jpeg', 'webp'])
pendiente = st.session_state.pop('pendiente', None)
if entrada or pendiente:
    texto = (entrada.text or '') if entrada else pendiente
    imagen, origen = None, None
    try:
        if entrada and entrada.files:                      # foto subida por el usuario
            archivo = entrada.files[0]
            imagen = Image.open(BytesIO(archivo.getvalue()))
            imagen.load()                                  # falla aquí si no es una imagen válida
            imagen = ImageOps.exif_transpose(imagen)       # foto de celular: enderezarla
            origen = f'subida: {archivo.name}'
        elif adjunto:                                      # ejemplo elegido en la barra
            imagen = Image.open(adjunto)
            origen = f'ejemplo: {adjunto.name}'
    except Exception as error:
        st.error('No pude abrir la imagen. Sube un archivo PNG o JPG válido.')
        st.session_state.registro.registrar('error', donde='abrir_imagen', mensaje=str(error))
        imagen = None

    if not texto.strip() and imagen is None:
        st.warning('Escribe una consulta o adjunta una foto.')
    else:
        procesar(texto, imagen, origen)
        st.rerun()
