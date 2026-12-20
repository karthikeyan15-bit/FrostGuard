import React, { useCallback, useEffect, useRef, useState } from "react";
import {
  Activity,
  AlertTriangle,
  Bell,
  BellRing,
  Bot,
  CheckCircle2,
  CloudSun,
  Droplets,
  Globe,
  Home as HomeIcon,
  Layers,
  LogOut,
  MapPin,
  Plus,
  RefreshCw,
  ShieldAlert,
  Snowflake,
  Sprout,
  ThermometerSnowflake,
  Trash2,
  User as UserIcon,
} from "lucide-react";
import {
  Area,
  AreaChart,
  CartesianGrid,
  ReferenceLine,
  ResponsiveContainer,
  Tooltip,
  XAxis,
  YAxis,
} from "recharts";
import { api, setToken } from "./api";
import { AdvisorPanel } from "./components/AdvisorPanel";
import { AuthPage } from "./components/AuthPage";
import { FarmModal } from "./components/FarmModal";
import { FrostGuardMap } from "./components/FrostGuardMap";
import { HomePage } from "./components/HomePage";
import { RemedyPanel } from "./components/RemedyPanel";
import { ALL_INDIA_STATES } from "./data/indiaRegions";
import { INDIAN_LANGUAGES, useUiTranslations } from "./i18n";

