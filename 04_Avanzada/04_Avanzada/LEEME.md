# Zonas censales por distrito (marco INEI)

App Streamlit para los distritos del proyecto (Ate, El Porvenir y San Juan de Lurigancho):
selector de distrito, tablero con todas sus zonas censales (009A, 009B…), buscador y mapa
con las manzanas y las vías de la zona elegida.

## Cómo correrla
```
cd 05_Intervention\04_Avanzada
pip install -r requirements.txt
streamlit run app.py
```

## Ubicar un punto (el mapa lo marca y dice en qué zona censal cae)
- **Dirección**: servicio de búsqueda de GEOPERÚ.
- **Coordenadas manuales**: escribirlas en el buscador, como «lat, lon» o «lon, lat»
  (ej. `-12.0056, -77.0868`). Acepta coma o punto decimal.
- **Mi ubicación**: botón «Usar mi ubicación» (GPS del navegador). Funciona en `localhost` o
  `https`; el navegador pedirá permiso. Si el punto cae en otro distrito del proyecto, la app cambia a ese distrito.

## De dónde salen los datos
- Todas las capas (distritos, zonas, manzanas, ejes viales) salen del marco censal INEI:
  `02_Despliegue_manzanas\01_Data\marco censal inei.zip`. Se lee el .zip directo; no hay que extraerlo.
- Otra ubicación del marco: variable de entorno `MARCO_PATH`.

## Ojo
- El marco tiene 343 zonas en los tres distritos (Ate 108, El Porvenir 22, San Juan de
  Lurigancho 213). La base de despliegue usaba 409 (zonas del precenso, más subdivididas, p. ej. 002F).
- Buscador de direcciones: usa el endpoint que emplea el visor de GEOPERÚ (no es una API
  pública y puede cambiar). Alternativa: definir `GEOAPIFY_API_KEY` con una key propia.
- La primera lectura puede tardar si Box Drive aún no descargó el .zip (237 MB).

## Etiquetas del mapa
- Código de cada zona (p. ej. 009A) en su centro visual; se muestra desde zoom 12. La zona elegida se resalta en rojo.
- Etiqueta `MANZANA` del marco (p. ej. 001, 015P) sobre cada manzana de la zona elegida; se muestra desde zoom 16 (ahí el rótulo de la zona se oculta para no tapar las manzanas).
- Ambas capas se pueden apagar desde el control de capas del mapa.

