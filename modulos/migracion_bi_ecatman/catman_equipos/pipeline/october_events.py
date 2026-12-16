"""Configuración de cortes de octubre 2026 para Total Departamentos.

La pestaña de septiembre (FCST/Riesgo + A la Mexicana) se sustituirá por
estos tres cortes, todos con TY, LY comparable, crecimiento, categoría y top
items por departamento:

* Come to Join Us: 01-oct a 08-oct.
* Cupón 10%: 20-oct a 25-oct.
* Total mes: 01-oct a 31-oct.

Los periodos son deliberadamente explícitos. No reutilizamos las columnas
AMX: mezclar eventos con aliases mágicos es cómo nacen los dashboards con
números creativos.
"""
from __future__ import annotations

from dataclasses import dataclass
from datetime import date, timedelta


@dataclass(frozen=True)
class OctoberCut:
    key: str
    label: str
    ty_start: date
    ty_end: date

    @property
    def ly_start(self) -> date:
        return self.ty_start.replace(year=self.ty_start.year - 1)

    @property
    def ly_end(self) -> date:
        return self.ty_end.replace(year=self.ty_end.year - 1)

    @property
    def total_days(self) -> int:
        return (self.ty_end - self.ty_start).days + 1


OCTOBER_CUTS = (
    OctoberCut("come_to_join_us", "Come to Join Us", date(2026, 10, 1), date(2026, 10, 8)),
    OctoberCut("cupon_10", "Cupón 10%", date(2026, 10, 20), date(2026, 10, 25)),
    OctoberCut("total_mes", "Total octubre", date(2026, 10, 1), date(2026, 10, 31)),
)


def comparable_end(cut: OctoberCut, as_of: date, lag_days: int = 1) -> date:
    """Último día TY razonablemente cargado en BQ, acotado al corte."""
    return min(as_of - timedelta(days=lag_days), cut.ty_end)


def elapsed_days(cut: OctoberCut, as_of: date, lag_days: int = 1) -> int:
    """Días TY disponibles para comparar contra la misma ventana LY."""
    end = comparable_end(cut, as_of, lag_days)
    if end < cut.ty_start:
        return 0
    return (end - cut.ty_start).days + 1


def as_dict(as_of: date | None = None) -> list[dict]:
    """Payload pequeño para UI/logs; no ejecuta consultas ni inventa venta."""
    as_of = as_of or date.today()
    return [
        {
            "key": cut.key,
            "label": cut.label,
            "fecha_ini": cut.ty_start.isoformat(),
            "fecha_fin": cut.ty_end.isoformat(),
            "ly_ini": cut.ly_start.isoformat(),
            "ly_fin": cut.ly_end.isoformat(),
            "dias_totales": cut.total_days,
            "dias_disponibles": elapsed_days(cut, as_of),
        }
        for cut in OCTOBER_CUTS
    ]


if __name__ == "__main__":
    for row in as_dict(date(2026, 10, 9)):
        print(row)
