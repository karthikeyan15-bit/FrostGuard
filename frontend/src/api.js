const API_BASE = (import.meta.env.VITE_API_BASE_URL || import.meta.env.VITE_API_URL || "").replace(/\/$/, "");

async function cognitoRequest(region, target, body) {
  const res = await fetch(`https://cognito-idp.${region}.amazonaws.com/`, {
    method: "POST",
    headers: {
      "Content-Type": "application/x-amz-json-1.1",
      "X-Amz-Target": `AWSCognitoIdentityProviderService.${target}`,
    },
    body: JSON.stringify(body),
  });
  const data = await res.json().catch(() => ({}));
  if (!res.ok) {
    throw new Error(data.message || data.__type || `Cognito request failed (${res.status})`);
  }
  return data;
}

function getToken() {
  return localStorage.getItem("frostguard_token");
}

export function setToken(token) {
  if (token) {
    localStorage.setItem("frostguard_token", token);
  } else {
    localStorage.removeItem("frostguard_token");
  }
}

async function request(path, options = {}) {
  const token = getToken();
  const headers = {
    "Content-Type": "application/json",
    ...(options.headers || {}),
  };
  if (token) {
    headers["Authorization"] = `Bearer ${token}`;
  }

  const res = await fetch(`${API_BASE}${path}`, { ...options, headers });
  if (!res.ok) {
    let msg = `Request failed (${res.status})`;
    try {
      const err = await res.json();
      if (err && err.detail) {
        msg = typeof err.detail === "string" ? err.detail : JSON.stringify(err.detail);
      }
    } catch {
      // ignore
    }
    throw new Error(msg);
  }
  return res.json();
}

export const api = {
  health: () => request("/api/health"),

  authConfig: () => request("/api/auth/config"),

  signup: (payload) =>
    request("/api/auth/signup", { method: "POST", body: JSON.stringify(payload) }),

  login: (payload) =>
    request("/api/auth/login", { method: "POST", body: JSON.stringify(payload) }),

  googleLogin: (payload) =>
    request("/api/auth/google", { method: "POST", body: JSON.stringify(payload) }),

  me: () => request("/api/auth/me"),

  updateLanguage: (preferred_language) =>
    request("/api/auth/language", { method: "PATCH", body: JSON.stringify({ preferred_language }) }),

  searchLocations: (q) => request(`/api/locations/search?q=${encodeURIComponent(q)}`),

  detectLiveLocation: () => request("/api/locations/detect"),

  reverseLocation: (lat, lon) =>
    request(`/api/locations/reverse?lat=${encodeURIComponent(lat)}&lon=${encodeURIComponent(lon)}`),

  listCrops: () => request("/api/crops"),

  listFarms: () => request("/api/farms"),

  createFarm: (payload) =>
    request("/api/farms", { method: "POST", body: JSON.stringify(payload) }),

  updateFarm: (farmId, payload) =>
    request(`/api/farms/${farmId}`, { method: "PATCH", body: JSON.stringify(payload) }),

  deleteFarm: (farmId) =>
    request(`/api/farms/${farmId}`, { method: "DELETE" }),

  farmsOverview: () => request("/api/farms/overview"),

  assessLocation: (payload) =>
    request("/api/intelligence/assess", { method: "POST", body: JSON.stringify(payload) }),

  listAlerts: (language = "en") => request(`/api/alerts?language=${encodeURIComponent(language)}`),

  translateUi: (texts, language) =>
    request("/api/translate/ui", { method: "POST", body: JSON.stringify({ texts, language }) }),

  translateAssessment: (assessment, language) =>
    request("/api/translate/assessment", { method: "POST", body: JSON.stringify({ assessment, language }) }),

  acknowledgeAlert: (alertId, acknowledged = true) =>
    request(`/api/alerts/${alertId}`, {
      method: "PATCH",
      body: JSON.stringify({ acknowledged }),
    }),

  listRiskHistory: () => request("/api/risk-history"),

  clearRiskHistory: () => request("/api/risk-history", { method: "DELETE" }),

  advisorChat: (payload) =>
    request("/api/advisor/chat", {
      method: "POST",
      body: JSON.stringify(payload),
    }),

  cognitoLogin: async ({ email, password, clientId, region }) => {
    const data = await cognitoRequest(region, "InitiateAuth", {
      AuthFlow: "USER_PASSWORD_AUTH",
      ClientId: clientId,
      AuthParameters: { USERNAME: email, PASSWORD: password },
    });
    const token = data.AuthenticationResult && (data.AuthenticationResult.IdToken || data.AuthenticationResult.AccessToken);
    if (!token) throw new Error("Cognito challenge returned; ensure USER_PASSWORD_AUTH is enabled.");
    return token;
  },

  cognitoSignup: ({ name, email, password, clientId, region }) =>
    cognitoRequest(region, "SignUp", {
      ClientId: clientId,
      Username: email,
      Password: password,
      UserAttributes: [
        { Name: "email", Value: email },
        { Name: "name", Value: name },
      ],
    }),

  cognitoConfirmSignup: ({ email, code, clientId, region }) =>
    cognitoRequest(region, "ConfirmSignUp", {
      ClientId: clientId,
      Username: email,
      ConfirmationCode: code,
    }),
};
