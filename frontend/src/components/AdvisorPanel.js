import React, { useEffect, useRef, useState } from "react";
import { Bot, Globe, Send, Trash2, User as UserIcon, X } from "lucide-react";
import { api } from "../api";
import { INDIAN_LANGUAGES, useUiTranslations } from "../i18n";

function renderFormattedText(text) {
  const parts = String(text || "").split(/(\*\*[^*]+\*\*|`[^`]+`)/g);
  return parts.map((part, i) => {
    if (part.startsWith("**") && part.endsWith("**")) {
      return <strong key={i}>{part.slice(2, -2)}</strong>;
    }
    if (part.startsWith("`") && part.endsWith("`")) {
      return (
        <code
          key={i}
          style={{
            background: "#e0f2fe",
            color: "#0369a1",
            padding: "1px 5px",
            borderRadius: 4,
            fontSize: "0.9em",
          }}
        >
          {part.slice(1, -1)}
        </code>
      );
    }
    return <React.Fragment key={i}>{part}</React.Fragment>;
  });
}

export const AdvisorPanel = ({
  assessment,
  farmId,
  language = "en",
  onLanguageChange,
  externalPrompt,
  onExternalPromptHandled,
  sharedMessages,
  onMessagesChange,
  onClearSession,
  variant = "full",
  onClose,
}) => {
  const [localMessages, setLocalMessages] = useState([]);
  const messages = sharedMessages !== undefined ? sharedMessages : localMessages;
  const updateMessages = onMessagesChange || setLocalMessages;

  const [input, setInput] = useState("");
  const [loading, setLoading] = useState(false);
  const bottomRef = useRef(null);

  const t = useUiTranslations(language);
  const langObj = INDIAN_LANGUAGES.find((l) => l.code === language) || INDIAN_LANGUAGES[0];

  useEffect(() => {
    if (bottomRef.current) {
      bottomRef.current.scrollIntoView({ behavior: "smooth" });
    }
  }, [messages.length, loading]);

  const ask = async (questionText) => {
    const q = questionText.trim();
    if (!q || loading || !assessment) return;

    const nowTime = new Date().toLocaleTimeString([], { hour: "2-digit", minute: "2-digit" });
    const userMsg = { role: "user", content: q, time: nowTime };
    const nextHistory = [...messages, userMsg];
    updateMessages(nextHistory);
    setInput("");
    setLoading(true);

    try {
      const res = await api.advisorChat({
        question: q,
        latitude: assessment.location.latitude,
        longitude: assessment.location.longitude,
        location_name: assessment.location.name,
        crop_id: assessment.crop.id,
        growth_stage: assessment.crop.selected_stage,
        farm_id: farmId,
        language,
        history: nextHistory.slice(-6).map((m) => ({ role: m.role, content: m.content })),
      });
      updateMessages([
        ...nextHistory,
        {
          role: "assistant",
          content: res.answer,
          engine: res.engine,
          sources: res.sources,
          time: new Date().toLocaleTimeString([], { hour: "2-digit", minute: "2-digit" }),
        },
      ]);
    } catch (err) {
      updateMessages([
        ...nextHistory,
        {
          role: "assistant",
          content: err instanceof Error ? err.message : "Unable to reach AI Chatbot right now.",
          time: new Date().toLocaleTimeString([], { hour: "2-digit", minute: "2-digit" }),
        },
      ]);
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    if (externalPrompt && externalPrompt.text && assessment) {
      ask(externalPrompt.text);
      if (onExternalPromptHandled) onExternalPromptHandled();
    }
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [externalPrompt]);

  const isDrawer = variant === "drawer";

  return (
    <div className={isDrawer ? "chatbot-drawer-inner" : "advisor-card chatbot-full"}>
      <div className="advisor-header">
        <div className="advisor-title">
          <div className="advisor-icon">
            <Bot size={18} />
          </div>
          <div>
            <h3>{t.chatbotTitle || t.advisorHeading}</h3>
            <p>
              {assessment
                ? `${assessment.location.name.split(",")[0]} • ${assessment.crop.name} (${assessment.crop.selected_stage}) • ${assessment.climate.current.temperature_c}°C`
                : t.advisorSelectPrompt}
            </p>
          </div>
        </div>

        <div style={{ display: "flex", alignItems: "center", gap: 6, flexWrap: "nowrap" }}>
          <div className="lang-picker">
            <Globe size={13} />
            <select
              aria-label="Chatbot Response Language"
              value={language}
              onChange={(e) => onLanguageChange && onLanguageChange(e.target.value)}
            >
              {INDIAN_LANGUAGES.map((l) => (
                <option key={l.code} value={l.code}>
                  {l.native}
                </option>
              ))}
            </select>
          </div>

          <button
            type="button"
            className="btn-secondary chatbot-clear-btn"
            disabled={messages.length === 0 || loading}
            title={t.deleteChatBtn || "Delete Chat"}
            onClick={() => {
              if (onClearSession) {
                onClearSession();
              } else {
                updateMessages([]);
              }
            }}
          >
            <Trash2 size={13} />
            {!isDrawer && <span>{t.deleteChatBtn || "Delete Chat"}</span>}
          </button>

          {isDrawer && onClose && (
            <button type="button" className="icon-btn" title="Close" onClick={onClose}>
              <X size={15} />
            </button>
          )}
        </div>
      </div>

      <div className={isDrawer ? "chat-thread drawer-thread" : "chat-thread"}>
        {/* Initial AI Greeting Bubble */}
        <div className="chat-bubble assistant">
          <div className="bubble-avatar">
            <Bot size={15} />
          </div>
          <div className="bubble-body">
            <div className="bubble-text">
              <p style={{ margin: "0 0 6px" }}>{t.chatbotGreeting || t.advisorEmptyHint}</p>
              {assessment && (
                <div style={{ fontSize: 12, color: "var(--frost-deep)", fontWeight: 600 }}>
                  {assessment.location.name} • {assessment.crop.name} ({assessment.crop.selected_stage}) •{" "}
                  {assessment.risk_assessment.forecast_tmin_c}°C
                </div>
              )}
            </div>
            <div className="bubble-meta">
              <span>{t.freshSessionBadge || "New Chat Session"} • {langObj.native}</span>
            </div>
          </div>
        </div>

        {messages.map((m, idx) => (
          <div key={idx} className={`chat-bubble ${m.role}`}>
            <div className="bubble-avatar">
              {m.role === "user" ? <UserIcon size={15} /> : <Bot size={15} />}
            </div>
            <div className="bubble-body">
              <div className="bubble-text" style={{ whiteSpace: "pre-wrap" }}>
                {renderFormattedText(m.content)}
              </div>
              <div className="bubble-meta">
                {m.time && <span>{m.time}</span>}
                {m.engine && <span> • {m.engine}</span>}
                {m.sources && m.sources.length > 0 && <span> • {m.sources.slice(0, 2).join(" | ")}</span>}
              </div>
            </div>
          </div>
        ))}

        {loading && (
          <div className="chat-bubble assistant">
            <div className="bubble-avatar">
              <Bot size={15} />
            </div>
            <div className="bubble-body">
              <div className="typing-dots" aria-label="Thinking">
                <span />
                <span />
                <span />
              </div>
            </div>
          </div>
        )}
        <div ref={bottomRef} />
      </div>

      <div className="quick-prompts">
        {[t.quickPrompt1, t.quickPrompt2, t.quickPrompt3].map((p) => (
          <button
            key={p}
            type="button"
            className="chip-btn"
            onClick={() => ask(p)}
            disabled={loading || !assessment}
          >
            {p}
          </button>
        ))}
      </div>

      <form
        className="chat-input-row"
        onSubmit={(e) => {
          e.preventDefault();
          ask(input);
        }}
      >
        <input
          type="text"
          value={input}
          onChange={(e) => setInput(e.target.value)}
          placeholder={t.advisorPlaceholder}
          disabled={loading || !assessment}
        />
        <button type="submit" className="btn-primary" disabled={loading || !input.trim() || !assessment}>
          <Send size={15} />
          <span>{t.askAdvisor}</span>
        </button>
      </form>
    </div>
  );
};
