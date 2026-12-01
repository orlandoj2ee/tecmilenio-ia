"""Documentos escolares mexicanos SINTÉTICOS para un segundo test visual.

Idea: igual que el test de spanglish. El modelo aprende con RVL-CDIP (documentos
en inglés de los 90) y aquí medimos qué pasa con documentos de otro estilo.

- Escuela ficticia («Universidad del Valle Norte»), nombres y montos inventados.
- No son copias de documentos oficiales (INE, acta): son documentos escolares simples.
- Se «escanean»: giro leve, desenfoque y ruido, para que no se vean perfectos.

Una función por clase; cada una dibuja en una hoja de 770 × 1000 px (proporción carta).
"""
import random

import numpy as np
from PIL import Image, ImageDraw, ImageFilter, ImageFont

ANCHO, ALTO = 770, 1000
ESCUELA = 'UNIVERSIDAD DEL VALLE NORTE'

FUENTES = {
    'normal': '/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf',
    'negrita': '/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf',
    'serif': '/usr/share/fonts/truetype/dejavu/DejaVuSerif.ttf',
    'maquina': '/usr/share/fonts/truetype/freefont/FreeMono.ttf',
    'mano': '/usr/share/fonts/truetype/tlwg/Purisa-Bold.ttf',
    'mano2': '/usr/share/fonts/opentype/urw-base35/Z003-MediumItalic.otf',
}
NOMBRES = ['Mariana López Treviño', 'Jorge Garza Salinas', 'Camila Rodríguez Peña',
           'Luis Fernando Cantú', 'Andrea Villarreal Ríos', 'Kevin Martínez Soto']
CARRERAS = ['Ingeniería en Sistemas', 'Administración de Empresas', 'Psicología',
            'Mercadotecnia', 'Ingeniería Industrial']
MESES = ['enero', 'febrero', 'marzo', 'agosto', 'septiembre', 'octubre', 'noviembre']


def _f(tipo, tam):
    return ImageFont.truetype(FUENTES[tipo], tam)


def _hoja():
    img = Image.new('L', (ANCHO, ALTO), 255)
    return img, ImageDraw.Draw(img)


def _encabezado(d, rng):
    d.text((60, 50), ESCUELA, font=_f('negrita', 22), fill=0)
    d.text((60, 80), 'Dirección de Servicios Escolares', font=_f('normal', 14), fill=60)
    d.line((60, 105, ANCHO - 60, 105), fill=0, width=2)


def _parrafo(d, texto, x, y, fuente, ancho_max, alto_linea):
    """Escribe un párrafo partiendo las líneas para que no se salgan de la hoja."""
    linea = ''
    for palabra in texto.split():
        prueba = f'{linea} {palabra}'.strip()
        if d.textlength(prueba, font=fuente) > ancho_max:
            d.text((x, y), linea, font=fuente, fill=0)
            y, linea = y + alto_linea, palabra
        else:
            linea = prueba
    d.text((x, y), linea, font=fuente, fill=0)
    return y + alto_linea


# =====================================================================
# Una función por clase
# =====================================================================

def carta(rng):
    """Constancia de estudios: encabezado, fecha, párrafos y firma."""
    img, d = _hoja()
    _encabezado(d, rng)
    fuente = _f(rng.choice(['serif', 'maquina']), 17)
    d.text((ANCHO - 330, 140), f'Monterrey, N.L., {rng.randint(1, 28)} de {rng.choice(MESES)} de 2026',
           font=fuente, fill=0)
    d.text((60, 210), 'A QUIEN CORRESPONDA:', font=_f('negrita', 17), fill=0)
    texto = (f'Por medio de la presente se hace constar que {rng.choice(NOMBRES)}, con matrícula '
             f'{rng.randint(1000000, 9999999)}, es alumno(a) regular de la carrera de '
             f'{rng.choice(CARRERAS)}, inscrito(a) en el {rng.randint(1, 9)}.º semestre del periodo '
             f'agosto-diciembre 2026, con un promedio general de {rng.uniform(8, 10):.1f}.')
    y = _parrafo(d, texto, 60, 270, fuente, ANCHO - 120, 30)
    y = _parrafo(d, 'Se extiende la presente a petición del interesado para los fines que a él '
                    'convengan.', 60, y + 25, fuente, ANCHO - 120, 30)
    d.text((60, y + 120), 'ATENTAMENTE', font=_f('negrita', 16), fill=0)
    d.line((60, y + 220, 340, y + 220), fill=0, width=1)
    d.text((60, y + 230), 'Lic. Coordinación Escolar', font=fuente, fill=0)
    d.ellipse((450, y + 130, 600, y + 280), outline=90, width=3)      # sello
    d.text((478, y + 195), 'SELLO', font=_f('negrita', 18), fill=90)
    return img


