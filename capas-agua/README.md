# Capas de Agua Subterránea — Agua de Gía (Python + Folium)

Módulo abierto en **Python** para visualizar por capas el monitoreo de agua subterránea y mareas en la cuenca binacional **Tijuana–San Diego**, combinando APIs científicas públicas en tiempo real con observaciones ciudadanas verificadas.

## Capas incluidas en el mapa (`index.html`)
1. **Pozos Subterráneos USGS (En Vivo):** consultados directamente desde la API OGC oficial del USGS (`api.waterdata.usgs.gov`).
2. **Marea en Vivo NOAA (`9410170` San Diego):** altura actual de marea (metros MLLW) para correlación costera.
3. **Acuífero 0201 Tijuana (Referencia CONAGUA / LGA 2025):** zona de referencia de veda Tipo III y marco de monitoreo ciudadano (Art. 1 LGA 2025).
4. **Agua de Gía · Estación Piloto Costera:** datos verificados de campo con ubicación general anonimizada.

## Cómo ejecutarlo en tu PC (para practicar Python)
```bash
pip install requests folium
python generar_mapa_capas.py
```
Esto regenera `index.html` con las lecturas más recientes de USGS y NOAA.

## Qué conceptos de Python practicas en `generar_mapa_capas.py`
- **Funciones con tipos (`def obtener_pozos_usgs(limite: int) -> list[dict]:`)**
- **Peticiones HTTP y JSON (`requests.get(...)`, `.json()`)**
- **Listas, diccionarios y bucles `for`**
- **Mapas interactivos con capas (`folium.Map`, `FeatureGroup`, `LayerControl`)**
