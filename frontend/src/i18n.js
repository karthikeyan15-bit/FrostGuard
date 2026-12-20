import { useEffect, useState } from "react";
import { api } from "./api";
import UI_TRANSLATIONS from "./data/uiTranslations.json";

export const INDIAN_LANGUAGES = [
  { code: "en", label: "English", native: "English" },
  { code: "hi", label: "Hindi", native: "हिन्दी" },
  { code: "kn", label: "Kannada", native: "ಕನ್ನಡ" },
  { code: "ta", label: "Tamil", native: "தமிழ்" },
  { code: "te", label: "Telugu", native: "తెలుగు" },
  { code: "mr", label: "Marathi", native: "मराठी" },
  { code: "bn", label: "Bengali", native: "বাংলা" },
  { code: "gu", label: "Gujarati", native: "ગુજરાતી" },
  { code: "pa", label: "Punjabi", native: "ਪੰਜਾਬੀ" },
  { code: "ml", label: "Malayalam", native: "മലയാളം" },
  { code: "or", label: "Odia", native: "ଓଡ଼ିଆ" },
  { code: "as", label: "Assamese", native: "অসমীয়া" },
  { code: "ur", label: "Urdu", native: "اردو" },
];

export const BASE_EN = {
  // Brand & Nav
  tagline: "All-India Frost & Crop Protection",
  navBrandSub: "Agricultural Climate Intelligence",
  home: "Home",
  liveMap: "Live Map & Risk",
  myFarms: "My Farms",
  alertsHistory: "Alerts & History",
  aiAdvisor: "AI Advisor",
  signOut: "Sign Out",
  registerFarm: "Register Farm",
  enableAlerts: "Enable Alerts",
  refreshLog: "Refresh & Log",
  refreshing: "Refreshing...",
  loadingApp: "Loading FrostGuard...",

  // Landing & Auth Portal (distinct from HomePage)
  portalBadge: "Farmer Access Portal",
  statesCoveredPill: "36 States & UTs Covered",
  heroEyebrow: "All-India FrostGuard Account Portal",
  heroTitle: "Sign in to protect your registered plots before frost strikes.",
  heroSubtitle:
    "Access your saved farm boundaries, personalized overnight minimum risk logs, field remedies, and multilingual AI advisory in one secure workspace.",
  pillar1Title: "Saved Farm Boundaries",
  pillar1Desc:
    "Manage multiple field plots across any Indian state or union territory from one personalized dashboard.",
  pillar2Title: "Plot-Scoped Alert History",
  pillar2Desc:
    "Receive cold-wave and radiative frost alerts tailored exclusively to your live GPS and registered farms.",
  pillar3Title: "Synced Language & Remedies",
  pillar3Desc:
    "Keep your preferred Indian language across telemetry, irrigation steps, and follow-up AI advice.",
  trust1: "Encrypted Farmer Account",
  trust2: "24×7 Automated Weather Sync",
  trust3: "15 Agro-Climatic Zones",
  signInTitle: "Sign in to your account",
  signUpTitle: "Create your farm account",
  signInSub: "Monitor your registered fields, live risk alerts, and crop advisories.",
  signUpSub: "Set up your account in seconds to track crops anywhere in India.",
  signInTab: "Sign In",
  createAccountTab: "Create Account",
  fullName: "Full Name",
  fullNamePlaceholder: "Enter your full name",
  emailAddress: "Email Address",
  passwordLabel: "Password",
  passwordPlaceholder: "Minimum 6 characters",
  stateUtLabel: "State / Union Territory",
  preferredLanguageLabel: "Preferred Language",
  pleaseWait: "Please wait...",
  orDivider: "OR",

  // HomePage
  homeHeroEyebrow: "FrostGuard Field Guide & Protection Science",
  homeHeroTitle: "Understand how cold stress harms crops — and how FrostGuard stops it early.",
  homeHeroDesc:
    "Explore the temperature stages below to see what happens inside plant cells during chilling and radiative frost, then follow the animated 4-step workflow to protect your registered farms.",
  goToLiveMap: "Go to Live Map & Risk",
  registerFarmPlotBtn: "Register Farm Plot",
  scienceTag: "Crop Cold-Injury Science",
  scienceHeading: "How Cold Stress & Frost Damage Crops",
  scienceSub: "Click a temperature condition below to watch how falling night temperatures affect crop cells, flowers, and yields.",
  dmgSafeBadge: "Healthy Growth",
  dmgSafeTitle: "Normal Cell Activity & Pollination",
  dmgSafeSummary:
    "Warm daytime sunlight charges the topsoil with heat. Crop cells stay hydrated, pollen tubes grow normally, and nutrients move smoothly from roots to flowers.",
  dmgSafeEff1: "Full pollen viability and strong fruit set",
  dmgSafeEff2: "Active photosynthesis and steady leaf expansion",
  dmgSafeEff3: "Topsoil stores daytime thermal energy",
  dmgSafeCaption: "Healthy turgid plant cell — normal nutrient & pollen flow",
  dmgSafeSky: "Warm Day Heat Stored",

  dmgChillBadge: "Chilling Stress",
  dmgChillTitle: "Membrane Stiffening & Flower Drop",
  dmgChillSummary:
    "Even above freezing (8°C–13°C), warm-season crops suffer chilling stress. Cell membranes stiffen, roots absorb less water, and flowers abort.",
  dmgChillEff1: "Pollen grains fail to germinate — blossom & fruit drop",
  dmgChillEff2: "Root water uptake slows — morning wilting even in wet soil",
  dmgChillEff3: "Blossoms and young buds show stunted development",
  dmgChillCaption: "Rigid membrane — slow water uptake & flower drop risk",
  dmgChillSky: "Rapid Evening Cooling",

  dmgFrostBadge: "Radiative Frost",
  dmgFrostTitle: "Ice Crystal Rupture & Leaf Scorch",
  dmgFrostSummary:
    "On clear, calm nights, heat radiates rapidly into the sky. Ice crystals form between plant cells, drawing out water and bursting cell walls at sunrise.",
  dmgFrostEff1: "Extracellular ice dehydrates tender shoots & pods",
  dmgFrostEff2: "Blackened, water-soaked leaves ('frost burn') at dawn",
  dmgFrostEff3: "Severe yield loss in Potato, Mustard, Wheat & Orchards",
  dmgFrostCaption: "Extracellular ice crystals — cellular dehydration & rupture",
  dmgFrostSky: "Clear Sky Radiative Frost",

  wfTag: "Animated Walkthrough",
  wfHeading: "How to Use FrostGuard Step-by-Step",
  wfSub: "From locating your field to preventing cold damage in four clear steps.",
  pauseTour: "Pause Tour",
  autoPlayTour: "Auto-Play Tour",
  wfStep1Title: "Pin Live Location or Register Farm",
  wfStep1Cap: "Open FrostGuard at your field or search any of India's 36 States & UTs.",
  wfStep1Det:
    "FrostGuard automatically anchors to your live GPS coordinates or your registered farm plot, identifying your local Agro-Climatic Zone and elevation.",
  wfStep2Title: "Scan Micro-Climate & Soil Warmth",
  wfStep2Cap: "Real-time air temperature, dew point, wind, cloud cover, and topsoil heat.",
  wfStep2Det:
    "Clear skies and calm winds accelerate overnight cooling, while moist soil releases stored heat. FrostGuard measures all of these together.",
  wfStep3Title: "Check Crop & Growth-Stage Sensitivity",
  wfStep3Cap: "126 Vegetables, Spices, Fruits, Flowers & Field Crops evaluated by growth stage.",
  wfStep3Det:
    "12°C may be safe for Tillering Wheat, but critical for Flowering Tomato. FrostGuard triggers alerts only for your live location and registered farms.",
  wfStep4Title: "Take Timely Field Precautions",
  wfStep4Cap: "Apply evening irrigation, mulch, windbreaks, or sprays before sunset.",
  wfStep4Det:
    "Ask the AI Agronomist any field question and get concise, actionable steps tailored to your crop, soil moisture, and Agro-Climatic Zone.",
  tryLiveMapCta: "Try on Live Map",
  signInToStartCta: "Sign In / Create Account to Start",

  // Dashboard & Map
  fieldCropLabel: "FIELD & CROP:",
  mapLiveLocOption: "Map / Live Location",
  stagePrefix: "Stage",
  searchIndiaPlaceholder: "Search any village, town, or district in India...",
  useMyLiveGps: "Use My Live GPS",
  locating: "Locating...",
  allStatesOption: "All 36 States & UTs...",
  openGoogleMaps: "Google Maps",
  mapHint: "Click anywhere on the map to fetch live weather, soil & risk details for that area",
  cropProtectionSummary: "CROP PROTECTION SUMMARY",
  next24hMinTemp: "Next 24h Min Temp",
  cropStressLimit: "Crop Stress Limit",
  coldEventLikelihood: "Cold-Event Likelihood",
  frostWatch: "Frost Watch",
  whyMattersTonight: "Why this matters tonight:",
  recommendedPrecautions: "Recommended Precautions:",
  riskWord: "RISK",

  // 4 Intelligence Cards
  card1Title: "1. Micro-Climate & ET₀",
  currentTemp: "Current Temp",
  humidityDew: "Humidity / Dew Point",
  windCloud: "Wind / Cloud Cover",
  faoEt0: "FAO Reference ET₀",
  avg30dTmin: "30-Day Avg Tmin",
  card2Title: "2. Crop Sensitivity",
  cropAndStage: "Crop & Stage",
  coldStressLimit: "Cold Stress Limit",
  criticalFrostLimit: "Critical / Frost Limit",
  card3Title: "3. Soil & Heat Retention",
  soilTemp06: "Soil Temp (0cm / 6cm)",
  topsoilMoisture: "Topsoil Moisture",
  textureSoilPh: "Texture & Soil pH",
  card4Title: "4. Cold & Frost Risk",
  nextDayColdRisk: "Next-Day Cold Risk",
  frostConditions: "Frost Conditions",
  keyWeatherDrivers: "Key Weather Drivers",
  card4Note: "Combines overnight radiative cooling patterns with crop-stage limits.",
  chartTitle: "24-Hour Temperature & Frost Margin Forecast",
  chartLimitNote: "Dashed line: crop cold-stress threshold",

  // Remedy Panel
  remedyHeading: "Remedy Action Plan — Solve Tonight's Upcoming Risk",
  bufferLabel: "Buffer",
  doneLabel: "Done",
  markDone: "Mark Done",
  completedLabel: "Completed",
  doseSpecLabel: "Recommended Dose / Spec",
  expectedProtLabel: "Expected Protection",
  whyHelpsLabel: "Why this helps:",
  askPerAcreBtn: "Ask AI Agronomist for Exact Per-Acre Guidance",

  // My Farms & Alerts & History
  farmsHeading: "Registered Farms Across India",
  farmsSub: "Register plots anywhere in India and monitor live weather, soil moisture, and cold-stress alerts.",
  noFarmsTitle: "No farms registered yet",
  noFarmsSub:
    "Search your village or district on the Live Map, drop a pin on your field, and register your first plot to receive automated cold-stress alerts.",
  registerFirstFarm: "Register Your First Farm",
  cropAndSeed: "Crop & Seed",
  growthStageLabel: "Growth Stage",
  coordsAreaLabel: "Coordinates / Area",
  liveOvernightLow: "Live / Overnight Low",
  inspectOnMap: "Inspect on Map",
  alertsHeading: "Cold-Stress & Frost Alerts",
  alertsSub: "Generated only for your live location and registered farm plots",
  noAlertsMsg: "No active alerts right now for your live location or registered farms.",
  registeredFarmBadge: "Registered Farm",
  liveLocationBadge: "Live Location",
  acknowledgeBtn: "Acknowledge",
  acknowledgedBtn: "Acknowledged",
  historyHeading: "Risk Assessment History",
  colTime: "Time",
  colLocation: "Location",
  colCropStage: "Crop & Stage",
  colCurrentLow: "Current / Low",
  colFrostStatus: "Frost Status",
  colRisk: "Risk",
  noHistoryMsg: "No logged assessments yet. Click on the map or click Refresh & Log.",

  // Register Farm Modal
  modalTitle: "Register New Farm Plot",
  modalSub: "Use your current location or search any village, town, or district in India",
  farmPlotName: "Farm / Plot Name",
  farmPlotPlaceholder: "e.g., North Ridge Field",
  villageDistrictLabel: "Village, Town, or District (India)",
  useCurrentLocationBtn: "Use My Current Location",
  detectingLabel: "Detecting...",
  locationInputPlaceholder: "Start typing village or district name...",
  latitudeLabel: "Latitude",
  longitudeLabel: "Longitude",
  cropLabel: "Crop",
  currentGrowthStageLabel: "Current Growth Stage",
  seedTypeLabel: "Seed Type (Optional)",
  plotAreaLabel: "Plot Area (Acres)",
  irrigationMethodLabel: "Irrigation Method",
  cancelBtn: "Cancel",
  saveFarmBtn: "Save Farm & Monitor",
  savingBtn: "Saving...",

  // Advisor
  advisorHeading: "5. AI Agronomic Advisor",
  advisorEmptyHint: "Ask any question about evening irrigation, mulching, foliar sprays, or frost protection for your active field.",
  advisorSelectPrompt: "Select a farm or field location to ask tailored crop protection questions",
  advisorPlaceholder: "Ask in your language about irrigation, mulch, sprays, or frost protection...",
  askAdvisor: "Ask Advisor",
  quickPrompt1: "Should I irrigate my field this evening to protect the crop?",
  quickPrompt2: "Why is my crop vulnerable at this growth stage and what precautions help?",
  quickPrompt3: "Is radiative frost likely tonight based on wind, clouds, and soil moisture?",

  // Alerts & Chatbot
  alertsActive: "Alerts Active",
  alertsEnabledNotice: "Cold-stress & frost alerts enabled for your live location and registered farms.",
  alertsBlockedNotice: "In-app frost alerts enabled. Allow notifications in browser site settings for desktop popups.",
  chatbotTitle: "FrostGuard AI Chatbot",
  chatbotButton: "Ask AI Chatbot",
  clearChat: "New Chat",
  chatbotGreeting:
    "Hello! I am your FrostGuard AI Agronomist Chatbot. Ask me anything about protecting your active crop from cold stress tonight.",

  // Profile Section
  profileTab: "Profile",
  profileTitle: "Farmer Profile & Account",
  profileSub: "Manage your personal details, language preferences, and alert settings.",
  accountDetails: "Account Details",
  preferencesAlerts: "Preferences & Alerts",
  farmActivity: "Your Monitoring Summary",
  memberSince: "Member Since",
  authMethod: "Sign-In Method",
  registeredFarmsCount: "Registered Farms",
  unreadAlertsCount: "Unread Alerts",
  loggedChecks: "Assessments Logged",
  manageFarmsBtn: "Manage My Farms",
  clearHistoryBtn: "Clear History",
  deleteChatBtn: "Delete Chat",
  freshSessionBadge: "New Chat Session",
};