def formulario(rng):
    """Solicitud de beca: casillas con etiqueta, opciones para marcar y una tabla."""
    img, d = _hoja()
    _encabezado(d, rng)
    d.text((60, 125), 'SOLICITUD DE BECA ACADÉMICA', font=_f('negrita', 20), fill=0)
    y = 180
    for etiqueta in ['Nombre completo', 'Matrícula', 'Carrera', 'Semestre', 'Correo institucional',
                     'Teléfono']:
        d.text((60, y), etiqueta + ':', font=_f('normal', 14), fill=0)
        d.rectangle((250, y - 5, ANCHO - 60, y + 22), outline=0, width=1)
        if rng.random() < 0.6:                                   # algunos campos ya llenos a mano
            d.text((260, y - 6), rng.choice(NOMBRES), font=_f('mano', 15), fill=40)
        y += 45
    d.text((60, y + 10), 'Tipo de beca:', font=_f('negrita', 14), fill=0)
    for i, op in enumerate(['Académica', 'Deportiva', 'Socioeconómica', 'Cultural']):
        x = 60 + i * 170
        d.rectangle((x, y + 45, x + 16, y + 61), outline=0, width=2)
        d.text((x + 24, y + 44), op, font=_f('normal', 14), fill=0)
    marcada = 60 + rng.randint(0, 3) * 170
    d.line((marcada + 2, y + 47, marcada + 14, y + 59), fill=0, width=3)
    y += 110
    d.text((60, y), 'Ingresos familiares mensuales:', font=_f('negrita', 14), fill=0)
    y += 30
    for fila in range(5):
        for col, ancho in enumerate([250, 200, 200]):
            x0 = 60 + sum([250, 200, 200][:col])
            d.rectangle((x0, y + fila * 30, x0 + ancho, y + (fila + 1) * 30), outline=0)
    d.text((60, ALTO - 120), 'Firma del alumno:', font=_f('normal', 14), fill=0)
    d.line((200, ALTO - 100, 450, ALTO - 100), fill=0)
    return img


def comprobante(rng):
    """Recibo de pago: folio, tabla de conceptos con importes y total."""
    img, d = _hoja()
    _encabezado(d, rng)
    d.text((60, 125), 'RECIBO DE PAGO', font=_f('negrita', 22), fill=0)
    d.text((ANCHO - 260, 130), f'Folio: A-{rng.randint(10000, 99999)}', font=_f('maquina', 16), fill=0)
    d.text((60, 175), f'Alumno: {rng.choice(NOMBRES)}', font=_f('normal', 15), fill=0)
    d.text((60, 200), f'Fecha: {rng.randint(1, 28):02d}/{rng.randint(1, 12):02d}/2026',
           font=_f('normal', 15), fill=0)
    y = 250
    d.rectangle((60, y, ANCHO - 60, y + 32), fill=200, outline=0)
    for x, t in [(70, 'Concepto'), (420, 'Cant.'), (530, 'Importe')]:
        d.text((x, y + 7), t, font=_f('negrita', 14), fill=0)
    conceptos = ['Inscripción', 'Colegiatura mensual', 'Credencial', 'Seguro escolar',
                 'Constancia de estudios', 'Material de laboratorio']
    total = 0
    for i, c in enumerate(rng.sample(conceptos, rng.randint(2, 5))):
        importe = rng.choice([150, 350, 1200, 4800, 6500])
        total += importe
        yy = y + 32 + i * 30
        d.rectangle((60, yy, ANCHO - 60, yy + 30), outline=0)
        d.text((70, yy + 6), c, font=_f('maquina', 15), fill=0)
        d.text((430, yy + 6), '1', font=_f('maquina', 15), fill=0)
        d.text((530, yy + 6), f'${importe:,.2f}', font=_f('maquina', 15), fill=0)
    d.text((400, yy + 60), f'TOTAL:  ${total:,.2f}', font=_f('negrita', 18), fill=0)
    d.text((60, yy + 130), 'Forma de pago: transferencia bancaria', font=_f('normal', 14), fill=0)
    d.rectangle((ANCHO - 260, yy + 170, ANCHO - 60, yy + 260), outline=90, width=3)
    d.text((ANCHO - 215, yy + 205), 'PAGADO', font=_f('negrita', 22), fill=90)
    return img


