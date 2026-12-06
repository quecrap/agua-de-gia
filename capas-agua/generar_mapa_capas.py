"""
Agua de Gía — Visor Binacional por Capas de Agua Subterránea (Tijuana–San Diego)
================================================================================
Script didáctico en Python para consultar APIs científicas abiertas en vivo y
generar un mapa interactivo por capas (HTML) listo para GitHub Pages.

Fuentes oficiales en vivo:
  1. USGS Water Data OGC API (pozos de monitoreo subterráneo fronterizos)
  2. NOAA Tides & Currents API (marea en tiempo real, estación 9410170 San Diego)
  3. Referencia oficial Acuífero 0201 Tijuana (CONAGUA / LGA 2025)
  4. Estación Piloto Ciudadana Costera (datos verificados de campo, ubicación general)

Uso:
  python generar_mapa_capas.py
"""

from datetime import datetime, timezone
from pathlib import Path
import requests
import folium

# Cabecera HTTP estándar para identificarnos ante las APIs públicas
HEADERS = {
    "User-Agent": "AguaDeGia-OpenScience/1.0 (https://github.com/quecrap/agua-de-gia)"
}

# Caja geográfica (oeste, sur, este, norte) del corredor fronterizo Tijuana–San Diego
BBOX_FRONTERA = "-117.16,32.53,-116.92,32.68"

# Carpeta donde vive este script (el mapa index.html se guarda aquí mismo)
DIR_ACTUAL = Path(__file__).resolve().parent


def obtener_pozos_usgs(limite: int = 30) -> list[dict]:
    """Consulta pozos reales de agua subterránea (site_type_code='GW') en el USGS."""
    url = "https://api.waterdata.usgs.gov/ogcapi/v0/collections/monitoring-locations/items"
    params = {
        "f": "json",
        "bbox": BBOX_FRONTERA,
        "site_type_code": "GW",
        "limit": limite,
    }
    resp = requests.get(url, params=params, headers=HEADERS, timeout=20)
    resp.raise_for_status()

    pozos = []
    for feat in resp.json().get("features", []):
        props = feat.get("properties", {})
        coords = feat.get("geometry", {}).get("coordinates", [])
        if len(coords) < 2:
            continue
        pozos.append({
            "id": props.get("id", "N/A"),
            "nombre": props.get("monitoring_location_name", "Pozo USGS"),
            "lon": coords[0],
            "lat": coords[1],
            "altitud": props.get("altitude", "N/D"),
            "acuifero": props.get("aquifer_name") or props.get("national_aquifer_code") or "Cuenca San Diego–Tijuana",
            "prof_pozo_ft": props.get("well_constructed_depth"),
        })
    return pozos


def obtener_marea_noaa(estacion: str = "9410170") -> dict:
    """Consulta la última lectura de nivel de marea (en metros MLLW) en NOAA San Diego."""
    url = "https://api.tidesandcurrents.noaa.gov/api/prod/datagetter"
    params = {
        "date": "latest",
        "station": estacion,
        "product": "water_level",
        "datum": "MLLW",
        "time_zone": "lst_ldt",
        "units": "metric",
        "format": "json",
    }
    resp = requests.get(url, params=params, headers=HEADERS, timeout=15)
    resp.raise_for_status()
    datos = resp.json().get("data", [])
    if not datos:
        return {"estacion": estacion, "nivel_m": "N/D", "fecha": "N/D"}
    ultimo = datos[-1]
    return {
        "estacion": estacion,
        "nivel_m": ultimo.get("v", "N/D"),
        "fecha": ultimo.get("t", "N/D"),
    }


