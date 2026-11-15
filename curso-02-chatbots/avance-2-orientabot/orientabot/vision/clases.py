"""Los 5 tipos de documento que reconoce OrientaBot y de qué clases de RVL-CDIP salen.

RVL-CDIP trae 16 tipos de documentos escaneados. Usamos 6, ligados a trámites escolares:

  RVL-CDIP                      →  OrientaBot
  letter                        →  carta          (constancias, cartas de la escuela)
  form                          →  formulario     (solicitudes de inscripción o beca)
  invoice                       →  comprobante    (comprobantes de pago)
  handwritten                   →  manuscrito     (escrito a mano: no se acepta)
  news article + advertisement  →  otro           (fuera de alcance, como «desconocida»)
"""

# Nombre en RVL-CDIP → nuestra clase
MAPEO_RVL = {
    'letter': 'carta',
    'form': 'formulario',
    'invoice': 'comprobante',
    'handwritten': 'manuscrito',
    'news article': 'otro',
    'advertisement': 'otro',
}

# Orden fijo de las clases = orden alfabético, el mismo que usa torchvision ImageFolder
# al leer las carpetas. Así el índice 0 es 'carta', el 1 'comprobante'…
CLASES = ['carta', 'comprobante', 'formulario', 'manuscrito', 'otro']

# Lo que el chatbot le dice al estudiante según el documento (instrucción 9).
MENSAJES = {
    'carta': 'Parece una **carta o constancia**. Si es una constancia de estudios, '
             'revisa que tenga firma y sello.',
    'formulario': 'Parece un **formulario o solicitud**. Revisa que esté completo y firmado '
                  'antes de entregarlo en Servicios Escolares.',
    'comprobante': 'Parece un **comprobante de pago**. Sirve para la inscripción o reinscripción: '
                   'guárdalo hasta que se refleje en tu estado de cuenta.',
    'manuscrito': 'Parece un documento **escrito a mano**. Los trámites requieren documentos '
                  'impresos u oficiales.',
    'otro': 'No reconozco este documento como parte de un trámite escolar.',
}