def manuscrito(rng):
    """Justificante escrito a mano sobre hoja rayada."""
    img, d = _hoja()
    for y in range(120, ALTO - 40, 38):
        d.line((30, y, ANCHO - 30, y), fill=200)                 # renglones
    fuente = _f(rng.choice(['mano', 'mano2']), rng.randint(24, 30))
    lineas = [f'Monterrey, {rng.randint(1, 28)} de {rng.choice(MESES)}',
              'Maestra de Estadística:',
              'Por medio de la presente le pido',
              'que justifique mi falta del día',
              f'{rng.choice(["lunes", "martes", "jueves"])} porque tuve cita médica.',
              'Anexo la receta del doctor.',
              'Gracias por su comprensión.',
              '', 'Atentamente,', rng.choice(NOMBRES)]
    y = 85
    for linea in lineas:
        d.text((50 + rng.randint(-5, 10), y + rng.randint(-3, 3)), linea, font=fuente, fill=30)
        y += 76 if rng.random() < 0.5 else 38
    return img


def otro(rng):
    """Cartel o gaceta: títulos enormes, bloques de imagen y columnas de texto."""
    img, d = _hoja()
    if rng.random() < 0.5:                                       # cartel de evento
        titulo = rng.choice(['¡TORNEO DE FUTBOL!', 'FERIA DEL EMPLEO', 'CONCIERTO', 'GRAN KERMÉS'])
        d.rectangle((0, 0, ANCHO, 260), fill=30)
        d.text((40, 90), titulo, font=_f('negrita', 58), fill=255)
        for _ in range(rng.randint(3, 6)):                       # «fotos»
            x, y = rng.randint(30, 500), rng.randint(300, 750)
            d.rectangle((x, y, x + 220, y + 160), fill=rng.randint(40, 160))
        d.text((40, ALTO - 120), 'Inscripciones abiertas · Entrada libre',
               font=_f('negrita', 26), fill=0)
    else:                                                        # gaceta en columnas
        d.text((40, 30), 'GACETA UNIVERSITARIA', font=_f('negrita', 44), fill=0)
        d.line((40, 95, ANCHO - 40, 95), fill=0, width=4)
        d.rectangle((40, 115, ANCHO - 40, 380), fill=110)
        texto = ('Los equipos representativos obtuvieron el primer lugar en la competencia regional. '
                 'La comunidad celebró el resultado con una ceremonia en el auditorio principal. ') * 4
        for col in range(3):
            _parrafo(d, texto, 40 + col * 235, 400, _f('serif', 12), 215, 17)
    return img


# =====================================================================
# Plantillas extra (versión 2): más variedad dentro de cada clase
# =====================================================================