def construir_mapa(pozos_usgs: list[dict], marea: dict) -> folium.Map:
    """Construye el mapa interactivo con 4 capas encendibles/apagables."""
    # Mapa centrado en la cuenca costera binacional Tijuana–San Diego
    mapa = folium.Map(
        location=[32.535, -117.07],
        zoom_start=12,
        tiles="CartoDB dark_matter",
        control_scale=True,
    )

    # Mapas base adicionales (el usuario puede cambiar entre Oscuro, Calles y Satélite)
    folium.TileLayer("OpenStreetMap", name="Mapa Base: Calles (OSM)").add_to(mapa)
    folium.TileLayer(
        tiles="https://server.arcgisonline.com/ArcGIS/rest/services/World_Imagery/MapServer/tile/{z}/{y}/{x}",
        attr="Esri World Imagery",
        name="Mapa Base: Satélite (Esri)",
    ).add_to(mapa)

    # ── CAPA 1: Pozos USGS (datos reales en vivo) ──────────────────────────
    capa_usgs = folium.FeatureGroup(name="1. Pozos Subterráneos USGS (En Vivo)", show=True)
    for pozo in pozos_usgs:
        prof_txt = (
            f"{float(pozo['prof_pozo_ft']) * 0.3048:.1f} m ({pozo['prof_pozo_ft']} ft)"
            if pozo["prof_pozo_ft"] is not None
            else "No reportada en metadatos"
        )
        site_num = pozo["id"].replace("USGS-", "")
        link_usgs = f"https://waterdata.usgs.gov/monitoring-location/{site_num}/"
        popup_html = (
            f"<div style='font-family:sans-serif;min-width:220px'>"
            f"<h4 style='margin:0 0 6px 0;color:#0ea5e9'>{pozo['nombre']}</h4>"
            f"<b>ID USGS:</b> {pozo['id']}<br>"
            f"<b>Acuífero:</b> {pozo['acuifero']}<br>"
            f"<b>Profundidad pozo:</b> {prof_txt}<br>"
            f"<b>Coordenadas:</b> {pozo['lat']:.4f}, {pozo['lon']:.4f}<br>"
            f"<a href='{link_usgs}' target='_blank'>Ver ficha oficial en USGS →</a>"
            f"</div>"
        )
        folium.CircleMarker(
            location=[pozo["lat"], pozo["lon"]],
            radius=6,
            color="#38bdf8",
            fill=True,
            fill_color="#0284c7",
            fill_opacity=0.85,
            tooltip=f"USGS · {pozo['nombre']}",
            popup=folium.Popup(popup_html, max_width=280),
        ).add_to(capa_usgs)
    capa_usgs.add_to(mapa)

    # ── CAPA 2: Estación Mareográfica NOAA en Vivo ─────────────────────────
    capa_marea = folium.FeatureGroup(name="2. Marea en Vivo NOAA (San Diego)", show=True)
    popup_marea = (
        f"<div style='font-family:sans-serif;min-width:220px'>"
        f"<h4 style='margin:0 0 6px 0;color:#22c55e'>Estación Mareográfica NOAA 9410170</h4>"
        f"<b>Nivel actual (MLLW):</b> {marea['nivel_m']} m<br>"
        f"<b>Hora local lectura:</b> {marea['fecha']}<br>"
        f"<small>Referencia costera para correlación de niveles y salinidad en la cuenca binacional.</small>"
        f"</div>"
    )
    folium.Marker(
        location=[32.7142, -117.1736],
        tooltip=f"NOAA Marea: {marea['nivel_m']} m ({marea['fecha']})",
        popup=folium.Popup(popup_marea, max_width=280),
        icon=folium.Icon(color="green", icon="tint", prefix="fa"),
    ).add_to(capa_marea)
    capa_marea.add_to(mapa)

    # ── CAPA 3: Acuífero 0201 Tijuana (Referencia CONAGUA / LGA 2025) ──────
    capa_conagua = folium.FeatureGroup(name="3. Acuífero 0201 Tijuana (Marco CONAGUA)", show=True)
    poligono_0201_ref = [
        [32.534, -117.124],
        [32.542, -116.920],
        [32.455, -116.920],
        [32.455, -117.124],
    ]
    folium.Polygon(
        locations=poligono_0201_ref,
        color="#f59e0b",
        weight=2,
        dash_array="6, 6",
        fill=True,
        fill_color="#f59e0b",
        fill_opacity=0.08,
        tooltip="Zona de referencia · Acuífero 0201 Tijuana (Veda Tipo III)",
        popup=folium.Popup(
            "<div style='font-family:sans-serif;min-width:240px'>"
            "<h4 style='margin:0 0 6px 0;color:#d97706'>Acuífero 0201 Tijuana (Referencia)</h4>"
            "<b>Estatus legal:</b> Veda Total Tipo III (Decreto DOF 15-may-1965).<br>"
            "<b>Ciencia ciudadana:</b> Respaldada por Art. 1 LGA 2025 (vigilancia hídrica).<br>"
            "<b>Rango TDS reportado (CONAGUA 0201):</b> 600 – 4,900 ppm.<br>"
            "<small>Polígono ilustrativo de referencia; la delimitación jurídica oficial reside en SIGA/CONAGUA.</small>"
            "</div>",
            max_width=300,
        ),
    ).add_to(capa_conagua)
    capa_conagua.add_to(mapa)

    # ── CAPA 4: Estación Piloto Ciudadana (Ubicación Costera Anonimizada) ──
    capa_gia = folium.FeatureGroup(name="4. Agua de Gía · Piloto Costero (Verificado)", show=True)
    popup_gia = (
        "<div style='font-family:sans-serif;min-width:250px'>"
        "<h4 style='margin:0 0 6px 0;color:#ec4899'>Agua de Gía · Estación Piloto 01</h4>"
        "<b>Ubicación:</b> Zona costera Tijuana (coordenada general anonimizada).<br>"
        "<b>Nivel estático medido:</b> ~6.10 m (profundidad total ~7.15 m).<br>"
        "<b>Aforo verificado:</b> ~23 L/h continuos sin abatimiento.<br>"
        "<b>TDS agua cruda:</b> 3,157 – 3,221 ppm (salobre costera).<br>"
        "<b>Respaldo científico de cuenca:</b> USGS Anders et al. (2013) y Tesis CICESE Cabrera Sillas (2023).<br>"
        "<small>Datos de monitoreo ciudadano abierto. No sustituye análisis certificado NOM-127.</small>"
        "</div>"
    )
    folium.Circle(
        location=[32.515, -117.115],
        radius=900,
        color="#ec4899",
        weight=2,
        fill=True,
        fill_color="#ec4899",
        fill_opacity=0.20,
        tooltip="Agua de Gía · Zona Piloto Costera (ubicación general)",
        popup=folium.Popup(popup_gia, max_width=300),
    ).add_to(capa_gia)
    capa_gia.add_to(mapa)

    # Panel flotante de título + última actualización
    ahora_utc = datetime.now(timezone.utc).strftime("%Y-%m-%d %H:%M UTC")
    banner_html = f"""
    <div style="
        position: fixed; top: 12px; left: 54px; z-index: 9999;
        background: rgba(15, 23, 42, 0.90); color: #f8fafc;
        padding: 10px 14px; border-radius: 10px;
        border: 1px solid rgba(56, 189, 248, 0.4);
        font-family: system-ui, sans-serif; max-width: 340px;
        box-shadow: 0 4px 14px rgba(0,0,0,0.4);
    ">
      <div style="font-weight:700;font-size:14px;color:#38bdf8;">
        Agua de Gía · Capas de Agua Subterránea
      </div>
      <div style="font-size:12px;color:#cbd5e1;margin-top:3px;">
        Cuenca Tijuana–San Diego · <b>{len(pozos_usgs)} pozos USGS</b> · Marea NOAA: <b>{marea['nivel_m']} m</b>
      </div>
      <div style="font-size:11px;color:#94a3b8;margin-top:4px;">
        Generado con Python + Folium · {ahora_utc}
      </div>
    </div>
    """
    mapa.get_root().html.add_child(folium.Element(banner_html))

    # Control interactivo para prender/apagar cada capa
    folium.LayerControl(collapsed=False).add_to(mapa)
    return mapa


def main() -> None:
    print("1/3 Consultando pozos subterráneos fronterizos en USGS OGC API...")
    pozos = obtener_pozos_usgs(limite=30)
    print(f"    -> {len(pozos)} pozos obtenidos.")

    print("2/3 Consultando marea en vivo en NOAA (estación 9410170 San Diego)...")
    marea = obtener_marea_noaa()
    print(f"    -> Nivel actual: {marea['nivel_m']} m ({marea['fecha']}).")

    print("3/3 Generando mapa interactivo por capas...")
    mapa = construir_mapa(pozos, marea)
    salida = DIR_ACTUAL / "index.html"
    mapa.save(str(salida))
    print(f"Listo: {salida} ({salida.stat().st_size:,} bytes)")


if __name__ == "__main__":
    main()
