"""Uygulama genelinde kullanılan hata sınıfları.

``InvalidSplitError`` (422) ve ``SettlementConflictError`` (409) ``src/logic.py`` içinde
tanımlıdır. ``src/main.py`` bu hataları uygun HTTP yanıtlarına çevirir.
"""


class NotFoundError(Exception):
    """İstenen kayıt bulunamadı (HTTP 404)."""


class ConflictError(Exception):
    """İşlem mevcut veriyle çelişiyor (HTTP 409)."""
