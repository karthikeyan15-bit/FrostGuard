import React, { useEffect, useMemo, useRef, useState } from "react";
import { Circle as GCircle, GoogleMap, InfoWindow, Marker as GMarker, useJsApiLoader } from "@react-google-maps/api";
import L from "leaflet";
import { ExternalLink, Layers, LocateFixed, MapPin, Navigation, Search } from "lucide-react";
import { api } from "../api";
import { ALL_INDIA_STATES } from "../data/indiaRegions";
import { useUiTranslations } from "../i18n";

const TILE_URLS = {
  google_hybrid: {
    label: "Google Hybrid",
    url: "https://mt1.google.com/vt/lyrs=y&x={x}&y={y}&z={z}",
    attr: "Map data © Google",
  },
  google_streets: {
    label: "Google Streets",
    url: "https://mt1.google.com/vt/lyrs=m&x={x}&y={y}&z={z}",
    attr: "Map data © Google",
  },
  google_terrain: {
    label: "Google Terrain",
    url: "https://mt1.google.com/vt/lyrs=p&x={x}&y={y}&z={z}",
    attr: "Map data © Google",
  },
  osm: {
    label: "Standard Map",
    url: "https://{s}.tile.openstreetmap.org/{z}/{x}/{y}.png",
    attr: "© OpenStreetMap contributors",
  },
};

function riskColor(level) {
  switch (level) {
    case "CRITICAL":
      return "#dc2626";
    case "HIGH":
      return "#ea580c";
    case "MODERATE":
      return "#d97706";
    case "GUARDED":
      return "#0284c7";
    default:
      return "#0ea5e9";
  }
}

