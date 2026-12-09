const API_BASE_URL = (process.env.EXPO_PUBLIC_API_URL || 'http://10.0.2.2:8000/api').replace(/\/$/, '');

let sessionActive = false;
let csrfToken = null;

export function setSessionActive(active) {
  sessionActive = Boolean(active);
}

export function getSessionActive() {
  return sessionActive;
}

async function getCsrfToken() {
  if (csrfToken) return csrfToken;

  const response = await fetch(`${API_BASE_URL}/auth/csrf/`, {
    headers: { Accept: 'application/json' },
    credentials: 'include',
  });
  const data = await response.json();
  if (!response.ok || !data.csrfToken) {
    throw new Error(data.detail || 'Không thể khởi tạo phiên bảo mật.');
  }
  csrfToken = data.csrfToken;
  return csrfToken;
}

export async function apiFetch(endpoint, options = {}) {
  const { method = 'GET', body, headers: customHeaders, signal } = options;
  const headers = { Accept: 'application/json', ...(customHeaders || {}) };
  const requestMethod = method.toUpperCase();
  if (!['GET', 'HEAD', 'OPTIONS', 'TRACE'].includes(requestMethod)) {
    headers['X-CSRFToken'] = await getCsrfToken();
  }

  let requestBody;
  if (body !== undefined) {
    if (typeof FormData !== 'undefined' && body instanceof FormData) {
      requestBody = body;
    } else {
      headers['Content-Type'] = headers['Content-Type'] || 'application/json';
      requestBody = typeof body === 'string' ? body : JSON.stringify(body);
    }
  }

  let response;
  try {
    response = await fetch(`${API_BASE_URL}${endpoint}`, {
      method: requestMethod,
      headers,
      body: requestBody,
      signal,
      credentials: 'include',
    });
  } catch (cause) {
    const error = new Error(
      `Không thể kết nối Backend tại ${API_BASE_URL}. Hãy kiểm tra Django đang chạy và địa chỉ API.`,
    );
    error.cause = cause;
    throw error;
  }

  let data = null;
  if (response.status !== 204) {
    const responseText = await response.text();
    if (responseText) {
      try {
        data = JSON.parse(responseText);
      } catch {
        data = responseText;
      }
    }
  }

  if (!response.ok) {
    const message =
      (typeof data === 'object' && data && (data.detail || data.message)) ||
      (typeof data === 'string' && data) ||
      `Request thất bại (${response.status})`;
    const error = new Error(message);
    error.status = response.status;
    error.data = data;
    throw error;
  }

  return data;
}

const unwrap = (data) => data?.results ?? data;

export const patientApi = {
  async login({ username, password }) {
    return apiFetch('/mobile/auth/login/', {
      method: 'POST',
      body: { username: username?.trim(), password },
    });
  },

  async registerPatient(payload) {
    return apiFetch('/TaiKhoanBenhNhan/register/', {
      method: 'POST',
      body: payload,
    });
  },

  async session() {
    try {
      const session = await apiFetch('/auth/session/');
      return session.userType === 'patient' ? session : null;
    } catch (error) {
      if (error.status === 401 || error.status === 403) return null;
      throw error;
    }
  },

  async logout() {
    try {
      await apiFetch('/auth/logout/', { method: 'POST' });
    } finally {
      sessionActive = false;
      csrfToken = null;
    }
  },

  async overview({ signal } = {}) {
    return unwrap(await apiFetch('/mobile/patient/overview/', { signal }));
  },

  async profile({ signal } = {}) {
    return apiFetch('/auth/profile/', { signal });
  },

  async updateProfile(payload) {
    return apiFetch('/auth/profile/', { method: 'PATCH', body: payload });
  },

  async changePassword(payload) {
    return apiFetch('/auth/change-password/', { method: 'POST', body: payload });
  },

  async appointments({ signal } = {}) {
    return unwrap(await apiFetch('/mobile/patient/appointments/', { signal }));
  },

  async notifications({ signal } = {}) {
    return unwrap(await apiFetch('/mobile/patient/notifications/', { signal }));
  },

  async intake(sessionId, { signal } = {}) {
    return apiFetch(`/mobile/patient/sessions/${encodeURIComponent(sessionId)}/intake/`, { signal });
  },

  async saveIntake(sessionId, payload) {
    return apiFetch(`/mobile/patient/sessions/${encodeURIComponent(sessionId)}/intake/`, {
      method: 'PUT',
      body: payload,
    });
  },

  async invoices({ signal } = {}) {
    return unwrap(await apiFetch('/mobile/patient/invoices/', { signal }));
  },

  async appointmentOptions({ signal } = {}) {
    return unwrap(await apiFetch('/mobile/patient/appointment-options/', { signal }));
  },

  async createAppointment(payload) {
    return apiFetch('/mobile/patient/appointments/', {
      method: 'POST',
      body: payload,
    });
  },

  async cancelAppointment(appointmentId) {
    return apiFetch(`/mobile/patient/appointments/${encodeURIComponent(appointmentId)}/`, {
      method: 'DELETE',
    });
  },
};
