import React, { useEffect, useState } from "react";
import { CheckCircle2, Circle, Clock, ShieldCheck, Sparkles, Wrench } from "lucide-react";
import { useUiTranslations } from "../i18n";

function priorityClass(priority) {
  switch (priority) {
    case "URGENT":
      return "CRITICAL";
    case "RECOMMENDED":
      return "MODERATE";
    case "PREVENTIVE":
      return "GUARDED";
    default:
      return "LOW";
  }
}

export const RemedyPanel = ({ assessment, language = "en", onAskRemedy }) => {
  const [completedIds, setCompletedIds] = useState({});
  const t = useUiTranslations(language);

  const locationKey = assessment
    ? `${assessment.location.latitude}-${assessment.location.longitude}-${assessment.crop.id}-${assessment.crop.selected_stage}`
    : "";

  useEffect(() => {
    setCompletedIds({});
  }, [locationKey]);

  if (!assessment || !assessment.risk_assessment || !assessment.risk_assessment.remedy_plan) {
    return null;
  }

  const { remedy_plan: plan } = assessment.risk_assessment;
  const remedies = plan.remedies || [];
  const doneCount = remedies.filter((r) => completedIds[r.id]).length;

  const toggleDone = (id) => {
    setCompletedIds((prev) => ({ ...prev, [id]: !prev[id] }));
  };

  return (
    <section className="remedy-card">
      <div className="remedy-header">
        <div className="remedy-title-wrap">
          <div className="remedy-icon">
            <Wrench size={18} />
          </div>
          <div>
            <h3>{t.remedyHeading}</h3>
            <p>{plan.anticipated_problem}</p>
          </div>
        </div>

        <div className="remedy-badges">
          <span className="nav-pill">
            <ShieldCheck size={13} style={{ marginRight: 5, verticalAlign: "text-bottom" }} />
            {t.bufferLabel}: {plan.estimated_protection_buffer}
          </span>
          <span className="remedy-progress-pill">
            {doneCount} / {remedies.length} {t.doneLabel}
          </span>
        </div>
      </div>

      <div className="remedy-grid">
        {remedies.map((rem) => {
          const isDone = Boolean(completedIds[rem.id]);
          return (
            <div key={rem.id} className={`remedy-item ${isDone ? "done" : ""}`}>
              <div className="remedy-item-top">
                <div style={{ display: "flex", alignItems: "center", gap: 8, flexWrap: "wrap" }}>
                  <span className={`risk-badge ${priorityClass(rem.priority)}`}>{rem.priority}</span>
                  <span className="remedy-time">
                    <Clock size={12} />
                    <span>{rem.timing}</span>
                  </span>
                </div>

                <button
                  type="button"
                  className={`remedy-check-btn ${isDone ? "checked" : ""}`}
                  onClick={() => toggleDone(rem.id)}
                >
                  {isDone ? <CheckCircle2 size={15} /> : <Circle size={15} />}
                  <span>{isDone ? t.completedLabel : t.markDone}</span>
                </button>
              </div>

              <h4>{rem.title}</h4>
              <p className="remedy-action">{rem.action}</p>

              <div className="remedy-specs">
                <div>
                  <small>{t.doseSpecLabel}</small>
                  <strong>{rem.dosage_or_metric}</strong>
                </div>
                <div>
                  <small>{t.expectedProtLabel}</small>
                  <strong>{rem.expected_gain}</strong>
                </div>
              </div>

              <p className="remedy-why">
                <strong>{t.whyHelpsLabel}</strong> {rem.why_it_works}
              </p>

              {onAskRemedy && (
                <button
                  type="button"
                  className="remedy-ask-btn"
                  onClick={() =>
                    onAskRemedy(
                      `Give exact step-by-step field instructions and quantities per acre for "${rem.title}" (${rem.dosage_or_metric}) for my ${assessment.crop.name} (${assessment.crop.selected_stage}) at ${assessment.location.name}.`
                    )
                  }
                >
                  <Sparkles size={13} />
                  <span>{t.askPerAcreBtn}</span>
                </button>
              )}
            </div>
          );
        })}
      </div>
    </section>
  );
};
