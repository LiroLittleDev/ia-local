from abc import ABC, abstractmethod


class BaseModule(ABC):
    @property
    @abstractmethod
    def name(self) -> str:
        ...

    @abstractmethod
    def processar(self, entrada: str, **kwargs) -> str:
        ...

    def pre_processar(self, entrada: str) -> str:
        return entrada.strip()
