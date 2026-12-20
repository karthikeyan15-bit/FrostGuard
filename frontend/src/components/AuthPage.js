import React, { useEffect, useRef, useState } from "react";
import {
  ArrowRight,
  BellRing,
  CheckCircle2,
  CloudRainWind,
  Globe,
  Lock,
  Mail,
  MapPin,
  ShieldCheck,
  Snowflake,
  User as UserIcon,
} from "lucide-react";
import { api, setToken } from "../api";
import { ALL_INDIA_STATES } from "../data/indiaRegions";
import { INDIAN_LANGUAGES, useUiTranslations } from "../i18n";

const INDIA_REGIONS = ALL_INDIA_STATES.map((s) => s.state);

export const AuthPage = ({ onAuthSuccess, language = "en", onLanguageChange }) => {
  const [mode, setMode] = useState("login");
  const [name, setName] = useState("");
  const [email, setEmail] = useState("");
  const [password, setPassword] = useState("");
  const [district, setDistrict] = useState("Maharashtra");
  const [confirmPending, setConfirmPending] = useState(false);
  const [confirmCode, setConfirmCode] = useState("");
  const [cognitoCfg, setCognitoCfg] = useState(() => {
    const poolId = (import.meta.env.VITE_COGNITO_USER_POOL_ID || "").trim();
    const clientId = (import.meta.env.VITE_COGNITO_CLIENT_ID || "").trim();
    const region =
      (import.meta.env.VITE_COGNITO_REGION || "").trim() ||
      (poolId.includes("_") ? poolId.split("_")[0] : "us-east-1");
    return poolId && clientId ? { poolId, clientId, region } : null;
  });
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState(null);
  const [googleClientId, setGoogleClientId] = useState(null);
  const googleBtnRef = useRef(null);
  const t = useUiTranslations(language);

  useEffect(() => {
    const envClientId = (import.meta.env.VITE_GOOGLE_CLIENT_ID || "").trim();
    api
      .authConfig()
      .then((cfg) => {
        if (cfg.google_oauth_enabled && cfg.google_client_id) {
          setGoogleClientId(cfg.google_client_id);
        } else if (envClientId) {
          setGoogleClientId(envClientId);
        }
        if (cfg.cognito_enabled && cfg.cognito_user_pool_id && cfg.cognito_client_id) {
          setCognitoCfg({
            poolId: cfg.cognito_user_pool_id,
            clientId: cfg.cognito_client_id,
            region: cfg.cognito_region || "us-east-1",
          });
        }
      })
      .catch(() => {
        if (envClientId) setGoogleClientId(envClientId);
      });
  }, []);

  useEffect(() => {
    if (!googleClientId || !googleBtnRef.current) return;
    let cancelled = false;

    const tryInitGoogle = () => {
      if (cancelled || !googleBtnRef.current) return false;
      const gsi = window.google && window.google.accounts && window.google.accounts.id;
      if (!gsi) return false;
      gsi.initialize({
        client_id: googleClientId,
        callback: async (resp) => {
          if (!resp.credential) return;
          setLoading(true);
          setError(null);
          try {
            const data = await api.googleLogin({ credential: resp.credential });
            setToken(data.access_token);
            onAuthSuccess(data.user);
          } catch (err) {
            setError(err instanceof Error ? err.message : "Google Sign-In failed");
          } finally {
            setLoading(false);
          }
        },
      });
      googleBtnRef.current.innerHTML = "";
      gsi.renderButton(googleBtnRef.current, {
        theme: "outline",
        size: "large",
        shape: "rectangular",
        width: 350,
        text: mode === "login" ? "signin_with" : "signup_with",
      });
      return true;
    };

    if (!tryInitGoogle()) {
      const timer = window.setInterval(() => {
        if (tryInitGoogle()) window.clearInterval(timer);
      }, 400);
      return () => {
        cancelled = true;
        window.clearInterval(timer);
      };
    }
    return () => {
      cancelled = true;
    };
  }, [googleClientId, mode, onAuthSuccess]);

  const handleSubmit = async (e) => {
    e.preventDefault();
    setError(null);
    setLoading(true);
    try {
      if (cognitoCfg) {
        if (confirmPending) {
          await api.cognitoConfirmSignup({
            email,
            code: confirmCode.trim(),
            clientId: cognitoCfg.clientId,
            region: cognitoCfg.region,
          });
          setConfirmPending(false);
          const idToken = await api.cognitoLogin({
            email,
            password,
            clientId: cognitoCfg.clientId,
            region: cognitoCfg.region,
          });
          setToken(idToken);
          const u = await api.me();
          onAuthSuccess(u);
        } else if (mode === "login") {
          const idToken = await api.cognitoLogin({
            email,
            password,
            clientId: cognitoCfg.clientId,
            region: cognitoCfg.region,
          });
          setToken(idToken);
          const u = await api.me();
          onAuthSuccess(u);
        } else {
          const res = await api.cognitoSignup({
            name,
            email,
            password,
            district,
            clientId: cognitoCfg.clientId,
            region: cognitoCfg.region,
          });
          if (res.UserConfirmed) {
            const idToken = await api.cognitoLogin({
              email,
              password,
              clientId: cognitoCfg.clientId,
              region: cognitoCfg.region,
            });
            setToken(idToken);
            const u = await api.me();
            onAuthSuccess(u);
          } else {
            setConfirmPending(true);
          }
        }
      } else if (mode === "login") {
        const res = await api.login({ email, password });
        setToken(res.access_token);
        onAuthSuccess(res.user);
      } else {
        const res = await api.signup({
          name,
          email,
          password,
          district,
          preferred_language: language,
        });
        setToken(res.access_token);
        onAuthSuccess(res.user);
      }
    } catch (err) {
      setError(err instanceof Error ? err.message : "Authentication failed");
    } finally {
      setLoading(false);
    }
  };

  return (
    <div className="landing-page">
      <header className="landing-nav">
        <div className="landing-brand">
          <div className="landing-logo">
            <Snowflake size={20} />
          </div>
          <div>
            <strong>FrostGuard</strong>
            <span>{t.navBrandSub}</span>
          </div>
        </div>
        <div className="landing-nav-meta">
          <span className="nav-pill">{t.portalBadge}</span>
          <span className="nav-pill">{t.statesCoveredPill}</span>
          <div className="lang-picker">
            <Globe size={14} />
            <select
              aria-label="Select Language"
              value={language}
              onChange={(e) => onLanguageChange && onLanguageChange(e.target.value)}
            >
              {INDIAN_LANGUAGES.map((l) => (
                <option key={l.code} value={l.code}>
                  {l.native} ({l.label})
                </option>
              ))}
            </select>
          </div>
        </div>
      </header>

      <div className="landing-grid">
        <section className="landing-hero">
          <div className="hero-eyebrow">
            <ShieldCheck size={15} />
            <span>{t.heroEyebrow}</span>
          </div>

          <h1>{t.heroTitle}</h1>

          <p className="hero-lead">{t.heroSubtitle}</p>

          <div className="pillar-list">
            <div className="pillar-card">
              <div className="pillar-icon">
                <MapPin size={18} />
              </div>
              <div>
                <h3>{t.pillar1Title}</h3>
                <p>{t.pillar1Desc}</p>
              </div>
            </div>

            <div className="pillar-card">
              <div className="pillar-icon">
                <CloudRainWind size={18} />
              </div>
              <div>
                <h3>{t.pillar2Title}</h3>
                <p>{t.pillar2Desc}</p>
              </div>
            </div>

            <div className="pillar-card">
              <div className="pillar-icon">
                <BellRing size={18} />
              </div>
              <div>
                <h3>{t.pillar3Title}</h3>
                <p>{t.pillar3Desc}</p>
              </div>
            </div>
          </div>

          <div className="trust-strip">
            <div>
              <CheckCircle2 size={15} />
              <span>{t.trust1}</span>
            </div>
            <div>
              <CheckCircle2 size={15} />
              <span>{t.trust2}</span>
            </div>
            <div>
              <CheckCircle2 size={15} />
              <span>{t.trust3}</span>
            </div>
          </div>
        </section>

        <section className="auth-panel-pro">
          <div className="auth-card-pro">
            <div className="auth-card-top">
              <h2>{mode === "login" ? t.signInTitle : t.signUpTitle}</h2>
              <p>{mode === "login" ? t.signInSub : t.signUpSub}</p>
            </div>

            <div className="auth-tabs">
              <button
                type="button"
                className={mode === "login" ? "active" : ""}
                onClick={() => {
                  setMode("login");
                  setError(null);
                }}
              >
                {t.signInTab}
              </button>
              <button
                type="button"
                className={mode === "signup" ? "active" : ""}
                onClick={() => {
                  setMode("signup");
                  setError(null);
                }}
              >
                {t.createAccountTab}
              </button>
            </div>

            {error && <div className="error-banner">{error}</div>}

            <form key={mode} onSubmit={handleSubmit} className="auth-form view-transition">
              {mode === "signup" && (
                <label className="field">
                  <span>{t.fullName}</span>
                  <div className="input-wrap">
                    <UserIcon size={16} />
                    <input
                      type="text"
                      required
                      placeholder={t.fullNamePlaceholder}
                      value={name}
                      onChange={(e) => setName(e.target.value)}
                    />
                  </div>
                </label>
              )}

              <label className="field">
                <span>{t.emailAddress}</span>
                <div className="input-wrap">
                  <Mail size={16} />
                  <input
                    type="email"
                    required
                    placeholder="name@example.com"
                    value={email}
                    onChange={(e) => setEmail(e.target.value)}
                  />
                </div>
              </label>

              <label className="field">
                <span>{t.passwordLabel}</span>
                <div className="input-wrap">
                  <Lock size={16} />
                  <input
                    type="password"
                    required
                    minLength={6}
                    placeholder={t.passwordPlaceholder}
                    value={password}
                    onChange={(e) => setPassword(e.target.value)}
                  />
                </div>
              </label>

              {mode === "signup" && (
                <label className="field">
                  <span>{t.stateUtLabel}</span>
                  <select value={district} onChange={(e) => setDistrict(e.target.value)}>
                    {INDIA_REGIONS.map((d) => (
                      <option key={d} value={d}>
                        {d}
                      </option>
                    ))}
                  </select>
                </label>
              )}

              {confirmPending && (
                <label className="field">
                  <span>Email Verification Code (Cognito)</span>
                  <div className="input-wrap">
                    <Lock size={16} />
                    <input
                      type="text"
                      required
                      placeholder="Enter 6-digit code from your email"
                      value={confirmCode}
                      onChange={(e) => setConfirmCode(e.target.value)}
                    />
                  </div>
                </label>
              )}

              <button type="submit" className="btn-primary full-width" disabled={loading}>
                <span>
                  {loading
                    ? t.pleaseWait
                    : confirmPending
                      ? "Verify & Sign In"
                      : mode === "login"
                        ? t.signInTab
                        : t.createAccountTab}
                </span>
                <ArrowRight size={16} />
              </button>
            </form>

            {googleClientId && (
              <>
                <div className="divider">
                  <span>{t.orDivider}</span>
                </div>
                <div className="google-btn-container">
                  <div ref={googleBtnRef} />
                </div>
              </>
            )}
          </div>
        </section>
      </div>
    </div>
  );
};