def carta_oficio(rng):
    """Oficio con folio y asunto arriba a la derecha (otro formato de carta)."""
    img, d = _hoja()
    x = rng.randint(50, 90)
    d.text((x, 40), rng.choice(ESCUELAS), font=_f('negrita', rng.randint(18, 24)), fill=0)
    fuente = _f(rng.choice(['serif', 'normal', 'maquina']), rng.randint(14, 18))
    for i, linea in enumerate([f'Oficio: SE/{rng.randint(100, 999)}/2026',
                               'Asunto: ' + rng.choice(['Carta de recomendación', 'Carta de pasante',
                                                        'Constancia de servicio social'])]):
        d.text((ANCHO - 330, 110 + 25 * i), linea, font=fuente, fill=0)
    d.text((x, 200), rng.choice(['C. Director de Recursos Humanos', 'A QUIEN CORRESPONDA',
                                 'Estimado comité de admisión:']), font=_f('negrita', 16), fill=0)
    texto = (f'Me permito informar que {rng.choice(NOMBRES)} cursó satisfactoriamente sus estudios '
             f'en {rng.choice(CARRERAS)}, mostrando responsabilidad, puntualidad y compromiso. '
             'Durante su estancia participó en proyectos de investigación y actividades de '
             'vinculación con la comunidad. ') * rng.randint(1, 2)
    y = _parrafo(d, texto, x, 250, fuente, ANCHO - 2 * x, int(fuente.size * 1.7))
    d.text((x, y + 80), 'Atentamente,', font=fuente, fill=0)
    d.text((x, y + 150), rng.choice(['Mtra. Sofía Ibarra', 'Dr. Ernesto Leal', 'Lic. Ana Cavazos']),
           font=_f('mano2', 30), fill=40)                        # firma
    d.line((x, y + 190, x + 280, y + 190), fill=0)
    return img


