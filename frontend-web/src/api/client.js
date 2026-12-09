const API_BASE_URL = (import.meta.env.VITE_API_BASE_URL || 'http://localhost:8000/api').replace(/\/$/, '');
let csrfToken = null;

export class ApiError extends Error {
  constructor(message, { status, data } = {}) {
    super(message);
    this.name = 'ApiError';
    this.status = status;
    this.data = data;
  }
}

function getErrorMessage(data, fallback) {
  if (typeof data === 'string' && data.trim()) return data;
  if (data && typeof data === 'object') {
    if (typeof data.detail === 'string') return data.detail;
    if (typeof data.error === 'string') return data.error;
    if (typeof data.message === 'string') return data.message;

    const firstValue = Object.values(data).flat(Infinity).find((value) => typeof value === 'string');
    if (firstValue) return firstValue;
  }
  return fallback;
}

/** Shared Fetch wrapper for all Django REST Framework requests. */
export async function apiFetch(endpoint, options = {}) {
  const { method = 'GET', body, headers: customHeaders, signal, ...fetchOptions } = options;
  const headers = new Headers(customHeaders || {});
  headers.set('Accept', 'application/json');
  const requestMethod = method.toUpperCase();
  if (!['GET', 'HEAD', 'OPTIONS', 'TRACE'].includes(requestMethod)) {
    headers.set('X-CSRFToken', await getCsrfToken());
  }

  let requestBody;
  if (body !== undefined) {
    if (typeof FormData !== 'undefined' && body instanceof FormData) {
      requestBody = body;
    } else {
      if (!headers.has('Content-Type')) headers.set('Content-Type', 'application/json');
      requestBody = typeof body === 'string' ? body : JSON.stringify(body);
    }
  }

  const response = await fetch(`${API_BASE_URL}${endpoint}`, {
    ...fetchOptions,
    method: requestMethod,
    headers,
    body: requestBody,
    credentials: 'include',
    signal,
  });

  let data = null;
  if (response.status !== 204) {
    const responseText = await response.text();
    if (responseText) {
      const contentType = response.headers.get('content-type') || '';
      if (contentType.includes('application/json')) {
        try {
          data = JSON.parse(responseText);
        } catch {
          data = responseText;
        }
      } else {
        data = responseText;
      }
    }
  }

  if (!response.ok) {
    throw new ApiError(
      getErrorMessage(data, `Request thất bại (${response.status})`),
      { status: response.status, data },
    );
  }

  return data;
}

async function getCsrfToken() {
  if (csrfToken) return csrfToken;
  const response = await fetch(`${API_BASE_URL}/auth/csrf/`, {
    headers: { Accept: 'application/json' },
    credentials: 'include',
  });
  const data = await response.json();
  if (!response.ok || !data.csrfToken) {
    throw new ApiError(getErrorMessage(data, 'Không thể khởi tạo phiên bảo mật.'), {
      status: response.status,
      data,
    });
  }
  csrfToken = data.csrfToken;
  return csrfToken;
}

const unwrap = (data) => data?.results ?? data;

const LOGIN_ENDPOINTS = {
  patient: '/TaiKhoanBenhNhan/login/',
  staff: '/TaiKhoanNhanSu/login/',
  admin: '/TaiKhoanQuanTri/login/',
};

const ADMIN_RESOURCES = {
  staff: 'admin/staff',
  patients: 'admin/patients',
  departments: 'admin/departments',
  schedules: 'admin/schedules',
  slots: 'admin/slots',
  appointments: 'admin/appointments',
  auditLogs: 'admin/audit-logs',
  notifications: 'admin/notifications',
};

function adminResourcePath(resource) {
  const path = ADMIN_RESOURCES[resource];
  if (!path) throw new Error(`Tài nguyên quản trị không hợp lệ: ${resource}`);
  return `/${path}/`;
}

