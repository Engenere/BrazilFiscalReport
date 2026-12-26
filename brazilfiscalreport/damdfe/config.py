from __future__ import annotations

from dataclasses import dataclass, field
from enum import Enum
from io import BytesIO
from numbers import Number


class FontType(Enum):
    COURIER = "Courier"
    TIMES = "Times"


class ModalType(Enum):
    RODOVIARIO = "RODOVIÁRIO"
    AEREO = "AÉREO"
    AQUAVIARIO = "AQUAVIÁRIO"
    FERROVIARIO = "FERROVIÁRIO"


class EmissionType(Enum):
    NORMAL = "NORMAL"
    CONTINGENCIA = "CONTINGÊNCIA"
    REGIME_ESPECIAL_NFF = "REG. ESP. NFF"


@dataclass
class Margins:
    top: Number = 5
    right: Number = 5
    bottom: Number = 5
    left: Number = 5


@dataclass
class DecimalConfig:
    price_precision: int = 4
    quantity_precision: int = 4


@dataclass
class DamdfeConfig:
    logo: str | BytesIO | bytes = None
    margins: Margins = field(default_factory=Margins)
    decimal_config: DecimalConfig = field(default_factory=DecimalConfig)
    font_type: FontType = FontType.TIMES
    display_origem_destino_prestacao: bool = False