export function App() {
  const [user, setUser] = useState(null);
  const [authChecking, setAuthChecking] = useState(true);
  const [language, setLanguage] = useState(() => localStorage.getItem("fg_lang") || "en");
  const [tab, setTab] = useState("overview");
  const t = useUiTranslations(language);
  const languageRef = useRef(language);
  const rawAssessmentRef = useRef(null);

  const [crops, setCrops] = useState([]);
  const [farms, setFarms] = useState([]);
  const [farmsOverview, setFarmsOverview] = useState([]);
  const [alerts, setAlerts] = useState([]);
  const [history, setHistory] = useState([]);

  const [targetLat, setTargetLat] = useState(19.9975);
  const [targetLon, setTargetLon] = useState(73.7898);
  const [targetLabel, setTargetLabel] = useState("Nashik, Maharashtra");
  const [selectedCropId, setSelectedCropId] = useState("tomato");
  const [selectedStage, setSelectedStage] = useState("Flowering");
  const [selectedFarmId, setSelectedFarmId] = useState(null);

  const [liveGpsLat, setLiveGpsLat] = useState(null);
  const [liveGpsLon, setLiveGpsLon] = useState(null);
  const [gpsLoading, setGpsLoading] = useState(false);
  const [gpsNotice, setGpsNotice] = useState(null);

  const [assessment, setAssessment] = useState(null);
  const [assessLoading, setAssessLoading] = useState(false);
  const [showFarmModal, setShowFarmModal] = useState(false);
  const [advisorPrompt, setAdvisorPrompt] = useState(null);
  const [chatMessages, setChatMessages] = useState([]);
  const [chatSessionKey, setChatSessionKey] = useState(() => Date.now());
  const [chatbotOpen, setChatbotOpen] = useState(false);
  const [clearingHistory, setClearingHistory] = useState(false);
  const [alertsEnabled, setAlertsEnabled] = useState(() => {
    try {
      const saved = localStorage.getItem("fg_alerts_enabled") === "true";
      const granted = typeof Notification !== "undefined" && Notification.permission === "granted";
      return saved || granted;
    } catch {
      return false;
    }
  });
  const [alertFeedback, setAlertFeedback] = useState(null);

  const handleEnableAlerts = useCallback(async () => {
    try {
      localStorage.setItem("fg_alerts_enabled", "true");
    } catch {
      // ignore storage errors
    }
    setAlertsEnabled(true);

    if (typeof Notification === "undefined") {
      setAlertFeedback(t.alertsEnabledNotice || "In-app frost & cold-stress alerts enabled.");
      window.setTimeout(() => setAlertFeedback(null), 5000);
      return;
    }

    let perm = Notification.permission;
    if (perm === "default") {
      try {
        perm = await Notification.requestPermission();
      } catch {
        perm = Notification.permission;
      }
    }

    if (perm === "granted") {
      try {
        new Notification("FrostGuard Cold-Stress Alerts Active", {
          body: `Monitoring ${targetLabel} (${selectedCropId} • ${selectedStage}) for cold waves and radiative frost.`,
        });
      } catch {
        // ignore constrained webview Notification constructor errors
      }
      setAlertFeedback(t.alertsEnabledNotice || "Alerts enabled for your live location & registered farms.");
    } else {
      setAlertFeedback(t.alertsBlockedNotice || "In-app alerts enabled! Allow browser notifications in site settings for desktop popups.");
    }
    window.setTimeout(() => setAlertFeedback(null), 6000);
  }, [selectedCropId, selectedStage, t.alertsBlockedNotice, t.alertsEnabledNotice, targetLabel]);

  useEffect(() => {
    // Always start each app visit with a clean chat session (no stored chat history carried over)
    setChatMessages([]);
    setChatSessionKey(Date.now());
    try {
      Object.keys(localStorage).forEach((k) => {
        if (k.startsWith("fg_chat")) localStorage.removeItem(k);
      });
    } catch {
      // ignore
    }

    const token = localStorage.getItem("frostguard_token");
    if (!token) {
      setAuthChecking(false);
      return;
    }
    api
      .me()
      .then((u) => {
        setUser(u);
        if (u.preferred_language) {
          setLanguage(u.preferred_language);
          localStorage.setItem("fg_lang", u.preferred_language);
        }
      })
      .catch(() => setToken(null))
      .finally(() => setAuthChecking(false));
  }, []);

  const handleLanguageChange = useCallback(
    async (nextLang) => {
      setLanguage(nextLang);
      localStorage.setItem("fg_lang", nextLang);
      if (user) {
        try {
          await api.updateLanguage(nextLang);
        } catch {
          // ignore
        }
      }
    },
    [user]
  );

  const runAssessment = useCallback(
    async (
      lat,
      lon,
      cropId,
      stage,
      locName,
      farmId,
      saveHistory = true,
      isUserLiveLocation = false
    ) => {
      setAssessLoading(true);
      try {
        const resEn = await api.assessLocation({
          latitude: lat,
          longitude: lon,
          crop_id: cropId,
          growth_stage: stage,
          location_name: locName,
          farm_id: farmId || undefined,
          is_user_live_location: isUserLiveLocation,
          save_history: saveHistory,
          language: "en",
        });
        rawAssessmentRef.current = resEn;
        const activeLang = languageRef.current || "en";
        const localized =
          activeLang === "en" ? resEn : await api.translateAssessment(resEn, activeLang);
        setAssessment(localized);
        setTargetLabel(localized.location.name);

        if (
          localized.risk_assessment.alert_required &&
          (farmId || isUserLiveLocation) &&
          "Notification" in window &&
          Notification.permission === "granted"
        ) {
          new Notification(`FrostGuard ${localized.risk_assessment.overall_risk_level}`, {
            body: `${localized.crop.name} (${localized.crop.selected_stage}) - ${localized.location.name}: ${localized.risk_assessment.forecast_tmin_c}°C`,
          });
        }

        const [newAlerts, newHistory] = await Promise.all([
          api.listAlerts(activeLang),
          api.listRiskHistory(),
        ]);
        setAlerts(newAlerts);
        setHistory(newHistory);
      } catch (err) {
        console.error("Assessment error:", err);
      } finally {
        setAssessLoading(false);
      }
    },
    []
  );

  const detectLiveCoords = useCallback(() => {
    return new Promise((resolve) => {
      const fallbackNetwork = async () => {
        try {
          const net = await api.detectLiveLocation();
          resolve({ lat: net.latitude, lon: net.longitude, label: net.name, source: "network" });
        } catch {
          resolve(null);
        }
      };

      if (!("geolocation" in navigator)) {
        fallbackNetwork();
        return;
      }

      navigator.geolocation.getCurrentPosition(
        async (pos) => {
          const lat = pos.coords.latitude;
          const lon = pos.coords.longitude;
          try {
            const rev = await api.reverseLocation(lat, lon);
            resolve({ lat, lon, label: rev.name, source: "gps" });
          } catch {
            resolve({ lat, lon, label: undefined, source: "gps" });
          }
        },
        () => {
          navigator.geolocation.getCurrentPosition(
            async (pos2) => {
              const lat = pos2.coords.latitude;
              const lon = pos2.coords.longitude;
              try {
                const rev = await api.reverseLocation(lat, lon);
                resolve({ lat, lon, label: rev.name, source: "gps" });
              } catch {
                resolve({ lat, lon, label: undefined, source: "gps" });
              }
            },
            () => {
              fallbackNetwork();
            },
            { enableHighAccuracy: false, timeout: 5000, maximumAge: 60000 }
          );
        },
        { enableHighAccuracy: true, timeout: 5000, maximumAge: 0 }
      );
    });
  }, []);

  const requestLiveGps = useCallback(async () => {
    setGpsLoading(true);
    setGpsNotice("Detecting your live location...");
    const loc = await detectLiveCoords();
    if (!loc) {
      setGpsNotice("Could not detect GPS automatically. Search your village/district or click the map.");
      setGpsLoading(false);
      return;
    }
    setLiveGpsLat(loc.lat);
    setLiveGpsLon(loc.lon);
    setTargetLat(loc.lat);
    setTargetLon(loc.lon);
    setSelectedFarmId(null);
    setGpsNotice(
      loc.source === "gps"
        ? `Live GPS: ${loc.label || `${loc.lat.toFixed(4)}, ${loc.lon.toFixed(4)}`}`
        : `Live location: ${loc.label}`
    );
    setGpsLoading(false);
    await runAssessment(loc.lat, loc.lon, selectedCropId, selectedStage, loc.label, null, true, true);
  }, [detectLiveCoords, runAssessment, selectedCropId, selectedStage]);

  const bootstrapWorkspace = useCallback(
    async (activeUser) => {
      try {
        const [cropList, farmList, overview, alertList, histList, liveLoc] = await Promise.all([
          api.listCrops(),
          api.listFarms(),
          api.farmsOverview(),
          api.listAlerts(languageRef.current),
          api.listRiskHistory(),
          detectLiveCoords(),
        ]);
        setCrops(cropList);
        setFarms(farmList);
        setFarmsOverview(overview);
        setAlerts(alertList);
        setHistory(histList);

        if (liveLoc) {
          setLiveGpsLat(liveLoc.lat);
          setLiveGpsLon(liveLoc.lon);
        }

        // Only if the user has already registered a farm, show their registered farm location
        if (farmList.length > 0) {
          const first = farmList[0];
          setSelectedFarmId(first.id);
          setTargetLat(first.latitude);
          setTargetLon(first.longitude);
          setTargetLabel(first.location_name);
          setSelectedCropId(first.crop_id);
          setSelectedStage(first.growth_stage);
          setGpsNotice(`Registered farm: ${first.name}`);
          await runAssessment(
            first.latitude,
            first.longitude,
            first.crop_id,
            first.growth_stage,
            first.location_name,
            first.id,
            false,
            false
          );
          return;
        }

        // Otherwise, point the application directly where the user currently is
        if (liveLoc) {
          setTargetLat(liveLoc.lat);
          setTargetLon(liveLoc.lon);
          if (liveLoc.label) setTargetLabel(liveLoc.label);
          setGpsNotice(
            liveLoc.source === "gps"
              ? `Live GPS: ${liveLoc.label || `${liveLoc.lat.toFixed(4)}, ${liveLoc.lon.toFixed(4)}`}`
              : `Live location: ${liveLoc.label}`
          );
          await runAssessment(liveLoc.lat, liveLoc.lon, "tomato", "Flowering", liveLoc.label, null, false, true);
          return;
        }

        const userDistrict = activeUser && activeUser.district;
        if (userDistrict) {
          const preset = ALL_INDIA_STATES.find((p) =>
            userDistrict.toLowerCase().includes(p.state.toLowerCase())
          );
          if (preset) {
            setTargetLat(preset.lat);
            setTargetLon(preset.lon);
            setTargetLabel(preset.state);
            await runAssessment(preset.lat, preset.lon, "tomato", "Flowering", preset.state, null, false);
            return;
          }
        }

        await runAssessment(19.9975, 73.7898, "tomato", "Flowering", "Nashik, Maharashtra", null, false);
      } catch (err) {
        console.error("Bootstrap error:", err);
      }
    },
    [detectLiveCoords, runAssessment]
  );

  useEffect(() => {
    if (user) {
      bootstrapWorkspace(user);
    }
  }, [user, bootstrapWorkspace]);

  useEffect(() => {
    languageRef.current = language;
    let cancelled = false;

    if (rawAssessmentRef.current) {
      if (language === "en") {
        setAssessment(rawAssessmentRef.current);
      } else {
        api
          .translateAssessment(rawAssessmentRef.current, language)
          .then((translated) => {
            if (!cancelled) setAssessment(translated);
          })
          .catch(() => {
            // keep existing assessment on transient network error
          });
      }
    }

    if (user) {
      api
        .listAlerts(language)
        .then((nextAlerts) => {
          if (!cancelled) setAlerts(nextAlerts);
        })
        .catch(() => {
          // ignore
        });
    }

    return () => {
      cancelled = true;
    };
  }, [language, user]);

  const handleSelectMapLocation = (lat, lon, label) => {
    setSelectedFarmId(null);
    setTargetLat(lat);
    setTargetLon(lon);
    setTargetLabel(label || `${lat.toFixed(4)}, ${lon.toFixed(4)}`);
    setGpsNotice("Fetching weather, soil & risk details for pointed area...");
    runAssessment(lat, lon, selectedCropId, selectedStage, label, null, true).then(() => {
      setGpsNotice(null);
    });
  };

  const handleSelectFarm = (farmId) => {
    const farm = farms.find((f) => f.id === farmId);
    if (!farm) return;
    setSelectedFarmId(farm.id);
    setTargetLat(farm.latitude);
    setTargetLon(farm.longitude);
    setTargetLabel(farm.location_name);
    setSelectedCropId(farm.crop_id);
    setSelectedStage(farm.growth_stage);
    runAssessment(farm.latitude, farm.longitude, farm.crop_id, farm.growth_stage, farm.location_name, farm.id, true);
  };

  const handleSignOut = () => {
    setToken(null);
    setUser(null);
    rawAssessmentRef.current = null;
    setAssessment(null);
    setChatMessages([]);
    setAdvisorPrompt(null);
    setChatbotOpen(false);
    setChatSessionKey(Date.now());
  };

  if (authChecking) {
    return <div style={{ padding: 48, textAlign: "center" }}>{t.loadingApp}</div>;
  }

  if (!user) {
    return (
      <AuthPage
        language={language}
        onLanguageChange={handleLanguageChange}
        onAuthSuccess={(u) => {
          setChatMessages([]);
          setAdvisorPrompt(null);
          setChatbotOpen(false);
          setChatSessionKey(Date.now());
          setUser(u);
          if (u.preferred_language) {
            setLanguage(u.preferred_language);
            localStorage.setItem("fg_lang", u.preferred_language);
          }
        }}
      />
    );
  }

  const activeCropObj = crops.find((c) => c.id === selectedCropId);
  const availableStages = (activeCropObj && activeCropObj.stages) || ["Seedling", "Vegetative", "Flowering", "Fruiting"];
  const cropGroups = crops.reduce((acc, c) => {
    const key = c.sub_category ? `${c.category} — ${c.sub_category}` : c.category || "Crops";
    if (!acc[key]) acc[key] = [];
    acc[key].push(c);
    return acc;
  }, {});
  const unreadAlerts = alerts.filter((a) => !a.acknowledged).length;

  const hourlyChartData = ((assessment && assessment.climate && assessment.climate.hourly_forecast) || [])
    .slice(0, 24)
    .map((h) => ({
      time: h.time.slice(11, 16),
      temp: Number(h.temperature_c.toFixed(1)),
      dew: Number(h.dew_point_c.toFixed(1)),
      soil: Number(h.soil_temp_0cm.toFixed(1)),
    }));

  const stressThreshold =
    (assessment && assessment.risk_assessment && assessment.risk_assessment.crop_thresholds_c.stress_c) ?? 13.0;
  const riskLevel = (assessment && assessment.risk_assessment && assessment.risk_assessment.overall_risk_level) || "LOW";
  const shortLocation = assessment ? assessment.location.name.split(",")[0] : targetLabel.split(",")[0];

  return (
    <div className="app-shell">
      <header className="topbar">
        <div className="topbar-brand">
          <div className="topbar-logo">
            <Snowflake size={20} />
          </div>
          <div>
            <strong>FrostGuard</strong>
            <small>{t.tagline}</small>
          </div>
        </div>

        <nav className="topbar-nav">
          <button type="button" className={tab === "home" ? "active" : ""} onClick={() => setTab("home")}>
            <HomeIcon size={15} />
            <span>{t.home}</span>
          </button>
          <button type="button" className={tab === "overview" ? "active" : ""} onClick={() => setTab("overview")}>
            <MapPin size={15} />
            <span>{t.liveMap}</span>
          </button>
          <button type="button" className={tab === "farms" ? "active" : ""} onClick={() => setTab("farms")}>
            <Layers size={15} />
            <span>{t.myFarms} ({farms.length})</span>
          </button>
          <button type="button" className={tab === "alerts" ? "active" : ""} onClick={() => setTab("alerts")}>
            <Bell size={15} />
            <span>{t.alertsHistory}</span>
            {unreadAlerts > 0 && <span className="badge-count">{unreadAlerts}</span>}
          </button>
          <button type="button" className={tab === "advisor" ? "active" : ""} onClick={() => setTab("advisor")}>
            <Activity size={15} />
            <span>{t.aiAdvisor}</span>
          </button>
          <button type="button" className={tab === "profile" ? "active" : ""} onClick={() => setTab("profile")}>
            <UserIcon size={15} />
            <span>{t.profileTab || "Profile"}</span>
          </button>
        </nav>

        <div className="topbar-actions">
          <div className="live-pill" title="Active weather & risk coordinates">
            <Snowflake size={13} />
            <span>
              {shortLocation} • {assessment ? `${assessment.climate.current.temperature_c}°C` : "..."}
            </span>
          </div>

          <div className="lang-picker">
            <Globe size={14} />
            <select
              aria-label="Language"
              value={language}
              onChange={(e) => handleLanguageChange(e.target.value)}
            >
              {INDIAN_LANGUAGES.map((l) => (
                <option key={l.code} value={l.code}>
                  {l.native} ({l.label})
                </option>
              ))}
            </select>
          </div>

          <button type="button" className="btn-secondary" onClick={handleSignOut}>
            <LogOut size={14} />
            <span>{t.signOut}</span>
          </button>
        </div>
      </header>

      <main className="main-content">
        {alertFeedback && tab === "overview" && (
          <div className="alert-toast view-transition" role="status">
            <BellRing size={15} />
            <span>{alertFeedback}</span>
          </div>
        )}

        {tab === "home" && (
          <div key="tab-home" className="view-transition">
            <HomePage
              isAuthenticated
              language={language}
              onOpenMap={() => setTab("overview")}
              onOpenRegisterFarm={() => setShowFarmModal(true)}
            />
          </div>
        )}

        {tab === "overview" && (
          <div key="tab-overview" className="view-transition" style={{ display: "grid", gap: 18 }}>
            {assessment && (
              <div className={`alert-strip ${riskLevel}`}>
                <div style={{ display: "flex", alignItems: "center", gap: 12 }}>
                  <div className="alert-strip-icon">
                    {assessment.risk_assessment.alert_required ? <AlertTriangle size={18} /> : <CheckCircle2 size={18} />}
                  </div>
                  <div>
                    <div style={{ display: "flex", alignItems: "center", gap: 8, flexWrap: "wrap" }}>
                      <strong style={{ fontSize: 15 }}>
                        {assessment.crop.name} ({assessment.crop.selected_stage}) • {shortLocation}
                      </strong>
                      <span className={`risk-badge ${riskLevel}`}>{riskLevel} {t.riskWord}</span>
                    </div>
                    <div style={{ fontSize: 13, marginTop: 2 }}>{assessment.risk_assessment.reasons[0]}</div>
                  </div>
                </div>
                <div style={{ display: "flex", gap: 8, flexShrink: 0, alignItems: "center", flexWrap: "wrap" }}>
                  <button
                    type="button"
                    className={alertsEnabled ? "btn-secondary active-alert-btn" : "btn-secondary"}
                    onClick={handleEnableAlerts}
                    title={alertFeedback || undefined}
                  >
                    {alertsEnabled ? <BellRing size={14} /> : <Bell size={14} />}
                    <span>{alertsEnabled ? t.alertsActive || "Alerts Active" : t.enableAlerts}</span>
                  </button>
                  <button type="button" className="btn-primary" onClick={() => setShowFarmModal(true)}>
                    <Plus size={15} />
                    <span>{t.registerFarm}</span>
                  </button>
                </div>
              </div>
            )}

            <div className="control-bar">
              <div className="control-group">
                <span style={{ fontSize: 12, fontWeight: 700, color: "var(--muted)" }}>{t.fieldCropLabel}</span>
                <select
                  value={selectedFarmId || ""}
                  onChange={(e) => {
                    if (e.target.value) handleSelectFarm(e.target.value);
                  }}
                >
                  <option value="">{t.mapLiveLocOption}</option>
                  {farms.map((f) => (
                    <option key={f.id} value={f.id}>
                      {f.name} ({f.location_name})
                    </option>
                  ))}
                </select>

                <select
                  value={selectedCropId}
                  onChange={(e) => {
                    const cid = e.target.value;
                    setSelectedCropId(cid);
                    const c = crops.find((x) => x.id === cid);
                    const nextStage = (c && c.stages[0]) || "Flowering";
                    setSelectedStage(nextStage);
                    runAssessment(targetLat, targetLon, cid, nextStage, targetLabel, selectedFarmId, false);
                  }}
                >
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

                <select
                  value={selectedStage}
                  onChange={(e) => {
                    const st = e.target.value;
                    setSelectedStage(st);
                    runAssessment(targetLat, targetLon, selectedCropId, st, targetLabel, selectedFarmId, false);
                  }}
                >
                  {availableStages.map((st) => (
                    <option key={st} value={st}>
                      {t.stagePrefix}: {st}
                    </option>
                  ))}
                </select>
              </div>

              <div className="control-group">
                {gpsNotice && <span style={{ fontSize: 12, color: "var(--frost-dark)", fontWeight: 600 }}>{gpsNotice}</span>}
                <button
                  type="button"
                  className="btn-secondary"
                  disabled={assessLoading}
                  onClick={() =>
                    runAssessment(
                      targetLat,
                      targetLon,
                      selectedCropId,
                      selectedStage,
                      targetLabel,
                      selectedFarmId,
                      true,
                      !selectedFarmId && liveGpsLat !== null && Math.abs(targetLat - liveGpsLat) < 0.01 && Math.abs(targetLon - liveGpsLon) < 0.01
                    )
                  }
                >
                  <RefreshCw size={14} className={assessLoading ? "spin" : ""} />
                  <span>{assessLoading ? t.refreshing : t.refreshLog}</span>
                </button>
              </div>
            </div>

            <div className="overview-top-grid">
              <FrostGuardMap
                centerLat={targetLat}
                centerLon={targetLon}
                liveGpsLat={liveGpsLat}
                liveGpsLon={liveGpsLon}
                gpsLoading={gpsLoading}
                farmsOverview={farmsOverview}
                selectedFarmId={selectedFarmId}
                assessment={assessment}
                assessLoading={assessLoading}
                language={language}
                onSelectLocation={handleSelectMapLocation}
                onSelectFarm={handleSelectFarm}
                onRequestLiveGps={requestLiveGps}
              />

              <div className="risk-hero-card">
                <div style={{ display: "flex", justifyContent: "space-between", alignItems: "center" }}>
                  <div>
                    <small style={{ color: "var(--muted)", fontWeight: 600 }}>{t.cropProtectionSummary}</small>
                    <h2 style={{ fontSize: 20, marginTop: 2 }}>
                      {assessment ? `${assessment.crop.name} • ${assessment.crop.selected_stage}` : t.pleaseWait}
                    </h2>
                    {assessment && (
                      <small style={{ color: "var(--frost-dark)", fontWeight: 600 }}>
                        {assessment.climate.agro_climatic_zone}
                      </small>
                    )}
                  </div>
                  <span className={`risk-badge ${riskLevel}`}>
                    <ShieldAlert size={14} />
                    <span>{riskLevel}</span>
                  </span>
                </div>

                <div className="kpi-grid">
                  <div className="kpi-box">
                    <small>{t.next24hMinTemp}</small>
                    <strong>{assessment ? `${assessment.risk_assessment.forecast_tmin_c}°C` : "—"}</strong>
                  </div>
                  <div className="kpi-box">
                    <small>{t.cropStressLimit}</small>
                    <strong>{assessment ? `${assessment.crop.thresholds.stress_c}°C` : "—"}</strong>
                  </div>
                  <div className="kpi-box">
                    <small>{t.coldEventLikelihood}</small>
                    <strong>{assessment ? `${assessment.ml_prediction.probability_pct}%` : "—"}</strong>
                  </div>
                  <div className="kpi-box">
                    <small>{t.frostWatch}</small>
                    <strong style={{ fontSize: 13 }}>
                      {assessment ? assessment.risk_assessment.frost_rules_status.replace(/_/g, " ") : "—"}
                    </strong>
                  </div>
                </div>

                <div>
                  <strong style={{ fontSize: 13 }}>{t.whyMattersTonight}</strong>
                  <ul className="reason-list" style={{ marginTop: 6 }}>
                    {assessment &&
                      assessment.risk_assessment.reasons.slice(0, 3).map((r, i) => <li key={i}>{r}</li>)}
                  </ul>
                </div>

                <div>
                  <strong style={{ fontSize: 13 }}>{t.recommendedPrecautions}</strong>
                  <ul className="precaution-list" style={{ marginTop: 6 }}>
                    {assessment &&
                      assessment.risk_assessment.precautions.slice(0, 3).map((p, i) => <li key={i}>{p}</li>)}
                  </ul>
                </div>
              </div>
            </div>

            <RemedyPanel
              assessment={assessment}
              language={language}
              onAskRemedy={(text) => {
                setAdvisorPrompt({ id: Date.now(), text });
                setChatbotOpen(true);
              }}
            />

            {assessment && (
              <div className="intel-grid">
                <div className="intel-card">
                  <div className="intel-card-head">
                    <CloudSun size={17} />
                    <span>{t.card1Title}</span>
                  </div>
                  <div className="metric-row">
                    <span>{t.currentTemp}</span>
                    <strong>{assessment.climate.current.temperature_c}°C ({assessment.climate.current.condition})</strong>
                  </div>
                  <div className="metric-row">
                    <span>{t.humidityDew}</span>
                    <strong>{assessment.climate.current.humidity_pct}% / {assessment.climate.current.dew_point_c}°C</strong>
                  </div>
                  <div className="metric-row">
                    <span>{t.windCloud}</span>
                    <strong>{assessment.climate.current.wind_speed_kmh} km/h / {assessment.climate.current.cloud_cover_pct}%</strong>
                  </div>
                  <div className="metric-row">
                    <span>{t.faoEt0}</span>
                    <strong>{assessment.climate.current.et0_today_mm ?? 3.5} mm/day</strong>
                  </div>
                  <div className="metric-row">
                    <span>{t.avg30dTmin}</span>
                    <strong>
                      {assessment.historical_climate.avg_tmin_c !== null
                        ? `${assessment.historical_climate.avg_tmin_c}°C`
                        : "Active"}
                    </strong>
                  </div>
                </div>

                <div className="intel-card">
                  <div className="intel-card-head">
                    <Sprout size={17} />
                    <span>{t.card2Title}</span>
                  </div>
                  <div className="metric-row">
                    <span>{t.cropAndStage}</span>
                    <strong>{assessment.crop.name} ({assessment.crop.selected_stage})</strong>
                  </div>
                  <div className="metric-row">
                    <span>{t.coldStressLimit}</span>
                    <strong>≤ {assessment.crop.thresholds.stress_c}°C</strong>
                  </div>
                  <div className="metric-row">
                    <span>{t.criticalFrostLimit}</span>
                    <strong>{assessment.crop.thresholds.critical_c}°C / {assessment.crop.thresholds.frost_c}°C</strong>
                  </div>
                  <div style={{ fontSize: 12.5, color: "var(--muted)", lineHeight: 1.5, marginTop: 4 }}>
                    {assessment.crop.biology}
                  </div>
                </div>

                <div className="intel-card">
                  <div className="intel-card-head">
                    <Droplets size={17} />
                    <span>{t.card3Title}</span>
                  </div>
                  <div className="metric-row">
                    <span>{t.soilTemp06}</span>
                    <strong>{assessment.soil.soil_temp_0cm_c}°C / {assessment.soil.soil_temp_6cm_c}°C</strong>
                  </div>
                  <div className="metric-row">
                    <span>{t.topsoilMoisture}</span>
                    <strong>{assessment.soil.soil_moisture_m3} m³/m³ ({assessment.soil.moisture_status})</strong>
                  </div>
                  <div className="metric-row">
                    <span>{t.textureSoilPh}</span>
                    <strong>{assessment.soil.texture} (pH {assessment.soil.ph})</strong>
                  </div>
                  <div style={{ fontSize: 12.5, color: "var(--muted)", lineHeight: 1.5, marginTop: 4 }}>
                    {assessment.soil.radiative_cooling_modifier}.
                  </div>
                </div>

                <div className="intel-card">
                  <div className="intel-card-head">
                    <ThermometerSnowflake size={17} />
                    <span>{t.card4Title}</span>
                  </div>
                  <div className="metric-row">
                    <span>{t.nextDayColdRisk}</span>
                    <strong>{assessment.ml_prediction.probability_pct}%</strong>
                  </div>
                  <div className="metric-row">
                    <span>{t.frostConditions}</span>
                    <strong>{assessment.risk_assessment.frost_rules_status.replace(/_/g, " ")}</strong>
                  </div>
                  <div className="metric-row">
                    <span>{t.keyWeatherDrivers}</span>
                    <strong>
                      {assessment.ml_prediction.top_drivers
                        .slice(0, 2)
                        .map((d) => d.label.split(" (")[0])
                        .join(", ")}
                    </strong>
                  </div>
                  <div style={{ fontSize: 12, color: "var(--muted)", lineHeight: 1.5 }}>
                    {t.card4Note}
                  </div>
                </div>
              </div>
            )}

            {hourlyChartData.length > 0 && (
              <div className="chart-card">
                <div style={{ display: "flex", justifyContent: "space-between", marginBottom: 12, flexWrap: "wrap", gap: 8 }}>
                  <div>
                    <h3>{t.chartTitle}</h3>
                    <small style={{ color: "var(--muted)" }}>
                      {targetLabel} ({targetLat.toFixed(4)}, {targetLon.toFixed(4)})
                    </small>
                  </div>
                  <span style={{ fontSize: 12, fontWeight: 700, color: "#0369a1" }}>
                    {t.chartLimitNote}: {assessment && assessment.crop.name} ({assessment && assessment.crop.selected_stage}) ({stressThreshold}°C)
                  </span>
                </div>
                <div style={{ width: "100%", height: 240 }}>
                  <ResponsiveContainer>
                    <AreaChart data={hourlyChartData}>
                      <CartesianGrid strokeDasharray="3 3" stroke="#dbeafe" />
                      <XAxis dataKey="time" tick={{ fontSize: 11, fill: "#4b6b8f" }} stroke="#bae6fd" />
                      <YAxis tick={{ fontSize: 11, fill: "#4b6b8f" }} stroke="#bae6fd" unit="°C" />
                      <Tooltip
                        contentStyle={{
                          background: "#ffffff",
                          border: "1px solid #bae6fd",
                          borderRadius: 10,
                          color: "#0f2744",
                        }}
                      />
                      <ReferenceLine y={stressThreshold} stroke="#0284c7" strokeDasharray="4 4" label={{ value: "Limit", fill: "#0369a1", fontSize: 11 }} />
                      <Area type="monotone" dataKey="temp" name="Air Temp (°C)" stroke="#0284c7" fill="#7dd3fc" fillOpacity={0.35} />
                      <Area type="monotone" dataKey="soil" name="Soil 0cm (°C)" stroke="#0ea5e9" fill="#bae6fd" fillOpacity={0.28} />
                      <Area type="monotone" dataKey="dew" name="Dew Point (°C)" stroke="#38bdf8" fill="transparent" />
                    </AreaChart>
                  </ResponsiveContainer>
                </div>
              </div>
            )}
          </div>
        )}

        {tab === "farms" && (
          <div key="tab-farms" className="view-transition" style={{ display: "grid", gap: 18 }}>
            <div style={{ display: "flex", justifyContent: "space-between", alignItems: "center" }}>
              <div>
                <h2>{t.farmsHeading}</h2>
                <p style={{ margin: "4px 0 0", fontSize: 13, color: "var(--muted)" }}>
                  {t.farmsSub}
                </p>
              </div>
              <button type="button" className="btn-primary" onClick={() => setShowFarmModal(true)}>
                <Plus size={15} />
                <span>{t.registerFarm}</span>
              </button>
            </div>

            {farms.length === 0 ? (
              <div className="chart-card" style={{ textAlign: "center", padding: 36 }}>
                <h3>{t.noFarmsTitle}</h3>
                <p style={{ color: "var(--muted)", fontSize: 14, maxWidth: 460, margin: "8px auto 16px" }}>
                  {t.noFarmsSub}
                </p>
                <button type="button" className="btn-primary" onClick={() => setShowFarmModal(true)}>
                  <Plus size={15} />
                  <span>{t.registerFirstFarm}</span>
                </button>
              </div>
            ) : (
              <div className="cards-grid">
                {farms.map((f) => {
                  const ov = farmsOverview.find((x) => x.farm.id === f.id);
                  const lvl = (ov && ov.risk_assessment.overall_risk_level) || "LOW";
                  return (
                    <div key={f.id} className="farm-card">
                      <div style={{ display: "flex", justifyContent: "space-between", alignItems: "flex-start" }}>
                        <div>
                          <h3 style={{ fontSize: 16 }}>{f.name}</h3>
                          <small style={{ color: "var(--muted)" }}>{f.location_name}</small>
                        </div>
                        <span className={`risk-badge ${lvl}`}>{lvl}</span>
                      </div>

                      <div className="metric-row">
                        <span>{t.cropAndSeed}</span>
                        <strong>{f.crop_id.toUpperCase()} • {f.variety}</strong>
                      </div>
                      <div className="metric-row">
                        <span>{t.growthStageLabel}</span>
                        <strong>{f.growth_stage}</strong>
                      </div>
                      <div className="metric-row">
                        <span>{t.coordsAreaLabel}</span>
                        <strong>{f.latitude.toFixed(3)}, {f.longitude.toFixed(3)} ({f.area_acres} ac)</strong>
                      </div>
                      {ov && (
                        <div className="metric-row">
                          <span>{t.liveOvernightLow}</span>
                          <strong>{ov.current_weather.temperature_c}°C / {ov.risk_assessment.forecast_tmin_c}°C</strong>
                        </div>
                      )}

                      <div style={{ display: "flex", gap: 8, marginTop: 6 }}>
                        <button
                          type="button"
                          className="btn-primary"
                          style={{ flex: 1 }}
                          onClick={() => {
                            handleSelectFarm(f.id);
                            setTab("overview");
                          }}
                        >
                          {t.inspectOnMap}
                        </button>
                        <button
                          type="button"
                          className="btn-secondary"
                          title="Delete farm"
                          onClick={async () => {
                            await api.deleteFarm(f.id);
                            await bootstrapWorkspace(user);
                          }}
                        >
                          <Trash2 size={14} />
                        </button>
                      </div>
                    </div>
                  );
                })}
              </div>
            )}
          </div>
        )}

        {tab === "alerts" && (
          <div key="tab-alerts" className="view-transition" style={{ display: "grid", gap: 18 }}>
            <div className="chart-card">
              <div style={{ marginBottom: 14 }}>
                <h3>{t.alertsHeading}</h3>
                <small style={{ color: "var(--muted)" }}>
                  {t.alertsSub}
                </small>
              </div>
              {alerts.length === 0 ? (
                <p style={{ color: "var(--muted)", fontSize: 13 }}>
                  {t.noAlertsMsg}
                </p>
              ) : (
                <div style={{ display: "grid", gap: 10 }}>
                  {alerts.map((al) => (
                    <div
                      key={al.id}
                      style={{
                        display: "flex",
                        justifyContent: "space-between",
                        alignItems: "center",
                        gap: 12,
                        padding: "12px 16px",
                        border: "1px solid var(--border)",
                        borderRadius: 12,
                        background: al.acknowledged ? "#f4f9ff" : "#e6f4ff",
                      }}
                    >
                      <div>
                        <div style={{ display: "flex", alignItems: "center", gap: 8, flexWrap: "wrap" }}>
                          <span className={`risk-badge ${al.severity}`}>{al.severity}</span>
                          <span className="nav-pill" style={{ padding: "3px 9px", fontSize: 11 }}>
                            {al.farm_id ? t.registeredFarmBadge : t.liveLocationBadge}
                          </span>
                          <strong style={{ fontSize: 14 }}>{al.title}</strong>
                        </div>
                        <p style={{ margin: "5px 0 2px", fontSize: 13 }}>{al.message}</p>
                        <small style={{ color: "var(--muted)" }}>{new Date(al.created_at).toLocaleString()}</small>
                      </div>
                      <button
                        type="button"
                        className="btn-secondary"
                        disabled={al.acknowledged}
                        onClick={async () => {
                          await api.acknowledgeAlert(al.id, true);
                          setAlerts(await api.listAlerts(languageRef.current));
                        }}
                      >
                        {al.acknowledged ? t.acknowledgedBtn : t.acknowledgeBtn}
                      </button>
                    </div>
                  ))}
                </div>
              )}
            </div>

            <div className="chart-card">
              <div style={{ display: "flex", justifyContent: "space-between", alignItems: "center", marginBottom: 12, gap: 12, flexWrap: "wrap" }}>
                <h3>{t.historyHeading}</h3>
                {history.length > 0 && (
                  <button
                    type="button"
                    className="btn-secondary"
                    disabled={clearingHistory}
                    onClick={async () => {
                      setClearingHistory(true);
                      try {
                        await api.clearRiskHistory();
                        setHistory([]);
                      } finally {
                        setClearingHistory(false);
                      }
                    }}
                  >
                    <Trash2 size={14} />
                    <span>{clearingHistory ? t.pleaseWait : t.clearHistoryBtn || "Clear History"}</span>
                  </button>
                )}
              </div>
              <div className="table-wrap">
                <table>
                  <thead>
                    <tr>
                      <th>{t.colTime}</th>
                      <th>{t.colLocation}</th>
                      <th>{t.colCropStage}</th>
                      <th>{t.colCurrentLow}</th>
                      <th>{t.colFrostStatus}</th>
                      <th>{t.colRisk}</th>
                    </tr>
                  </thead>
                  <tbody>
                    {history.map((h) => (
                      <tr key={h.id}>
                        <td>{new Date(h.assessed_at).toLocaleString()}</td>
                        <td>{h.location_name}</td>
                        <td>{h.crop_id} ({h.growth_stage})</td>
                        <td>{h.current_temp_c}°C / {h.forecast_tmin_c}°C</td>
                        <td>{h.rules_frost_risk.replace(/_/g, " ")}</td>
                        <td>
                          <span className={`risk-badge ${h.overall_risk_level}`}>{h.overall_risk_level}</span>
                        </td>
                      </tr>
                    ))}
                    {history.length === 0 && (
                      <tr>
                        <td colSpan={6} style={{ color: "var(--muted)" }}>
                          {t.noHistoryMsg}
                        </td>
                      </tr>
                    )}
                  </tbody>
                </table>
              </div>
            </div>
          </div>
        )}

        {tab === "advisor" && (
          <div key="tab-advisor" className="view-transition">
            <AdvisorPanel
              key={`full-${chatSessionKey}`}
              assessment={assessment}
              farmId={selectedFarmId || undefined}
              language={language}
              onLanguageChange={handleLanguageChange}
              sharedMessages={chatMessages}
              onMessagesChange={setChatMessages}
              onClearSession={() => {
                setChatMessages([]);
                setChatSessionKey(Date.now());
              }}
              externalPrompt={advisorPrompt}
              onExternalPromptHandled={() => setAdvisorPrompt(null)}
            />
          </div>
        )}

        {tab === "profile" && (
          <div key="tab-profile" className="view-transition profile-section">
            <div className="profile-banner-card">
              <div className="profile-banner-left">
                <div className="profile-avatar-circle">
                  {(user.name || "F").trim().charAt(0).toUpperCase()}
                </div>
                <div>
                  <h2>{user.name}</h2>
                  <p>{user.email}</p>
                  <div style={{ display: "flex", gap: 8, marginTop: 8, flexWrap: "wrap" }}>
                    <span className="nav-pill">{user.district || "India"}</span>
                    <span className="nav-pill">
                      {(INDIAN_LANGUAGES.find((l) => l.code === language) || INDIAN_LANGUAGES[0]).native}
                    </span>
                  </div>
                </div>
              </div>
              <button type="button" className="btn-secondary" onClick={handleSignOut}>
                <LogOut size={15} />
                <span>{t.signOut}</span>
              </button>
            </div>

            <div className="profile-cards-grid">
              <div className="intel-card">
                <div className="intel-card-head">
                  <UserIcon size={17} />
                  <span>{t.accountDetails || "Account Details"}</span>
                </div>
                <div className="metric-row">
                  <span>{t.fullName}</span>
                  <strong>{user.name}</strong>
                </div>
                <div className="metric-row">
                  <span>{t.emailAddress}</span>
                  <strong>{user.email}</strong>
                </div>
                <div className="metric-row">
                  <span>{t.stateUtLabel}</span>
                  <strong>{user.district || "India"}</strong>
                </div>
                <div className="metric-row">
                  <span>{t.authMethod || "Sign-In Method"}</span>
                  <strong>{user.auth_provider === "google" ? "Google" : "Email & Password"}</strong>
                </div>
                {user.created_at && (
                  <div className="metric-row">
                    <span>{t.memberSince || "Member Since"}</span>
                    <strong>{new Date(user.created_at).toLocaleDateString()}</strong>
                  </div>
                )}
              </div>

              <div className="intel-card">
                <div className="intel-card-head">
                  <Globe size={17} />
                  <span>{t.preferencesAlerts || "Preferences & Alerts"}</span>
                </div>
                <label className="field">
                  <span>{t.preferredLanguageLabel}</span>
                  <select
                    value={language}
                    onChange={(e) => handleLanguageChange(e.target.value)}
                  >
                    {INDIAN_LANGUAGES.map((l) => (
                      <option key={l.code} value={l.code}>
                        {l.native} ({l.label})
                      </option>
                    ))}
                  </select>
                </label>
                <div className="metric-row" style={{ marginTop: 4, alignItems: "center" }}>
                  <span>{t.alertsHeading}</span>
                  <button
                    type="button"
                    className={alertsEnabled ? "btn-secondary active-alert-btn" : "btn-secondary"}
                    onClick={handleEnableAlerts}
                  >
                    {alertsEnabled ? <BellRing size={14} /> : <Bell size={14} />}
                    <span>{alertsEnabled ? t.alertsActive || "Alerts Active" : t.enableAlerts}</span>
                  </button>
                </div>
              </div>

              <div className="intel-card">
                <div className="intel-card-head">
                  <Layers size={17} />
                  <span>{t.farmActivity || "Your Monitoring Summary"}</span>
                </div>
                <div className="metric-row">
                  <span>{t.registeredFarmsCount || "Registered Farms"}</span>
                  <strong>{farms.length}</strong>
                </div>
                <div className="metric-row">
                  <span>{t.unreadAlertsCount || "Unread Alerts"}</span>
                  <strong>{unreadAlerts}</strong>
                </div>
                <div className="metric-row">
                  <span>{t.loggedChecks || "Assessments Logged"}</span>
                  <strong>{history.length}</strong>
                </div>
                <div style={{ display: "flex", gap: 8, marginTop: "auto", flexWrap: "wrap" }}>
                  <button type="button" className="btn-primary" style={{ flex: 1 }} onClick={() => setTab("farms")}>
                    {t.manageFarmsBtn || "Manage My Farms"}
                  </button>
                  <button type="button" className="btn-secondary" onClick={() => setTab("alerts")}>
                    {t.alertsHistory}
                  </button>
                </div>
              </div>
            </div>
          </div>
        )}
      </main>

      {/* FLOATING AI AGRONOMIST CHATBOT WIDGET */}
      {tab !== "advisor" && (
        <div className="chatbot-widget-root">
          {chatbotOpen && (
            <div className="chatbot-drawer view-transition">
              <AdvisorPanel
                key={`drawer-${chatSessionKey}`}
                variant="drawer"
                assessment={assessment}
                farmId={selectedFarmId || undefined}
                language={language}
                onLanguageChange={handleLanguageChange}
                sharedMessages={chatMessages}
                onMessagesChange={setChatMessages}
                onClearSession={() => {
                  setChatMessages([]);
                  setChatSessionKey(Date.now());
                }}
                externalPrompt={advisorPrompt}
                onExternalPromptHandled={() => setAdvisorPrompt(null)}
                onClose={() => setChatbotOpen(false)}
              />
            </div>
          )}

          <button
            type="button"
            className="chatbot-fab"
            onClick={() => setChatbotOpen((o) => !o)}
            aria-label={t.chatbotTitle || "FrostGuard AI Chatbot"}
          >
            <Bot size={20} />
            <span>{t.chatbotButton || "Ask AI Chatbot"}</span>
            {chatMessages.length > 0 && <span className="fab-count">{chatMessages.length}</span>}
          </button>
        </div>
      )}

      {showFarmModal && (
        <FarmModal
          crops={crops}
          initialLat={targetLat}
          initialLon={targetLon}
          initialLocationName={targetLabel}
          language={language}
          onClose={() => setShowFarmModal(false)}
          onCreated={async (farm) => {
            setShowFarmModal(false);
            await bootstrapWorkspace(user);
            handleSelectFarm(farm.id);
          }}
        />
      )}
    </div>
  );
}

export default App;
