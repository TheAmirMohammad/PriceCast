"""Catalog of public series. FRED serves EIA daily spot prices as keyless CSV."""
from dataclasses import dataclass


@dataclass(frozen=True)
class Source:
    key: str
    name: str
    unit: str
    fred_id: str

    @property
    def url(self) -> str:
        return f"https://fred.stlouisfed.org/graph/fredgraph.csv?id={self.fred_id}"


CATALOG: dict[str, Source] = {
    s.key: s
    for s in (
        Source("wti", "WTI crude oil spot, Cushing", "USD/barrel", "DCOILWTICO"),
        Source("brent", "Brent crude oil spot, Europe", "USD/barrel", "DCOILBRENTEU"),
        Source("henry_hub", "Henry Hub natural gas spot", "USD/MMBtu", "DHHNGSP"),
    )
}