export const hospitalApi = {
  async patientAppointments({ signal } = {}) {
    return unwrap(await apiFetch('/mobile/patient/appointments/', { signal }));
  },
  async patientNotifications({ signal } = {}) {
    return unwrap(await apiFetch('/mobile/patient/notifications/', { signal }));
  },
  async patientInvoices({ signal } = {}) {
    return unwrap(await apiFetch('/mobile/patient/invoices/', { signal }));
  },
  async patientIntake(sessionId, { signal } = {}) {
    return apiFetch(`/mobile/patient/sessions/${encodeURIComponent(sessionId)}/intake/`, { signal });
  },
  async savePatientIntake(sessionId, payload) {
    return apiFetch(`/mobile/patient/sessions/${encodeURIComponent(sessionId)}/intake/`, { method: 'PUT', body: payload });
  },
  async patientOverview({ signal } = {}) {
    const data = await apiFetch('/mobile/patient/overview/', { signal });
    return {
      ...data,
      nextAppointment: data.patient?.nextAppointment,
      health: data.healthMetrics || [],
      records: (data.medicalRecords || []).map((record) => ({
        ...record,
        status: record.result || 'Đã có kết quả',
      })),
    };
  },
  async patientAppointmentOptions({ signal } = {}) {
    return unwrap(await apiFetch('/mobile/patient/appointment-options/', { signal }));
  },
  async staffSessions({ signal } = {}) {
    return apiFetch('/staff/sessions/', { signal });
  },
  async staffSession(sessionId, { signal } = {}) {
    return apiFetch(`/staff/sessions/${encodeURIComponent(sessionId)}/`, { signal });
  },
  async staffAppointments({ date, signal } = {}) {
    const query = date ? `?date=${encodeURIComponent(date)}` : '';
    return apiFetch(`/staff/appointments/${query}`, { signal });
  },
  async staffReceptionSummary({ signal } = {}) {
    return apiFetch('/staff/reception/summary/', { signal });
  },
  async staffPatients({ query = '', signal } = {}) {
    const params = query ? `?q=${encodeURIComponent(query)}` : '';
    return apiFetch(`/staff/patients/${params}`, { signal });
  },
  async staffDoctors({ signal } = {}) {
    return apiFetch('/staff/doctors/', { signal });
  },
  async createStaffPatient(payload) {
    return apiFetch('/staff/patients/', { method: 'POST', body: payload });
  },
  async createWalkIn(payload) {
    return apiFetch('/staff/walk-ins/', { method: 'POST', body: payload });
  },
  async checkInAppointment(appointmentId) {
    return apiFetch(`/staff/appointments/${encodeURIComponent(appointmentId)}/check-in/`, { method: 'POST', body: {} });
  },
  async saveStaffIntake(sessionId, payload) {
    return apiFetch(`/staff/sessions/${encodeURIComponent(sessionId)}/intake/`, { method: 'PUT', body: payload });
  },
  async saveStaffVitals(sessionId, payload) {
    return apiFetch(`/staff/sessions/${encodeURIComponent(sessionId)}/vitals/`, { method: 'PUT', body: payload });
  },
  async saveStaffConclusion(sessionId, payload) {
    return apiFetch(`/staff/sessions/${encodeURIComponent(sessionId)}/conclusion/`, { method: 'PUT', body: payload });
  },
  async authSession() {
    return apiFetch('/auth/session/');
  },
  async accountProfile({ signal } = {}) {
    return apiFetch('/auth/profile/', { signal });
  },
  async updatePatientProfile(payload) {
    return apiFetch('/auth/profile/', { method: 'PATCH', body: payload });
  },
  async changePassword(payload) {
    return apiFetch('/auth/change-password/', { method: 'POST', body: payload });
  },
  async adminOverview({ signal } = {}) {
    return apiFetch('/admin/overview/', { signal });
  },
  async adminCollection(resource, { page = 1, pageSize = 50, signal, ...filters } = {}) {
    const params = new URLSearchParams({ page: String(page), pageSize: String(pageSize) });
    Object.entries(filters).forEach(([key, value]) => {
      if (value !== undefined && value !== null && value !== '') params.set(key, String(value));
    });
    return apiFetch(`${adminResourcePath(resource)}?${params.toString()}`, { signal });
  },
  async adminCreate(resource, payload) {
    return apiFetch(adminResourcePath(resource), { method: 'POST', body: payload });
  },
  async adminUpdate(resource, id, payload) {
    return apiFetch(`${adminResourcePath(resource)}${encodeURIComponent(id)}/`, { method: 'PATCH', body: payload });
  },
  async adminDeactivateSlotsForDate(date) {
    return apiFetch(adminResourcePath('slots'), { method: 'PATCH', body: { date, active: false } });
  },
  async adminCancelAppointment(appointmentId, reason) {
    return apiFetch(`${adminResourcePath('appointments')}${encodeURIComponent(appointmentId)}/cancel/`, { method: 'POST', body: { reason } });
  },
  async logout() {
    try {
      return await apiFetch('/auth/logout/', { method: 'POST', body: {} });
    } finally {
      csrfToken = null;
    }
  },
  async login(role, body) {
    const endpoint = LOGIN_ENDPOINTS[role];
    if (!endpoint) throw new Error(`Role không hợp lệ: ${role}`);

    return apiFetch(endpoint, { method: 'POST', body });
  },
  async registerPatient(payload) {
    return apiFetch('/TaiKhoanBenhNhan/register/', { method: 'POST', body: payload });
  },
  async createAppointment(payload) {
    return apiFetch('/mobile/patient/appointments/', { method: 'POST', body: payload });
  },
  async cancelPatientAppointment(appointmentId) {
    return apiFetch(`/mobile/patient/appointments/${encodeURIComponent(appointmentId)}/`, { method: 'DELETE' });
  },
};
