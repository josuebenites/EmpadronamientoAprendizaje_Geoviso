"""
Prepara las capas de interés y de ingreso (estratos) para el tablero.

Lee los insumos de 05_Intervention/02_Despliegue_manzanas/01_Data y escribe dos CSV
livianos en data/:
  - capas_interes.csv   tipo, nombre, detalle, lat, lon
  - estratos_zona.csv   resumen por zona censal (hogares, población, % en estrato 1…)

Uso (desde 04_Avanzada):   python preparar_capas.py [ruta_01_Data]
Solo hace falta correrlo si cambian los insumos.

Estrato INEI (1 = menor ingreso … 4 = mayor ingreso, a confirmar con el diccionario INEI).
De comedores y ollas solo se guarda nombre y coordenadas (sin dirección ni número de usuarios).
"""
from __future__ import annotations

import sys
from pathlib import Path

import geopandas as gpd
import pandas as pd

AQUI = Path(__file__).parent
DATA = Path(sys.argv[1]) if len(sys.argv) > 1 else AQUI.parent / "02_Despliegue_manzanas" / "01_Data"
SALIDA = AQUI / "data"
UBIGEOS = ["150103", "130102", "150132"]
DIST_DUP_M = 30  # puntos del mismo tipo a menos de esto se consideran duplicados


def pts(df, tipo, nombre, detalle=""):
    return pd.DataFrame({
        "tipo": tipo, "nombre": nombre, "detalle": detalle,
        "lat": df.geometry.y.values, "lon": df.geometry.x.values})


def a_punto(g: gpd.GeoDataFrame) -> gpd.GeoDataFrame:
    g = g[~g.geometry.is_empty & g.geometry.notna()].copy()
    g["geometry"] = g.to_crs(32718).geometry.representative_point().to_crs(4326)
    return g


def col(df, c):
    return df[c].astype("string") if c in df else pd.Series(pd.NA, index=df.index, dtype="string")


out = []

# 1) Comedores populares y ollas comunes (MIDIS, poverty.gdb) ---------------------------------
gdb = DATA / "poverty.gdb" / "poverty.gdb"
if not gdb.exists():
    gdb = DATA / "poverty.gdb"
com = gpd.read_file(gdb, layer="comedores")
com = com[com.ubigeo.isin(UBIGEOS) & (com.estado == "Activo")
          & com.de_fuente.isin(["COMEDORES Y OLLAS COMUNES", "COMEDORES"])]
out.append(pts(com, "Comedor popular", col(com, "nombre_centro_atencion").fillna("")))
oll = gpd.read_file(gdb, layer="ollas")
oll = oll[oll.ubigeo.isin(UBIGEOS) & (oll.estado == "Activo")]
out.append(pts(oll, "Olla común", col(oll, "nombre_ollas_comunes").fillna("")))

# 2) Colegios (MINEDU, listas por distrito) ----------------------------------------------------
for f in ["SJL_IIEE.xlsx", "Ate_IIEE.xlsx", "ElPorvenir_IIEE.xls.xlsx"]:
    d = pd.read_excel(DATA / f)
    d = d.dropna(subset=["Latitud", "Longitud"])
    out.append(pd.DataFrame({
        "tipo": "Colegio", "nombre": d["Nombre de SS.EE."].astype(str),
        "detalle": d["Nivel / Modalidad"].astype(str) + " · " + d["Gestion / Dependencia"].astype(str),
        "lat": d["Latitud"].astype(float).values, "lon": d["Longitud"].astype(float).values}))

# 3) Parques, parroquias (OSM) y mercados -----------------------------------------------------
osm = a_punto(gpd.read_file(DATA / "paraderos_lozas_parques_iglesias.geojson"))
leis, amen, bldg = col(osm, "leisure"), col(osm, "amenity"), col(osm, "building")
nom = col(osm, "name").fillna("")
par = osm[(leis == "park").fillna(False)]
out.append(pts(par, "Parque", nom[par.index]))
igl = osm[((amen == "place_of_worship") | bldg.isin(["church", "chapel", "cathedral"])).fillna(False)]
out.append(pts(igl, "Parroquia / iglesia", nom[igl.index]))
mer = a_punto(gpd.read_file(DATA / "Mercados_SJL_Ate_ElPorvenir.geojson"))
out.append(pts(mer, "Mercado", col(mer, "name").fillna("")[mer.index]))

