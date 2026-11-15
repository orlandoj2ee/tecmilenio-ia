"""Clasificador de intenciones: Naive Bayes o SVM, con umbral de confianza.

  Preprocesador     → mete preprocesar() dentro de un Pipeline de scikit-learn
  crear_modelo()    → Pipeline completo: preprocesar → vectorizar → NB o SVM
  aplicar_umbral()  → si el modelo duda, responde «desconocida»
  elegir_umbral()   → busca el umbral con validación cruzada (nunca con el test)
"""
import numpy as np
from sklearn.base import BaseEstimator, TransformerMixin
from sklearn.calibration import CalibratedClassifierCV
from sklearn.model_selection import GroupKFold
from sklearn.naive_bayes import MultinomialNB
from sklearn.pipeline import Pipeline
from sklearn.svm import LinearSVC

from orientabot.config import SEMILLA
from orientabot.texto.pipeline import preprocesar
from orientabot.texto.representacion import crear_vectorizador

# =====================================================================
# 1. MODELO
# =====================================================================

class Preprocesador(BaseEstimator, TransformerMixin):
    """Envuelve preprocesar() para meterlo en un Pipeline.

    Ventajas:
    - El modelo guardado (.joblib) trae su preprocesamiento adentro.
    - En la validación cruzada se aplica igual en cada partición.

    normalizacion: 'no' · 'basica' (sin glosario) · 'jerga' (con el glosario)
    """
    _cache = {}        # mismo texto + mismas opciones → no se recalcula (spaCy es lento)

    def __init__(self, normalizacion='jerga', stop=True, reduccion='stem'):
        self.normalizacion = normalizacion
        self.stop = stop
        self.reduccion = reduccion

    def fit(self, X, y=None):
        return self                                    # no aprende nada: solo transforma

    def transform(self, X):
        opciones = (self.normalizacion, self.stop, self.reduccion)
        salida = []
        for texto in X:
            clave = (texto, opciones)
            if clave not in self._cache:
                self._cache[clave] = preprocesar(texto, normalizar_=self.normalizacion != 'no',
                                                 jerga=self.normalizacion == 'jerga',
                                                 stop=self.stop, reduccion=self.reduccion)
            salida.append(self._cache[clave])
        return salida


def crear_modelo(modelo='svm', representacion='tfidf', normalizacion='jerga', stop=True,
                 reduccion='stem', probabilidades=False):
    """Pipeline: texto crudo → intención.

    probabilidades=True: el SVM se calibra (CalibratedClassifierCV) para dar una
    probabilidad por clase; hace falta para el umbral de confianza.
    """
    if modelo == 'nb':
        clf = MultinomialNB()                          # da probabilidades de serie
    else:
        clf = LinearSVC(C=1.0, random_state=SEMILLA)
        if probabilidades:
            clf = CalibratedClassifierCV(clf, cv=3)
    return Pipeline([
        ('pre', Preprocesador(normalizacion, stop, reduccion)),
        ('vec', crear_vectorizador(representacion)),
        ('clf', clf),
    ])


# =====================================================================
# 2. UMBRAL DE CONFIANZA (fallback a «desconocida»)
# =====================================================================

def aplicar_umbral(probas, clases, umbral):
    """Si la clase más probable no llega al umbral, la respuesta es «desconocida»."""
    mejor = probas.argmax(axis=1)
    pred = np.array(clases)[mejor]
    pred[probas.max(axis=1) < umbral] = 'desconocida'
    return pred


def probas_fuera_de_pliegue(config, X, y, grupos, k=5):
    """Probabilidades de cada frase de train, predichas por un modelo que NO la vio.

    GroupKFold: la frase y su copia sucia caen siempre en el mismo pliegue.
    """
    X, y = np.array(X, dtype=object), np.array(y)
    probas = np.zeros((len(X), len(set(y))))
    clases = None
    for tr, va in GroupKFold(n_splits=k).split(X, y, grupos):
        m = crear_modelo(**config, probabilidades=True).fit(X[tr], y[tr])
        clases = list(m.classes_)
        probas[va] = m.predict_proba(X[va])
    return probas, clases


def elegir_umbral(config, X, y, grupos):
    """Prueba umbrales de 0 a 0.90 y se queda con el de mayor exactitud en validación cruzada."""
    probas, clases = probas_fuera_de_pliegue(config, X, y, grupos)
    y = np.array(y)
    resultados = [(np.mean(aplicar_umbral(probas, clases, u) == y), u)
                  for u in np.arange(0, 0.91, 0.05)]
    exactitud, umbral = max(resultados)
    return round(float(umbral), 2), exactitud, resultados