## Diseño
Paleta de marca IPA (verde #49ac57 / verde oscuro #155240, azul claro, azul oscuro, rojo-naranja, grises), títulos en Georgia y texto en Arial, franja con el logo de IPA. Pensado para celular: botones grandes, tablero de zonas en 4 columnas y mapa al 62 % de la altura de la pantalla. El tema está en `.streamlit/config.toml`; el logo, en `assets/`.

## Aviso de NumPy 2 / bottleneck
El mensaje `_ARRAY_API not found` es una advertencia de pandas con un `bottleneck` antiguo; no detiene la app. Para quitarlo: `pip install -U bottleneck` (o `pip install "numpy<2"`).

## Zonas en el mapa
El mapa es el centro de la pantalla. El selector «Zonas en el mapa» admite una o varias zonas (también se agregan desde el buscador, el GPS o las coordenadas). Cada zona elegida se resalta en rojo-naranja con sus manzanas y etiquetas; el mapa se encuadra sobre todas. Sin selección se ve el distrito completo.

## Despliegue en Streamlit Community Cloud
1. Sube esta carpeta tal cual (incluye `data/marco_proyecto.gpkg`, 36 MB: marco INEI recortado a Ate, El Porvenir y SJL) a un repositorio de GitHub. Los datos del marco son públicos.
2. En share.streamlit.io: *Create app* → repositorio, rama, archivo principal `app.py` → *Deploy*.
3. (Opcional) En *Settings → Secrets*: `GEOAPIFY_API_KEY = "..."` si tienes llave propia; sin ella se usa el buscador de GEOPERÚ.
4. La URL es https, así que el botón de GPS funciona en el celular.
Si el repositorio es público, cualquiera con el enlace verá la app; para restringirla, usa repositorio privado y *Sharing → Only specific people*.

## Dengue 2026 por zona censal (mapa de calor de la DGE)
La app cruza los casos de dengue del [Mapa de calor de dengue](https://app7.dge.gob.pe/maps2/shiny_dengue_heatmap_web/) de la DGE/CDC Perú con las zonas censales del distrito elegido. Código en `dengue.py`; datos en `data/`.
- **En el mapa**: las zonas se colorean según los casos que caen en ellas (más oscuro = más casos; celeste = sin casos), y cada punto georreferenciado es un círculo cuyo tamaño crece con los casos que coinciden en esa coordenada. En el control de capas se puede apagar eso o encender la capa «ubicación referencial». El tooltip de cada zona muestra sus casos.
- **Debajo del mapa**: casos notificados y georreferenciados (DGE), casos dentro de las zonas del distrito, ranking y tabla de zonas (con casos por 100 manzanas) y descarga en CSV.
- **Qué son los datos**: casos autóctonos confirmados y probables del período 2026-07-01 a 2026-11-21 (corte SE 46). **El mapa solo permite consultar desde el 2026-07-01**, así que no hay enero–junio.
- **Dos tipos de punto**: *georreferenciado* (ubicado por su dirección; es el que se cruza con la zona) y *referencial* (el mapa usa el centro poblado o el establecimiento que notificó; **no se asigna a una zona**). En Ate 89 de 140 casos son georreferenciados, en San Juan de Lurigancho 192 de 755 y en El Porvenir 1 989 de 2 734.
- **Ojo con las coincidencias**: en El Porvenir hay 38 puntos con 10 o más casos en la misma coordenada (máx. 69). Suele ser una dirección incompleta ubicada en una calle o lote; el conteo de esa zona puede estar inflado.
- **El dato no trae fecha por caso**: solo se puede filtrar por el período completo; no hay curva semanal.

### Cómo se actualizan los datos
La DGE no ofrece API ni descarga, y limita las sesiones simultáneas, por eso la app no consulta en línea en cada ejecución: lee los CSV de `data/` (`dengue_dge_2026.csv` y `dengue_dge_2026_meta.csv`). Para refrescarlos:
1. Abre el mapa de la DGE en Chrome o Edge y pon la fecha de inicio en 2026-07-01.
2. Abre la consola (F12 > Console), pega el contenido de `extraer_dengue_dge.js` y presiona Enter. Tarda cerca de un minuto y descarga los dos CSV.
3. Copia los dos archivos a `data\` y recarga la app (se vuelven a cruzar solos).
Si el mapa muestra «Too Many Users», espera unos minutos. Si la DGE cambia la página, hay que ajustar el script.

### Publicar la actualización en el dashboard público
1. Con los dos CSV nuevos ya copiados en `data/`, abre GitHub Desktop (o Git Bash) en esta carpeta.
2. Commit de `data/dengue_dge_2026.csv` y `data/dengue_dge_2026_meta.csv` (y de cualquier cambio de código) y push a `main`.
3. Streamlit Community Cloud redespliega solo al detectar el push; si no, usa «Reboot app» en el panel de la app.
Ojo: el repositorio es público y esos CSV traen las coordenadas exactas de los casos, tal como las muestra el mapa de la DGE.

## Capas de interés y nivel de ingreso

- Puntos de interés (leyenda de iconos a la izquierda del mapa): comedores populares, ollas comunes (MIDIS), colegios (MINEDU),
  parroquias, parques y mercados (OpenStreetMap y puntos manuales). De comedores y ollas solo se publica nombre y coordenadas.
- Nivel de ingreso por manzana (INEI 2020, estratos 1 Bajo a 5 Alto): capa «Nivel de ingreso (INEI)» del control de capas.
- Dengue 2026: panel abajo a la derecha; viene apagado y la persona lo activa.
- `data/capas_interes.csv` se genera con `python preparar_capas.py "<ruta a 02_Despliegue_manzanas/01_Data>"`
  (necesita las fuentes locales de Box). Solo hay que regenerarlo si cambian los insumos.