const GoogleJsMapView = ({
  apiKey,
  centerLat,
  centerLon,
  liveGpsLat,
  liveGpsLon,
  farmsOverview,
  assessment,
  assessLoading,
  onSelectLocation,
  onSelectFarm,
  onSdkFallback,
}) => {
  const { isLoaded, loadError } = useJsApiLoader({
    id: "frostguard-google-map",
    googleMapsApiKey: apiKey,
  });
  const [infoFarm, setInfoFarm] = useState(null);
  const [showTargetInfo, setShowTargetInfo] = useState(true);

  useEffect(() => {
    window.gm_authFailure = () => {
      if (onSdkFallback) onSdkFallback();
    };
  }, [onSdkFallback]);

  useEffect(() => {
    if (loadError && onSdkFallback) {
      onSdkFallback();
    }
  }, [loadError, onSdkFallback]);

  if (loadError) {
    return <div className="map-loading">Switching to built-in map layers...</div>;
  }
  if (!isLoaded) {
    return <div className="map-loading">Loading Google Maps...</div>;
  }

  return (
    <GoogleMap
      mapContainerStyle={{ width: "100%", height: "100%" }}
      center={{ lat: centerLat, lng: centerLon }}
      zoom={10}
      options={{
        mapTypeId: "hybrid",
        streetViewControl: false,
        fullscreenControl: true,
        mapTypeControl: true,
        clickableIcons: false,
      }}
      onClick={(e) => {
        if (e.latLng) {
          setInfoFarm(null);
          setShowTargetInfo(true);
          onSelectLocation(e.latLng.lat(), e.latLng.lng());
        }
      }}
    >
      <GMarker
        position={{ lat: centerLat, lng: centerLon }}
        title="Pointed Area"
        onClick={() => setShowTargetInfo(true)}
      />
      <GCircle
        center={{ lat: centerLat, lng: centerLon }}
        radius={1800}
        options={{
          strokeColor: "#414934",
          strokeOpacity: 0.8,
          strokeWeight: 1.5,
          fillColor: "#a4ac85",
          fillOpacity: 0.18,
          clickable: false,
        }}
      />

      {showTargetInfo && (
        <InfoWindow
          position={{ lat: centerLat, lng: centerLon }}
          onCloseClick={() => setShowTargetInfo(false)}
        >
          <div style={{ color: "#0f172a", minWidth: 210, fontFamily: "Plus Jakarta Sans, sans-serif" }}>
            {assessLoading ? (
              <div style={{ fontSize: 12.5, fontWeight: 600 }}>Fetching area weather, soil &amp; risk...</div>
            ) : assessment ? (
              <>
                <strong style={{ fontSize: 13 }}>{assessment.location.name}</strong>
                <div style={{ fontSize: 11.5, color: "#0369a1", fontWeight: 600, marginTop: 2 }}>
                  {assessment.climate.agro_climatic_zone}
                </div>
                <div style={{ fontSize: 12, marginTop: 5 }}>
                  Now: <b>{assessment.climate.current.temperature_c}°C</b> ({assessment.climate.current.condition}) • Low:{" "}
                  <b>{assessment.risk_assessment.forecast_tmin_c}°C</b>
                </div>
                <div style={{ fontSize: 11.5, color: "#475569", marginTop: 3 }}>
                  Soil: {assessment.soil.texture} (pH {assessment.soil.ph})
                </div>
                <div
                  style={{
                    fontSize: 12,
                    fontWeight: 700,
                    marginTop: 4,
                    color: riskColor(assessment.risk_assessment.overall_risk_level),
                  }}
                >
                  {assessment.crop.name}: {assessment.risk_assessment.overall_risk_level} RISK
                </div>
              </>
            ) : (
              <div style={{ fontSize: 12 }}>
                Lat {centerLat.toFixed(4)}, Lon {centerLon.toFixed(4)}
              </div>
            )}
          </div>
        </InfoWindow>
      )}

      {liveGpsLat !== null && liveGpsLon !== null && (
        <GMarker
          position={{ lat: liveGpsLat, lng: liveGpsLon }}
          title="Your Live Location"
          icon={{
            path: window.google.maps.SymbolPath.CIRCLE,
            scale: 9,
            fillColor: "#7e4d22",
            fillOpacity: 1,
            strokeColor: "#FFFFFF",
            strokeWeight: 3,
          }}
        />
      )}

      {farmsOverview.map((item) => {
        const col = riskColor(item.risk_assessment.overall_risk_level);
        return (
          <React.Fragment key={item.farm.id}>
            <GMarker
              position={{ lat: item.farm.latitude, lng: item.farm.longitude }}
              onClick={() => {
                setShowTargetInfo(false);
                setInfoFarm(item);
                onSelectFarm(item.farm.id);
              }}
              icon={{
                path: window.google.maps.SymbolPath.CIRCLE,
                scale: 10,
                fillColor: col,
                fillOpacity: 0.95,
                strokeColor: "#FFFFFF",
                strokeWeight: 2.5,
              }}
            />
            {item.risk_assessment.alert_required && (
              <GCircle
                center={{ lat: item.farm.latitude, lng: item.farm.longitude }}
                radius={2500}
                options={{
                  strokeColor: col,
                  strokeOpacity: 0.85,
                  strokeWeight: 2,
                  fillColor: col,
                  fillOpacity: 0.18,
                  clickable: false,
                }}
              />
            )}
          </React.Fragment>
        );
      })}

      {infoFarm && (
        <InfoWindow
          position={{ lat: infoFarm.farm.latitude, lng: infoFarm.farm.longitude }}
          onCloseClick={() => setInfoFarm(null)}
        >
          <div style={{ color: "#111827", minWidth: 180 }}>
            <strong>{infoFarm.farm.name}</strong>
            <div style={{ fontSize: 12, marginTop: 4 }}>
              {infoFarm.farm.crop_id.toUpperCase()} • {infoFarm.farm.growth_stage}
            </div>
            <div style={{ fontSize: 12, marginTop: 4 }}>
              Now: {infoFarm.current_weather.temperature_c}°C | Low: {infoFarm.risk_assessment.forecast_tmin_c}°C
            </div>
            <div style={{ fontSize: 12, fontWeight: 700, color: riskColor(infoFarm.risk_assessment.overall_risk_level) }}>
              Risk: {infoFarm.risk_assessment.overall_risk_level}
            </div>
          </div>
        </InfoWindow>
      )}
    </GoogleMap>
  );
};