const CACHE_VERSION = "v4";
const inFlightLangRequests = {};

function readCachedLang(lang) {
  try {
    const raw = localStorage.getItem(`fg_ui_${CACHE_VERSION}_${lang}`);
    return raw ? JSON.parse(raw) : null;
  } catch {
    return null;
  }
}

function writeCachedLang(lang, obj) {
  try {
    localStorage.setItem(`fg_ui_${CACHE_VERSION}_${lang}`, JSON.stringify(obj));
  } catch {
    // ignore quota issues
  }
}

export function getTranslations(lang) {
  if (!lang || lang === "en") return BASE_EN;
  const bundled = UI_TRANSLATIONS[lang] || {};
  const cached = readCachedLang(lang) || {};
  return { ...BASE_EN, ...bundled, ...cached };
}

export function useUiTranslations(lang) {
  const [dict, setDict] = useState(() => getTranslations(lang));

  useEffect(() => {
    if (!lang || lang === "en") {
      setDict(BASE_EN);
      return;
    }

    const bundled = UI_TRANSLATIONS[lang] || {};
    const cached = readCachedLang(lang) || {};
    const merged = { ...BASE_EN, ...bundled, ...cached };
    setDict(merged);

    // Only hit backend for keys genuinely missing from both bundled JSON and local cache
    const missingKeys = Object.keys(BASE_EN).filter((k) => !bundled[k] && !cached[k]);
    if (missingKeys.length === 0) return;

    let cancelled = false;

    if (!inFlightLangRequests[lang]) {
      const values = missingKeys.map((k) => BASE_EN[k]);
      inFlightLangRequests[lang] = api
        .translateUi(values, lang)
        .then((res) => {
          delete inFlightLangRequests[lang];
          if (!res || !Array.isArray(res.translations)) return merged;
          const patch = {};
          let anyChanged = false;
          missingKeys.forEach((k, idx) => {
            const tr = res.translations[idx];
            if (tr) {
              patch[k] = tr;
              if (tr !== BASE_EN[k]) anyChanged = true;
            }
          });
          if (anyChanged) writeCachedLang(lang, { ...cached, ...patch });
          return { ...merged, ...patch };
        })
        .catch(() => {
          delete inFlightLangRequests[lang];
          return merged;
        });
    }

    inFlightLangRequests[lang].then((resolvedDict) => {
      if (!cancelled) setDict(resolvedDict);
    });

    return () => {
      cancelled = true;
    };
  }, [lang]);

  return dict;
}
