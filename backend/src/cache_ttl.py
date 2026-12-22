"""Cache em memória com TTL e limite máximo de entradas."""
from collections import OrderedDict
from threading import Lock
import time


class CacheTTL:
    """Armazena valores em memória com expiração por TTL e remoção LRU."""

    def __init__(self, ttl_segundos: float, max_entradas: int):
        self.ttl_segundos = ttl_segundos
        self.max_entradas = max_entradas
        self._lock = Lock()
        self._itens: OrderedDict[object, tuple[float, object]] = OrderedDict()

    def obter(self, chave):
        agora = time.monotonic()
        with self._lock:
            registro = self._itens.get(chave)
            if registro is None:
                return None
            expira_em, valor = registro
            if agora >= expira_em:
                del self._itens[chave]
                return None
            self._itens.move_to_end(chave)
            return valor

    def guardar(self, chave, valor) -> None:
        if valor is None or self.max_entradas <= 0:
            return
        agora = time.monotonic()
        with self._lock:
            if chave in self._itens:
                del self._itens[chave]
            elif len(self._itens) >= self.max_entradas:
                self._itens.popitem(last=False)
            self._itens[chave] = (agora + self.ttl_segundos, valor)

    def limpar(self) -> None:
        with self._lock:
            self._itens.clear()