export const FrostGuardMap = (props) => {
  const {
    centerLat,
    centerLon,
    liveGpsLat,
    liveGpsLon,
    gpsLoading,
    farmsOverview,
    selectedFarmId,
    assessment,
    assessLoading,
    onSelectLocation,
    onSelectFarm,
    onRequestLiveGps,
    language = "en",
  } = props;
  const t = useUiTranslations(language);

  const activeGoogleKey = (import.meta.env.VITE_GOOGLE_MAPS_API_KEY || "").trim();
  const [sdkFailed, setSdkFailed] = useState(false);
  const [tileKind, setTileKind] = useState("google_hybrid");

  const [searchQuery, setSearchQuery] = useState("");
  const [searchResults, setSearchResults] = useState([]);
  const [searching, setSearching] = useState(false);

  const mapContainerRef = useRef(null);
  const leafletMapRef = useRef(null);
  const tileLayerRef = useRef(null);
  const markersLayerRef = useRef(null);

  const useOfficialGoogleSdk = Boolean(activeGoogleKey) && !sdkFailed;

  useEffect(() => {
    const q = searchQuery.trim();
    if (q.length < 2) {
      setSearchResults([]);
      return;
    }
    const timer = window.setTimeout(async () => {
      setSearching(true);
      try {
        const res = await api.searchLocations(q);
        setSearchResults(res);
      } catch {
        setSearchResults([]);
      } finally {
        setSearching(false);
      }
    }, 280);
    return () => window.clearTimeout(timer);
  }, [searchQuery]);

  useEffect(() => {
    if (useOfficialGoogleSdk || !mapContainerRef.current) return;
    if (leafletMapRef.current) return;

    const map = L.map(mapContainerRef.current, {
      center: [centerLat, centerLon],
      zoom: 10,
      zoomControl: true,
    });

    const cfg = TILE_URLS[tileKind];
    const layer = L.tileLayer(cfg.url, {
      attribution: cfg.attr,
      maxZoom: 20,
    }).addTo(map);

    const markersGroup = L.layerGroup().addTo(map);

    map.on("click", (e) => {
      onSelectLocation(e.latlng.lat, e.latlng.lng);
    });

    leafletMapRef.current = map;
    tileLayerRef.current = layer;
    markersLayerRef.current = markersGroup;

    return () => {
      map.remove();
      leafletMapRef.current = null;
      tileLayerRef.current = null;
      markersLayerRef.current = null;
    };
  }, [useOfficialGoogleSdk]);

  useEffect(() => {
    if (useOfficialGoogleSdk || !leafletMapRef.current) return;
    if (tileLayerRef.current) {
      leafletMapRef.current.removeLayer(tileLayerRef.current);
    }
    const cfg = TILE_URLS[tileKind];
    tileLayerRef.current = L.tileLayer(cfg.url, {
      attribution: cfg.attr,
      maxZoom: 20,
    }).addTo(leafletMapRef.current);
  }, [tileKind, useOfficialGoogleSdk]);

  useEffect(() => {
    if (useOfficialGoogleSdk || !leafletMapRef.current) return;
    leafletMapRef.current.setView([centerLat, centerLon], Math.max(leafletMapRef.current.getZoom(), 10), {
      animate: true,
    });
  }, [centerLat, centerLon, useOfficialGoogleSdk]);

  useEffect(() => {
    if (useOfficialGoogleSdk || !markersLayerRef.current) return;
    const group = markersLayerRef.current;
    group.clearLayers();

    L.circle([centerLat, centerLon], {
      radius: 1800,
      color: "#414934",
      weight: 1.5,
      fillColor: "#a4ac85",
      fillOpacity: 0.18,
    }).addTo(group);

    const targetPopupHtml = assessLoading
      ? `<div style="font-size:12px;font-weight:600;">Fetching area details...</div>`
      : assessment
      ? `<div style="font-family: Plus Jakarta Sans, sans-serif; min-width:190px;">
           <div style="font-weight:700;font-size:13px;color:#343d28;">${assessment.location.name}</div>
           <div style="font-size:11.5px;color:#666d4c;font-weight:600;">${assessment.climate.agro_climatic_zone}</div>
           <div style="font-size:12px;margin-top:4px;">Now: <b>${assessment.climate.current.temperature_c}°C</b> | Low: <b>${assessment.risk_assessment.forecast_tmin_c}°C</b></div>
           <div style="font-size:11.5px;color:#7e4d22;">Soil: ${assessment.soil.texture} (pH ${assessment.soil.ph})</div>
         </div>`
      : `Pointed Location (${centerLat.toFixed(4)}, ${centerLon.toFixed(4)})`;

    L.circleMarker([centerLat, centerLon], {
      radius: 8,
      color: "#FFFFFF",
      weight: 2.5,
      fillColor: "#343d28",
      fillOpacity: 1,
    })
      .bindPopup(targetPopupHtml)
      .addTo(group);

    if (liveGpsLat !== null && liveGpsLon !== null) {
      L.circleMarker([liveGpsLat, liveGpsLon], {
        radius: 9,
        color: "#FFFFFF",
        weight: 3,
        fillColor: "#7e4d22",
        fillOpacity: 1,
      })
        .bindTooltip("Your Live Location", { direction: "top" })
        .addTo(group);
    }

    farmsOverview.forEach((item) => {
      const col = riskColor(item.risk_assessment.overall_risk_level);
      const isSelected = item.farm.id === selectedFarmId;

      if (item.risk_assessment.alert_required) {
        L.circle([item.farm.latitude, item.farm.longitude], {
          radius: 2600,
          color: col,
          weight: 2,
          fillColor: col,
          fillOpacity: 0.18,
          dashArray: "5, 5",
        }).addTo(group);
      }

      const marker = L.circleMarker([item.farm.latitude, item.farm.longitude], {
        radius: isSelected ? 11 : 9,
        color: "#FFFFFF",
        weight: isSelected ? 3 : 2,
        fillColor: col,
        fillOpacity: 0.95,
      });

      marker.bindPopup(
        `<div style="font-family: Plus Jakarta Sans, sans-serif; min-width: 190px;">
          <div style="font-weight:700; font-size:13px; color:#0f172a;">${item.farm.name}</div>
          <div style="font-size:12px; color:#475569; margin: 2px 0 6px;">${item.farm.location_name}</div>
          <div style="font-size:12px;">Crop: <b>${item.farm.crop_id}</b> (${item.farm.growth_stage})</div>
          <div style="font-size:12px;">Now: <b>${item.current_weather.temperature_c}°C</b> | Low: <b>${item.risk_assessment.forecast_tmin_c}°C</b></div>
          <div style="font-size:12px; margin-top:4px; font-weight:700; color:${col};">
            Risk: ${item.risk_assessment.overall_risk_level}
          </div>
        </div>`
      );
      marker.on("click", () => {
        onSelectFarm(item.farm.id);
      });
      marker.addTo(group);
    });
  }, [centerLat, centerLon, liveGpsLat, liveGpsLon, farmsOverview, selectedFarmId, assessment, assessLoading, useOfficialGoogleSdk]);

  const googleMapsExternalUrl = useMemo(
    () => `https://www.google.com/maps/search/?api=1&query=${centerLat.toFixed(5)},${centerLon.toFixed(5)}`,
    [centerLat, centerLon]
  );

  return (
    <div className="map-card">
      <div className="map-toolbar">
        <div className="map-toolbar-left">
          <div className="search-india-wrap">
            <Search size={14} />
            <input
              type="text"
              placeholder={t.searchIndiaPlaceholder}
              value={searchQuery}
              onChange={(e) => setSearchQuery(e.target.value)}
            />
            {searching && <span className="search-spinner">...</span>}
            {searchResults.length > 0 && (
              <div className="search-dropdown">
                {searchResults.map((loc, idx) => (
                  <button
                    key={`${loc.latitude}-${loc.longitude}-${idx}`}
                    type="button"
                    onClick={() => {
                      onSelectLocation(loc.latitude, loc.longitude, loc.name);
                      setSearchQuery("");
                      setSearchResults([]);
                    }}
                  >
                    <strong>{loc.name}</strong>
                    <small>
                      {loc.latitude.toFixed(3)}, {loc.longitude.toFixed(3)}
                    </small>
                  </button>
                ))}
              </div>
            )}
          </div>

          <button type="button" className="btn-map-action primary" onClick={onRequestLiveGps} disabled={gpsLoading}>
            <LocateFixed size={15} />
            <span>{gpsLoading ? t.locating : t.useMyLiveGps}</span>
          </button>
        </div>

        <div className="map-toolbar-right">
          <select
            className="preset-select"
            value=""
            onChange={(e) => {
              const p = ALL_INDIA_STATES.find((x) => x.state === e.target.value);
              if (p) onSelectLocation(p.lat, p.lon, p.state);
            }}
          >
            <option value="">{t.allStatesOption}</option>
            {ALL_INDIA_STATES.map((p) => (
              <option key={p.state} value={p.state}>
                {p.state} ({p.kind})
              </option>
            ))}
          </select>

          {!useOfficialGoogleSdk && (
            <div className="layer-switch">
              <Layers size={14} />
              <select
                value={tileKind}
                onChange={(e) => setTileKind(e.target.value)}
                aria-label="Map layer"
              >
                {Object.entries(TILE_URLS).map(([k, v]) => (
                  <option key={k} value={k}>
                    {v.label}
                  </option>
                ))}
              </select>
            </div>
          )}

          <a
            href={googleMapsExternalUrl}
            target="_blank"
            rel="noreferrer"
            className="btn-map-action"
            title={t.openGoogleMaps}
          >
            <ExternalLink size={14} />
            <span>{t.openGoogleMaps}</span>
          </a>
        </div>
      </div>

      <div className="map-viewport">
        {useOfficialGoogleSdk ? (
          <GoogleJsMapView {...props} apiKey={activeGoogleKey} onSdkFallback={() => setSdkFailed(true)} />
        ) : (
          <div ref={mapContainerRef} style={{ width: "100%", height: "100%" }} />
        )}
        <div className="map-overlay-hint">
          <Navigation size={13} />
          <span>{t.mapHint}</span>
        </div>
      </div>

      {/* Live Pointed Area Details Strip */}
      <div className="map-area-footer">
        <MapPin size={14} />
        {assessLoading ? (
          <span>Fetching details for ({centerLat.toFixed(4)}, {centerLon.toFixed(4)})...</span>
        ) : assessment ? (
          <span>
            <strong>{assessment.location.name}</strong> • {assessment.climate.agro_climatic_zone}
            {assessment.climate.elevation_m != null ? ` • Elev ${Math.round(assessment.climate.elevation_m)}m` : ""} •{" "}
            {assessment.climate.current.temperature_c}°C ({assessment.climate.current.condition}) •{" "}
            {assessment.soil.texture} (pH {assessment.soil.ph})
          </span>
        ) : (
          <span>
            Pointed coordinates: {centerLat.toFixed(4)}, {centerLon.toFixed(4)}
          </span>
        )}
      </div>
    </div>
  );
};