# Puntos ubicados a mano (Puntos_ad_*.xlsx)
for f in sorted(DATA.glob("Puntos_ad_*.xls*")):
    if f.name.startswith("~$"):
        continue
    d = pd.read_excel(f)
    ccat = next((c for c in d.columns if str(c).lower().startswith("categor")), None)
    d = d.assign(lat=pd.to_numeric(d["Latitud"].astype(str).str.replace(",", "."), errors="coerce"),
                 lon=pd.to_numeric(d["Longitud"].astype(str).str.replace(",", "."), errors="coerce")).dropna(subset=["lat", "lon"])
    cc = d[ccat].astype(str).str.lower()
    tipo = pd.Series(pd.NA, index=d.index, dtype="object")
    tipo[cc.str.contains("mercado")] = "Mercado"
    tipo[cc.str.contains("parque|plaza")] = "Parque"
    tipo[cc.str.contains("iglesia|culto|parroquia|capilla")] = "Parroquia / iglesia"
    d = d[tipo.notna()]
    out.append(pd.DataFrame({"tipo": tipo[d.index].values, "nombre": d["Nombre"].astype(str).values,
                             "detalle": "agregado a mano",
                             "lat": d["lat"].values, "lon": d["lon"].values}))

capas = pd.concat(out, ignore_index=True)
capas["nombre"] = capas["nombre"].fillna("").astype(str).str.strip()
capas = capas[(capas.lat.between(-19, 0)) & (capas.lon.between(-82, -68))]

# Quitar duplicados por tipo (con nombre primero)
g = gpd.GeoDataFrame(capas, geometry=gpd.points_from_xy(capas.lon, capas.lat), crs=4326).to_crs(32718)
g["_sin_nombre"] = g["nombre"] == ""
g = g.sort_values("_sin_nombre").reset_index(drop=True)
mantener = pd.Series(True, index=g.index)
for t, sub in g.groupby("tipo"):
    veci = sub.geometry.sindex.query(sub.geometry, predicate="dwithin", distance=DIST_DUP_M)
    idx = sub.index.to_numpy()
    for i, j in zip(*veci):
        if i < j and mantener[idx[i]]:
            mantener[idx[j]] = False
capas = g[mantener].drop(columns=["geometry", "_sin_nombre"])
capas[["lat", "lon"]] = capas[["lat", "lon"]].round(6)

# Recorte a los 3 distritos (con 1 km de margen) usando las manzanas de Estratos
est = gpd.read_file(DATA / "Estratos" / "Estratos" / "Estratos.shp",
                    columns=["IDMANZANA", "IDZONA", "UBIGEO", "ESTRATO", "HOGAR", "POBLACION"])
est = est[est.UBIGEO.astype(str).isin(UBIGEOS)].copy()
area = est.to_crs(32718).geometry.simplify(50).union_all().convex_hull.buffer(1000) if False else None
_cv = [est[est.UBIGEO.astype(str) == u].to_crs(32718).geometry.total_bounds for u in UBIGEOS]
from shapely.geometry import box
from shapely.ops import unary_union
area = unary_union([box(a - 1000, b - 1000, c + 1000, d + 1000) for a, b, c, d in _cv])
gc = gpd.GeoDataFrame(capas, geometry=gpd.points_from_xy(capas.lon, capas.lat), crs=4326).to_crs(32718)
capas = capas[gc.within(area).values].reset_index(drop=True)
SALIDA.mkdir(exist_ok=True)
capas.to_csv(SALIDA / "capas_interes.csv", index=False, encoding="utf-8")
print(capas.groupby("tipo").size().to_string())

# 4) Estratos (ingreso) por manzana y por zona -------------------------------------------------
tab = pd.DataFrame(est.drop(columns="geometry"))
tab["UBIGEO"] = tab["UBIGEO"].astype(str)
tab["ESTRATO"] = pd.to_numeric(tab["ESTRATO"], errors="coerce")


def resumen(d):
    pob, hog = d["POBLACION"].fillna(0), d["HOGAR"].fillna(0)
    pe1 = pob[d["ESTRATO"] == 1].sum()
    mod = d.groupby("ESTRATO")["POBLACION"].sum().idxmax() if d["ESTRATO"].notna().any() else pd.NA
    return pd.Series({"manzanas": len(d), "hogares": hog.sum(), "poblacion": pob.sum(),
                      "pct_pob_estrato1": round(100 * pe1 / pob.sum(), 1) if pob.sum() else pd.NA,
                      "estrato_predominante": mod})


tab.groupby(["UBIGEO", "IDZONA"]).apply(resumen).reset_index().rename(columns={"IDZONA": "ID_ZONA"}) \
    .to_csv(SALIDA / "estratos_zona.csv", index=False, encoding="utf-8")
print("Listo:", SALIDA)
