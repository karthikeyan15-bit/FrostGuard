import React, { useEffect, useState } from "react";
import { LocateFixed, MapPin, X } from "lucide-react";
import { api } from "../api";
import { useUiTranslations } from "../i18n";

export const FarmModal = ({
  crops,
  initialLat,
  initialLon,
  initialLocationName,
  language = "en",
  onClose,
  onCreated,
}) => {
  const t = useUiTranslations(language);
  const defaultCrop = crops[0] || {
    id: "tomato",
    name: "Tomato",
    varieties: ["Standard / Local Seed"],
    stages: ["Flowering"],
  };

  const [name, setName] = useState("");
  const [locationName, setLocationName] = useState(initialLocationName);
  const [suggestions, setSuggestions] = useState([]);
  const [showSuggestions, setShowSuggestions] = useState(false);
  const [searchingLoc, setSearchingLoc] = useState(false);
  const [locating, setLocating] = useState(false);
  const [locNotice, setLocNotice] = useState(null);

  const [latitude, setLatitude] = useState(initialLat.toFixed(5));
  const [longitude, setLongitude] = useState(initialLon.toFixed(5));
  const [areaAcres, setAreaAcres] = useState("2.5");
  const [cropId, setCropId] = useState(defaultCrop.id);
  const [variety, setVariety] = useState("Standard / Local Seed");
  const [growthStage, setGrowthStage] = useState(
    defaultCrop.stages.includes("Flowering") ? "Flowering" : defaultCrop.stages[0] || "Flowering"
  );
  const [irrigationType, setIrrigationType] = useState("Drip");
  const [saving, setSaving] = useState(false);
  const [error, setError] = useState(null);

  const activeCrop = crops.find((c) => c.id === cropId) || defaultCrop;
  const cropGroups = crops.reduce((acc, c) => {
    const key = c.sub_category ? `${c.category} — ${c.sub_category}` : c.category || "Crops";
    if (!acc[key]) acc[key] = [];
    acc[key].push(c);
    return acc;
  }, {});

  useEffect(() => {
    const q = locationName.trim();
    if (!showSuggestions || q.length < 2) {
      setSuggestions([]);
      return;
    }
    const timer = window.setTimeout(async () => {
      setSearchingLoc(true);
      try {
        const res = await api.searchLocations(q);
        setSuggestions(res);
      } catch {
        setSuggestions([]);
      } finally {
        setSearchingLoc(false);
      }
    }, 280);
    return () => window.clearTimeout(timer);
  }, [locationName, showSuggestions]);

  const handleUseCurrentLocation = async () => {
    setLocating(true);
    setLocNotice("Detecting your current location...");
    setShowSuggestions(false);

    const applyCoords = async (lat, lon, resolvedName) => {
      setLatitude(lat.toFixed(5));
      setLongitude(lon.toFixed(5));
      try {
        const info = resolvedName
          ? { name: resolvedName }
          : await api.reverseLocation(lat, lon);
        setLocationName(info.name);
        setLocNotice(`Detected: ${info.name}`);
      } catch {
        setLocationName(`${lat.toFixed(4)}, ${lon.toFixed(4)}`);
        setLocNotice(`Coordinates locked: ${lat.toFixed(4)}, ${lon.toFixed(4)}`);
      } finally {
        setLocating(false);
      }
    };

    const fallbackNetwork = async () => {
      try {
        const net = await api.detectLiveLocation();
        await applyCoords(net.latitude, net.longitude, net.name);
      } catch {
        setLocNotice("Could not detect location automatically. Type your village/district below.");
        setLocating(false);
      }
    };

    if (!("geolocation" in navigator)) {
      await fallbackNetwork();
      return;
    }

    navigator.geolocation.getCurrentPosition(
      (pos) => applyCoords(pos.coords.latitude, pos.coords.longitude),
      () => {
        navigator.geolocation.getCurrentPosition(
          (pos2) => applyCoords(pos2.coords.latitude, pos2.coords.longitude),
          () => fallbackNetwork(),
          { enableHighAccuracy: false, timeout: 6000, maximumAge: 60000 }
        );
      },
      { enableHighAccuracy: true, timeout: 6000, maximumAge: 0 }
    );
  };

  const handleCropChange = (newCropId) => {
    setCropId(newCropId);
    const found = crops.find((c) => c.id === newCropId);
    if (found) {
      setVariety("Standard / Local Seed");
      setGrowthStage(found.stages.includes("Flowering") ? "Flowering" : found.stages[0] || "");
    }
  };

  const handleSubmit = async (e) => {
    e.preventDefault();
    setSaving(true);
    setError(null);
    try {
      const farm = await api.createFarm({
        name: name.trim(),
        location_name: locationName.trim(),
        latitude: parseFloat(latitude),
        longitude: parseFloat(longitude),
        area_acres: parseFloat(areaAcres) || 2.5,
        crop_id: cropId,
        variety,
        growth_stage: growthStage,
        irrigation_type: irrigationType,
      });
      onCreated(farm);
    } catch (err) {
      setError(err instanceof Error ? err.message : "Failed to register farm");
    } finally {
      setSaving(false);
    }
  };

  return (
    <div className="modal-backdrop" onClick={onClose}>
      <div className="modal-card" onClick={(e) => e.stopPropagation()}>
        <div className="modal-header">
          <div>
            <h3>{t.modalTitle}</h3>
            <p>{t.modalSub}</p>
          </div>
          <button type="button" className="icon-btn" onClick={onClose}>
            <X size={18} />
          </button>
        </div>

        {error && <div className="error-banner">{error}</div>}

        <form onSubmit={handleSubmit} className="modal-form">
          <label className="field">
            <span>{t.farmPlotName}</span>
            <input
              type="text"
              required
              placeholder={t.farmPlotPlaceholder}
              value={name}
              onChange={(e) => setName(e.target.value)}
            />
          </label>

          <div className="field" style={{ position: "relative" }}>
            <div style={{ display: "flex", justifyContent: "space-between", alignItems: "center", gap: 8 }}>
              <span>{t.villageDistrictLabel}</span>
              <button
                type="button"
                className="btn-map-action primary"
                onClick={handleUseCurrentLocation}
                disabled={locating}
              >
                <LocateFixed size={13} />
                <span>{locating ? t.detectingLabel : t.useCurrentLocationBtn}</span>
              </button>
            </div>
            <div className="input-wrap">
              <MapPin size={15} />
              <input
                type="text"
                required
                placeholder={t.locationInputPlaceholder}
                value={locationName}
                onFocus={() => setShowSuggestions(true)}
                onChange={(e) => {
                  setLocationName(e.target.value);
                  setShowSuggestions(true);
                }}
              />
              {searchingLoc && <span className="search-spinner">...</span>}
            </div>
            {locNotice && (
              <small style={{ color: "var(--frost-dark)", fontWeight: 600, fontSize: 11.5 }}>{locNotice}</small>
            )}
            {showSuggestions && suggestions.length > 0 && (
              <div className="search-dropdown" style={{ top: "100%", marginTop: 4 }}>
                {suggestions.map((loc, idx) => (
                  <button
                    key={`${loc.latitude}-${loc.longitude}-${idx}`}
                    type="button"
                    onClick={() => {
                      setLocationName(loc.name);
                      setLatitude(loc.latitude.toFixed(5));
                      setLongitude(loc.longitude.toFixed(5));
                      setShowSuggestions(false);
                      setSuggestions([]);
                    }}
                  >
                    <strong>{loc.name}</strong>
                    <small>
                      Lat {loc.latitude.toFixed(3)}, Lon {loc.longitude.toFixed(3)}
                    </small>
                  </button>
                ))}
              </div>
            )}
          </div>

          <div className="two-col">
            <label className="field">
              <span>{t.latitudeLabel}</span>
              <input type="number" step="any" required value={latitude} onChange={(e) => setLatitude(e.target.value)} />
            </label>
            <label className="field">
              <span>{t.longitudeLabel}</span>
              <input type="number" step="any" required value={longitude} onChange={(e) => setLongitude(e.target.value)} />
            </label>
          </div>

          <div className="two-col">
            <label className="field">
              <span>{t.cropLabel}</span>
              <select value={cropId} onChange={(e) => handleCropChange(e.target.value)}>
                {Object.entries(cropGroups).map(([groupLabel, items]) => (
                  <optgroup key={groupLabel} label={groupLabel}>
                    {items.map((c) => (
                      <option key={c.id} value={c.id}>
                        {c.name}
                      </option>
                    ))}
                  </optgroup>
                ))}
              </select>
            </label>

            <label className="field">
              <span>{t.currentGrowthStageLabel}</span>
              <select value={growthStage} onChange={(e) => setGrowthStage(e.target.value)}>
                {activeCrop.stages.map((s) => (
                  <option key={s} value={s}>
                    {s}
                  </option>
                ))}
              </select>
            </label>
          </div>

          <div className="three-col">
            <label className="field">
              <span>{t.seedTypeLabel}</span>
              <select value={variety} onChange={(e) => setVariety(e.target.value)}>
                <option value="Standard / Local Seed">Standard / Local Seed</option>
                {activeCrop.varieties.map((v) => (
                  <option key={v} value={v}>
                    {v}
                  </option>
                ))}
              </select>
            </label>
            <label className="field">
              <span>{t.plotAreaLabel}</span>
              <input type="number" step="0.1" min="0.1" value={areaAcres} onChange={(e) => setAreaAcres(e.target.value)} />
            </label>
            <label className="field">
              <span>{t.irrigationMethodLabel}</span>
              <select value={irrigationType} onChange={(e) => setIrrigationType(e.target.value)}>
                <option value="Drip">Drip</option>
                <option value="Sprinkler">Sprinkler</option>
                <option value="Furrow">Furrow / Canal</option>
                <option value="Rainfed">Rainfed</option>
              </select>
            </label>
          </div>

          <div className="modal-actions">
            <button type="button" className="btn-secondary" onClick={onClose}>
              {t.cancelBtn}
            </button>
            <button type="submit" className="btn-primary" disabled={saving}>
              {saving ? t.savingBtn : t.saveFarmBtn}
            </button>
          </div>
        </form>
      </div>
    </div>
  );
};