def formulario_inscripcion(rng):
    """Solicitud de inscripción en 2 columnas con muchas casillas."""
    img, d = _hoja()
    d.rectangle((40, 30, ANCHO - 40, 90), outline=0, width=2)
    d.text((60, 45), 'SOLICITUD DE INSCRIPCIÓN · ' + rng.choice(ESCUELAS)[:22],
           font=_f('negrita', 16), fill=0)
    y = 120
    etiquetas = ['Apellido paterno', 'Apellido materno', 'Nombre(s)', 'CURP', 'Fecha de nacimiento',
                 'Calle y número', 'Colonia', 'Municipio', 'Código postal', 'Teléfono',
                 'Escuela de procedencia', 'Promedio']
    for i, etiqueta in enumerate(etiquetas):
        col, fila = i % 2, i // 2
        x0, y0 = 50 + col * 345, y + fila * 62
        d.text((x0, y0), etiqueta, font=_f('normal', 12), fill=0)
        d.rectangle((x0, y0 + 18, x0 + 320, y0 + 46), outline=0)
        if rng.random() < 0.5:
            d.text((x0 + 8, y0 + 20), rng.choice(NOMBRES).split()[rng.randint(0, 1)],
                   font=_f('mano', 15), fill=40)
    y += 6 * 62 + 20
    d.text((50, y), 'Documentos entregados:', font=_f('negrita', 13), fill=0)
    for i, doc in enumerate(['Acta de nacimiento', 'Certificado de bachillerato', 'CURP',
                             'Comprobante de domicilio', 'Fotografías', 'Identificación']):
        x0, y0 = 50 + (i % 3) * 230, y + 30 + (i // 3) * 30
        d.rectangle((x0, y0, x0 + 14, y0 + 14), outline=0, width=2)
        if rng.random() < 0.6:
            d.line((x0 + 2, y0 + 2, x0 + 12, y0 + 12), fill=0, width=2)
        d.text((x0 + 22, y0 - 1), doc, font=_f('normal', 12), fill=0)
    return img


def comprobante_ticket(rng):
    """Ticket de caja angosto (impresora térmica) centrado en la hoja."""
    img, d = _hoja()
    x0, ancho = rng.randint(220, 300), 260
    y = rng.randint(80, 200)
    fuente = _f('maquina', 15)
    for linea in [rng.choice(ESCUELAS)[:24], 'CAJA GENERAL', f'TICKET {rng.randint(1000, 9999)}',
                  f'{rng.randint(1, 28):02d}/{rng.randint(1, 12):02d}/2026 {rng.randint(8, 19)}:{rng.randint(10, 59)}',
                  '-' * 26]:
        d.text((x0, y), linea, font=fuente, fill=0)
        y += 22
    total = 0
    for c in rng.sample(['INSCRIPCION', 'COLEGIATURA', 'CREDENCIAL', 'EXAMEN EXTRA', 'CONSTANCIA',
                         'SEGURO'], rng.randint(2, 4)):
        imp = rng.choice([150, 350, 900, 4800])
        total += imp
        d.text((x0, y), f'{c:<15}{imp:>8.2f}', font=fuente, fill=0)
        y += 22
    for linea in ['-' * 26, f'{"TOTAL":<15}{total:>8.2f}', f'{"EFECTIVO":<15}{total:>8.2f}', '',
                  'GRACIAS POR SU PAGO']:
        d.text((x0, y), linea, font=fuente, fill=0)
        y += 22
    # código de barras
    xb = x0
    while xb < x0 + ancho - 20:
        w = rng.choice([1, 2, 3])
        d.rectangle((xb, y + 10, xb + w, y + 60), fill=0)
        xb += w + rng.choice([1, 2, 3])
    return img


def comprobante_deposito(rng):
    """Ficha de depósito bancario con referencia (caso difícil: parece formulario)."""
    img, d = _hoja()
    d.rectangle((50, 60, ANCHO - 50, 520), outline=0, width=2)
    d.text((70, 75), 'FICHA DE DEPÓSITO · PAGO REFERENCIADO', font=_f('negrita', 17), fill=0)
    filas = [('Convenio', str(rng.randint(100000, 999999))),
             ('Referencia', str(rng.randint(10**11, 10**12 - 1))),
             ('Alumno', rng.choice(NOMBRES)),
             ('Concepto', rng.choice(['Reinscripción', 'Colegiatura', 'Inscripción'])),
             ('Importe', f'${rng.choice([4800, 6500, 7200]):,.2f}'),
             ('Fecha de pago', f'{rng.randint(1, 28):02d}/{rng.randint(1, 12):02d}/2026')]
    for i, (k, v) in enumerate(filas):
        y = 120 + i * 55
        d.text((70, y), k, font=_f('normal', 14), fill=0)
        d.rectangle((250, y - 6, ANCHO - 70, y + 28), outline=0)
        d.text((260, y), v, font=_f('maquina', 16), fill=0)
    d.text((70, 470), 'Autorización: ' + str(rng.randint(10**7, 10**8)), font=_f('maquina', 15), fill=0)
    d.rectangle((ANCHO - 280, 550, ANCHO - 60, 650), outline=80, width=3)
    d.text((ANCHO - 245, 585), 'PAGO RECIBIDO', font=_f('negrita', 18), fill=80)
    return img


def manuscrito_libre(rng):
    """Nota o apuntes a mano en hoja blanca, sin renglones y con letra irregular."""
    img, d = _hoja()
    fuente = _f(rng.choice(['mano', 'mano2']), rng.randint(22, 34))
    texto = rng.choice([
        ['Solicitud de revisión de examen', 'Profesor:', 'Le pido revisar mi examen', 'parcial de Cálculo.',
         'Creo que el ejercicio 3', 'está bien resuelto.', 'Gracias.'],
        ['Apuntes - Clase 5', '- Derivadas parciales', '- Regla de la cadena', '- Ejercicios 1 al 10',
         'Tarea: pág. 45', 'Examen el viernes!!'],
        ['Carta de motivos', 'Quiero estudiar esta carrera', 'porque me gusta resolver', 'problemas y ayudar',
         'a mi comunidad. Me esfuerzo', 'mucho en la escuela.'],
    ])
    y = rng.randint(60, 140)
    for linea in texto:
        d.text((rng.randint(40, 90), y), linea, font=fuente, fill=rng.randint(10, 60))
        y += int(fuente.size * rng.uniform(1.6, 2.4))
    return img


def otro_aviso(rng):
    """Aviso o menú con letras enormes y pocos elementos."""
    img, d = _hoja()
    if rng.random() < 0.5:
        d.text((50, 80), rng.choice(['AVISO', 'ATENCIÓN', 'IMPORTANTE']), font=_f('negrita', 90), fill=0)
        y = 260
        for linea in rng.choice([['No hay clases el lunes', 'por día festivo.'],
                                 ['La cafetería cierra', 'a las 6 pm.'],
                                 ['Estacionamiento cerrado', 'por mantenimiento.']]):
            d.text((50, y), linea, font=_f('negrita', 42), fill=0)
            y += 70
        d.ellipse((ANCHO - 300, 600, ANCHO - 60, 840), fill=rng.randint(30, 120))
    else:
        d.text((60, 60), 'MENÚ DEL DÍA', font=_f('negrita', 54), fill=0)
        y = 180
        for plato in rng.sample(['Enchiladas', 'Chilaquiles', 'Tacos de guisado', 'Sopa de fideo',
                                 'Ensalada', 'Agua fresca', 'Flan'], 5):
            d.text((60, y), plato, font=_f('serif', 34), fill=0)
            d.text((ANCHO - 200, y), f'${rng.randint(25, 90)}', font=_f('serif', 34), fill=0)
            y += 75
        d.rectangle((60, y + 30, ANCHO - 60, y + 260), fill=rng.randint(60, 160))
    return img


ESCUELAS = [ESCUELA, 'INSTITUTO TECNOLÓGICO DEL SOL', 'CENTRO UNIVERSITARIO LAS PALMAS']

# Cada clase con todas sus plantillas: se elige una al azar.
GENERADORES = {
    'carta': [carta, carta_oficio],
    'formulario': [formulario, formulario_inscripcion],
    'comprobante': [comprobante, comprobante_ticket, comprobante_deposito],
    'manuscrito': [manuscrito, manuscrito_libre],
    'otro': [otro, otro_aviso],
}


# =====================================================================
# Cómo «llega» el documento: escaneado o foto de celular
# =====================================================================

def escanear(img, rng):
    """Simula un escaneo: giro leve, desenfoque y ruido."""
    img = img.rotate(rng.uniform(-2, 2), fillcolor=255, expand=False)
    img = img.filter(ImageFilter.GaussianBlur(rng.uniform(0.3, 0.9)))
    arr = np.array(img, dtype=np.float32)
    arr += np.random.default_rng(rng.randint(0, 10**6)).normal(0, 8, arr.shape)
    return Image.fromarray(arr.clip(0, 255).astype(np.uint8))


def fotografiar(img, rng):
    """Simula una foto de celular: perspectiva chueca, luz dispareja y compresión JPEG."""
    import io
    # Perspectiva: las 4 esquinas se mueven un poco hacia adentro, distinto cada una.
    m = [rng.uniform(0, 0.06) for _ in range(8)]
    # Orden que pide PIL (Image.QUAD): arriba-izq, ABAJO-izq, abajo-der, ARRIBA-der.
    esquinas = [(m[0] * ANCHO, m[1] * ALTO), (m[6] * ANCHO, ALTO * (1 - m[7])),
                (ANCHO * (1 - m[4]), ALTO * (1 - m[5])), (ANCHO * (1 - m[2]), m[3] * ALTO)]
    img = img.transform((ANCHO, ALTO), Image.QUAD, sum(esquinas, ()), Image.BILINEAR, fillcolor=90)
    # Luz dispareja: un degradado (más oscuro de un lado, como una sombra).
    arr = np.array(img, dtype=np.float32)
    lado = np.linspace(rng.uniform(0.65, 0.85), 1.0, ANCHO)[None, :]
    if rng.random() < 0.5:
        lado = lado[:, ::-1]
    arr = arr * lado + np.random.default_rng(rng.randint(0, 10**6)).normal(0, 5, arr.shape)
    img = Image.fromarray(arr.clip(0, 255).astype(np.uint8))
    buffer = io.BytesIO()
    img.save(buffer, 'JPEG', quality=rng.randint(35, 70))   # compresión de mensajería
    return Image.open(io.BytesIO(buffer.getvalue())).convert('L')


def generar(clase, semilla):
    """Plantilla al azar entre las de la clase, y escaneo o foto de celular (mitad y mitad).

    Regresa (imagen, nombre_de_la_plantilla, 'escaneo' o 'foto').
    """
    rng = random.Random(semilla)
    plantilla = rng.choice(GENERADORES[clase])
    img = plantilla(rng)
    if rng.random() < 0.5:
        return fotografiar(img, rng), plantilla.__name__, 'foto'
    return escanear(img, rng), plantilla.__name__, 'escaneo'

