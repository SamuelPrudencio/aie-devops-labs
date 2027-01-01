"""RAG lexical (BM25) sobre agente/politicas/. Cada política é curta e entra inteira, como um trecho."""

import math
import re
import unicodedata
from collections import Counter

STOPWORDS = set(
    "a o e de da do das dos em no na nos nas um uma para por com que se ao aos ou os as "
    "me meu minha eu foi ser esta este isso essa esse como mais mas nao sim ja".split()
)


def tokenizar(texto: str) -> list[str]:
    """Minúsculas, sem acento e sem stopwords."""
    sem_acento = unicodedata.normalize("NFKD", texto.lower()).encode("ascii", "ignore").decode()
    return [t for t in re.findall(r"\w+", sem_acento) if t not in STOPWORDS]


def ordenar(consulta: str, documentos: dict[str, str], k1: float = 1.5, b: float = 0.75) -> list[str]:
    """Nomes dos documentos, do mais ao menos relevante pelo BM25 Okapi."""
    tf = {nome: Counter(tokenizar(texto)) for nome, texto in documentos.items()}
    tamanho = {nome: sum(c.values()) for nome, c in tf.items()}
    media = sum(tamanho.values()) / len(documentos)
    df = Counter(t for c in tf.values() for t in c)
    n = len(documentos)

    def nota(nome: str) -> float:
        total = 0.0
        for termo in set(tokenizar(consulta)):
            f = tf[nome].get(termo, 0)
            if f:
                idf = math.log(1 + (n - df[termo] + 0.5) / (df[termo] + 0.5))
                total += idf * f * (k1 + 1) / (f + k1 * (1 - b + b * tamanho[nome] / media))
        return total

    return sorted(documentos, key=nota, reverse=True)
