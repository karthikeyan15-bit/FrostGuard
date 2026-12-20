import React, { useEffect, useState } from "react";
import {
  AlertTriangle,
  ArrowRight,
  BellRing,
  CheckCircle2,
  CloudSnow,
  Droplets,
  LocateFixed,
  MapPin,
  Play,
  ShieldCheck,
  Snowflake,
  Sprout,
  Sun,
  ThermometerSnowflake,
  Wind,
} from "lucide-react";
import { useUiTranslations } from "../i18n";

export const HomePage = ({
  isAuthenticated = false,
  language = "en",
  onOpenMap,
  onOpenRegisterFarm,
  onScrollToAuth,
}) => {
  const t = useUiTranslations(language);
  const [damageIdx, setDamageIdx] = useState(1);
  const [activeStep, setActiveStep] = useState(0);
  const [autoPlay, setAutoPlay] = useState(true);

  const damageStages = [
    {
      id: "safe",
      temp: "20°C",
      badge: t.dmgSafeBadge,
      color: "#0d9488",
      title: t.dmgSafeTitle,
      summary: t.dmgSafeSummary,
      effects: [t.dmgSafeEff1, t.dmgSafeEff2, t.dmgSafeEff3],
      caption: t.dmgSafeCaption,
      sky: t.dmgSafeSky,
    },
    {
      id: "chilling",
      temp: "11°C",
      badge: t.dmgChillBadge,
      color: "#d97706",
      title: t.dmgChillTitle,
      summary: t.dmgChillSummary,
      effects: [t.dmgChillEff1, t.dmgChillEff2, t.dmgChillEff3],
      caption: t.dmgChillCaption,
      sky: t.dmgChillSky,
    },
    {
      id: "frost",
      temp: "0°C",
      badge: t.dmgFrostBadge,
      color: "#0284c7",
      title: t.dmgFrostTitle,
      summary: t.dmgFrostSummary,
      effects: [t.dmgFrostEff1, t.dmgFrostEff2, t.dmgFrostEff3],
      caption: t.dmgFrostCaption,
      sky: t.dmgFrostSky,
    },
  ];

  const workflowSteps = [
    {
      step: "01",
      title: t.wfStep1Title,
      caption: t.wfStep1Cap,
      detail: t.wfStep1Det,
      icon: LocateFixed,
      visualTitle: t.wfStep1Title,
      visualStat: t.statesCoveredPill,
    },
    {
      step: "02",
      title: t.wfStep2Title,
      caption: t.wfStep2Cap,
      detail: t.wfStep2Det,
      icon: ThermometerSnowflake,
      visualTitle: t.wfStep2Title,
      visualStat: t.card1Title,
    },
    {
      step: "03",
      title: t.wfStep3Title,
      caption: t.wfStep3Cap,
      detail: t.wfStep3Det,
      icon: AlertTriangle,
      visualTitle: t.wfStep3Title,
      visualStat: t.cropStressLimit,
    },
    {
      step: "04",
      title: t.wfStep4Title,
      caption: t.wfStep4Cap,
      detail: t.wfStep4Det,
      icon: ShieldCheck,
      visualTitle: t.wfStep4Title,
      visualStat: "+1.5°C – +2.0°C",
    },
  ];

  useEffect(() => {
    if (!autoPlay) return undefined;
    const timer = window.setInterval(() => {
      setActiveStep((prev) => (prev + 1) % 4);
    }, 3600);
    return () => window.clearInterval(timer);
  }, [autoPlay]);

  const activeDamage = damageStages[damageIdx];
  const currentStep = workflowSteps[activeStep];
  const StepIcon = currentStep.icon;

  return (
    <div className="home-showcase">
      {/* ANIMATED FROST BANNER (when viewed inside app as Home tab) */}
      {isAuthenticated && (
        <section className="home-hero-banner">
          <div className="frost-particles" aria-hidden="true">
            <span className="flake f1"><Snowflake size={18} /></span>
            <span className="flake f2"><Snowflake size={14} /></span>
            <span className="flake f3"><Snowflake size={22} /></span>
            <span className="flake f4"><Snowflake size={16} /></span>
          </div>
          <div className="home-hero-content">
            <div className="hero-eyebrow">
              <Snowflake size={14} />
              <span>{t.homeHeroEyebrow}</span>
            </div>
            <h2>{t.homeHeroTitle}</h2>
            <p>{t.homeHeroDesc}</p>
            <div style={{ display: "flex", gap: 10, flexWrap: "wrap", marginTop: 14 }}>
              <button type="button" className="btn-primary" onClick={onOpenMap}>
                <MapPin size={15} />
                <span>{t.goToLiveMap}</span>
                <ArrowRight size={15} />
              </button>
              <button type="button" className="btn-secondary" onClick={onOpenRegisterFarm}>
                <Sprout size={15} />
                <span>{t.registerFarmPlotBtn}</span>
              </button>
            </div>
          </div>
        </section>
      )}

      {/* SECTION 1: INTERACTIVE ANIMATION — HOW FROST & COLD STRESS DAMAGE CROPS */}
      <section id="frost-science" className="home-section">
        <div className="section-head">
          <span className="section-tag">
            <ThermometerSnowflake size={14} />
            <span>{t.scienceTag}</span>
          </span>
          <h2>{t.scienceHeading}</h2>
          <p>{t.scienceSub}</p>
        </div>

        <div className="damage-simulator">
          <div className="damage-controls">
            {damageStages.map((stage, idx) => (
              <button
                key={stage.id}
                type="button"
                className={`damage-stage-btn ${damageIdx === idx ? "active" : ""} stage-${stage.id}`}
                onClick={() => setDamageIdx(idx)}
              >
                <span className="stage-temp">{stage.temp}</span>
                <div>
                  <strong>{stage.badge}</strong>
                  <small>{stage.title}</small>
                </div>
              </button>
            ))}
          </div>

          <div key={damageIdx} className={`damage-visual-panel stage-${activeDamage.id} view-transition`}>
            <div className="cell-animation-stage">
              <div className="sky-strip">
                {activeDamage.id === "safe" ? (
                  <span className="sky-badge warm"><Sun size={15} /> {activeDamage.sky}</span>
                ) : activeDamage.id === "chilling" ? (
                  <span className="sky-badge chill"><Wind size={15} /> {activeDamage.sky}</span>
                ) : (
                  <span className="sky-badge frost"><CloudSnow size={15} /> {activeDamage.sky}</span>
                )}
              </div>

              <div className="animated-plant-cell">
                <div className={`cell-membrane ${activeDamage.id}`}>
                  <div className="cell-nucleus">
                    {activeDamage.id === "safe" && <Sprout size={28} />}
                    {activeDamage.id === "chilling" && <ThermometerSnowflake size={28} />}
                    {activeDamage.id === "frost" && <Snowflake size={28} />}
                  </div>
                  {activeDamage.id !== "safe" && (
                    <div className="ice-crystals">
                      <span className="crystal c1"><Snowflake size={14} /></span>
                      <span className="crystal c2"><Snowflake size={12} /></span>
                      <span className="crystal c3"><Snowflake size={15} /></span>
                      <span className="crystal c4"><Snowflake size={11} /></span>
                    </div>
                  )}
                </div>
                <div className="cell-caption">{activeDamage.caption}</div>
              </div>
            </div>

            <div className="damage-explanation">
              <div className="damage-pill" style={{ background: `${activeDamage.color}18`, color: activeDamage.color }}>
                {activeDamage.temp} • {activeDamage.badge}
              </div>
              <h3>{activeDamage.title}</h3>
              <p>{activeDamage.summary}</p>
              <ul className="damage-effects">
                {activeDamage.effects.map((eff) => (
                  <li key={eff}>
                    <CheckCircle2 size={15} style={{ color: activeDamage.color, flexShrink: 0 }} />
                    <span>{eff}</span>
                  </li>
                ))}
              </ul>
            </div>
          </div>
        </div>
      </section>

      {/* SECTION 2: ANIMATED APPLICATION USAGE — HOW TO WORK IN FROSTGUARD */}
      <section id="how-it-works" className="home-section">
        <div className="section-head-row">
          <div>
            <span className="section-tag">
              <Play size={14} />
              <span>{t.wfTag}</span>
            </span>
            <h2>{t.wfHeading}</h2>
            <p>{t.wfSub}</p>
          </div>
          <button
            type="button"
            className="btn-secondary"
            onClick={() => setAutoPlay((p) => !p)}
          >
            {autoPlay ? t.pauseTour : t.autoPlayTour}
          </button>
        </div>

        <div className="workflow-stage-grid">
          <div className="workflow-steps-list">
            {workflowSteps.map((item, idx) => {
              const Icon = item.icon;
              const isCurrent = idx === activeStep;
              return (
                <button
                  key={item.step}
                  type="button"
                  className={`workflow-step-card ${isCurrent ? "active" : ""}`}
                  onClick={() => {
                    setAutoPlay(false);
                    setActiveStep(idx);
                  }}
                >
                  <div className="wf-step-num">{item.step}</div>
                  <div className="wf-step-text">
                    <strong>{item.title}</strong>
                    <span>{item.caption}</span>
                  </div>
                  <Icon size={18} className="wf-step-icon" />
                  {isCurrent && autoPlay && <div className="wf-progress-bar" key={activeStep} />}
                </button>
              );
            })}
          </div>

          <div className="workflow-animator-card">
            <div className="wf-anim-canvas" key={activeStep}>
              {activeStep === 0 && (
                <div className="anim-scene scene-gps">
                  <div className="radar-ring r1" />
                  <div className="radar-ring r2" />
                  <div className="radar-core">
                    <LocateFixed size={26} />
                  </div>
                  <div className="floating-tag t1">{t.liveLocationBadge}</div>
                  <div className="floating-tag t2">{t.statesCoveredPill}</div>
                </div>
              )}

              {activeStep === 1 && (
                <div className="anim-scene scene-weather">
                  <div className="thermo-track">
                    <div className="thermo-fill" />
                  </div>
                  <div className="weather-wave-cards">
                    <div className="mini-stat"><ThermometerSnowflake size={15} /> {t.currentTemp}: 11.4°C</div>
                    <div className="mini-stat"><Droplets size={15} /> {t.topsoilMoisture}: 0.21</div>
                    <div className="mini-stat"><Wind size={15} /> 1.4 m/s</div>
                  </div>
                </div>
              )}

              {activeStep === 2 && (
                <div className="anim-scene scene-alert">
                  <div className="alert-pulse-badge">
                    <BellRing size={26} />
                  </div>
                  <div className="threshold-bar">
                    <span>{t.cropStressLimit}: 13°C</span>
                    <div className="threshold-line" />
                  </div>
                  <div className="floating-tag t-warn">{t.alertsSub}</div>
                </div>
              )}

              {activeStep === 3 && (
                <div className="anim-scene scene-protect">
                  <div className="shield-glow">
                    <ShieldCheck size={32} />
                  </div>
                  <div className="heat-waves">
                    <span className="hw h1" />
                    <span className="hw h2" />
                    <span className="hw h3" />
                  </div>
                  <div className="floating-tag t-safe">+1.8°C Canopy Buffer</div>
                </div>
              )}
            </div>

            <div className="wf-anim-body">
              <div className="wf-anim-meta">
                <span className="nav-pill">#{currentStep.step}</span>
                <span className="wf-stat-chip">
                  <StepIcon size={14} />
                  <span>{currentStep.visualStat}</span>
                </span>
              </div>
              <h3>{currentStep.visualTitle}</h3>
              <p>{currentStep.detail}</p>
              <div className="wf-cta-row">
                {isAuthenticated ? (
                  <button type="button" className="btn-primary" onClick={onOpenMap}>
                    <span>{t.tryLiveMapCta}</span>
                    <ArrowRight size={15} />
                  </button>
                ) : (
                  <button type="button" className="btn-primary" onClick={onScrollToAuth}>
                    <span>{t.signInToStartCta}</span>
                    <ArrowRight size={15} />
                  </button>
                )}
              </div>
            </div>
          </div>
        </div>
      </section>
    </div>
  );
};
