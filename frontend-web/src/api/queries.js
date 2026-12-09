import { useMutation, useQuery, useQueryClient } from '@tanstack/react-query';
import { hospitalApi } from './client';

const REFRESH_INTERVAL = 5_000;

export const hospitalQueryKeys = {
  patientAppointments: ['patient', 'appointments'],
  patientNotifications: ['patient', 'notifications'],
  patientOverview: ['patient', 'overview'],
  patientAppointmentOptions: ['patient', 'appointment-options'],
  patientInvoices: ['patient', 'invoices'],
  accountProfile: ['account', 'profile'],
  patientIntake: (sessionId) => ['patient', 'intake', sessionId],
  staffSessions: ['staff', 'sessions'],
  staffSession: (sessionId) => ['staff', 'session', sessionId],
  staffAppointments: ['staff', 'appointments'],
  staffReceptionSummary: ['staff', 'reception-summary'],
  staffPatients: (query = '') => ['staff', 'patients', query],
  staffDoctors: ['staff', 'doctors'],
};

export function usePatientAppointmentsQuery() {
  return useQuery({ queryKey: hospitalQueryKeys.patientAppointments, queryFn: ({ signal }) => hospitalApi.patientAppointments({ signal }), refetchInterval: REFRESH_INTERVAL });
}

export function usePatientNotificationsQuery() {
  return useQuery({
    queryKey: hospitalQueryKeys.patientNotifications,
    queryFn: ({ signal }) => hospitalApi.patientNotifications({ signal }),
    refetchInterval: REFRESH_INTERVAL,
  });
}

export function usePatientOverviewQuery() {
  return useQuery({ queryKey: hospitalQueryKeys.patientOverview, queryFn: ({ signal }) => hospitalApi.patientOverview({ signal }), refetchInterval: REFRESH_INTERVAL });
}

export function usePatientAppointmentOptionsQuery() {
  return useQuery({
    queryKey: hospitalQueryKeys.patientAppointmentOptions,
    queryFn: ({ signal }) => hospitalApi.patientAppointmentOptions({ signal }),
    refetchInterval: REFRESH_INTERVAL,
  });
}

export function usePatientInvoicesQuery() {
  return useQuery({
    queryKey: hospitalQueryKeys.patientInvoices,
    queryFn: ({ signal }) => hospitalApi.patientInvoices({ signal }),
    refetchInterval: REFRESH_INTERVAL,
  });
}

export function useAccountProfileQuery() {
  return useQuery({
    queryKey: hospitalQueryKeys.accountProfile,
    queryFn: ({ signal }) => hospitalApi.accountProfile({ signal }),
  });
}

export function useUpdatePatientProfileMutation() {
  const queryClient = useQueryClient();
  return useMutation({
    mutationFn: hospitalApi.updatePatientProfile,
    onSuccess: async () => {
      await queryClient.invalidateQueries({ queryKey: hospitalQueryKeys.accountProfile });
    },
  });
}

export function useChangePasswordMutation() {
  return useMutation({ mutationFn: hospitalApi.changePassword });
}

export function usePatientIntakeQuery(sessionId) {
  return useQuery({
    queryKey: hospitalQueryKeys.patientIntake(sessionId),
    queryFn: ({ signal }) => hospitalApi.patientIntake(sessionId, { signal }),
    enabled: Boolean(sessionId),
  });
}

export function useSavePatientIntakeMutation(sessionId) {
  const queryClient = useQueryClient();
  return useMutation({
    mutationFn: hospitalApi.savePatientIntake.bind(null, sessionId),
    onSuccess: async () => {
      await Promise.all([
        queryClient.invalidateQueries({ queryKey: hospitalQueryKeys.patientIntake(sessionId) }),
        queryClient.invalidateQueries({ queryKey: hospitalQueryKeys.patientAppointments }),
      ]);
    },
  });
}

export function useStaffSessionsQuery() {
  return useQuery({
    queryKey: hospitalQueryKeys.staffSessions,
    queryFn: ({ signal }) => hospitalApi.staffSessions({ signal }),
    refetchInterval: REFRESH_INTERVAL,
  });
}

export function useStaffSessionQuery(sessionId) {
  return useQuery({
    queryKey: hospitalQueryKeys.staffSession(sessionId),
    queryFn: ({ signal }) => hospitalApi.staffSession(sessionId, { signal }),
    enabled: Boolean(sessionId),
  });
}

export function useStaffAppointmentsQuery(date) {
  return useQuery({
    queryKey: [...hospitalQueryKeys.staffAppointments, date || null],
    queryFn: ({ signal }) => hospitalApi.staffAppointments({ date, signal }),
    refetchInterval: REFRESH_INTERVAL,
  });
}

export function useStaffReceptionSummaryQuery() {
  return useQuery({
    queryKey: hospitalQueryKeys.staffReceptionSummary,
    queryFn: ({ signal }) => hospitalApi.staffReceptionSummary({ signal }),
    refetchInterval: REFRESH_INTERVAL,
  });
}

export function useStaffPatientsQuery(query = '') {
  const searchTerm = query.trim();
  return useQuery({
    queryKey: hospitalQueryKeys.staffPatients(searchTerm),
    queryFn: ({ signal }) => hospitalApi.staffPatients({ query: searchTerm, signal }),
    enabled: Boolean(searchTerm),
  });
}

export function useStaffDoctorsQuery() {
  return useQuery({
    queryKey: hospitalQueryKeys.staffDoctors,
    queryFn: ({ signal }) => hospitalApi.staffDoctors({ signal }),
  });
}

export function useStaffMutation(mutationFn, invalidationKeys = []) {
  const queryClient = useQueryClient();
  return useMutation({
    mutationFn,
    onSuccess: async () => {
      await Promise.all(invalidationKeys.map((queryKey) => queryClient.invalidateQueries({ queryKey })));
    },
  });
}

export function useLoginMutation(role = 'patient') {
  return useMutation({
    mutationFn: ({ username, password }) =>
      hospitalApi.login(role, { TenDangNhap: username, MatKhau: password }),
  });
}

export function useCreateAppointmentMutation() {
  const queryClient = useQueryClient();

  return useMutation({
    mutationFn: hospitalApi.createAppointment,
    onSuccess: async () => {
      await Promise.all([
        queryClient.invalidateQueries({ queryKey: hospitalQueryKeys.patientAppointments }),
        queryClient.invalidateQueries({ queryKey: hospitalQueryKeys.patientNotifications }),
        queryClient.invalidateQueries({ queryKey: hospitalQueryKeys.patientOverview }),
        queryClient.invalidateQueries({ queryKey: hospitalQueryKeys.patientAppointmentOptions }),
      ]);
    },
  });
}

export function useCancelPatientAppointmentMutation() {
  const queryClient = useQueryClient();
  return useMutation({
    mutationFn: hospitalApi.cancelPatientAppointment,
    onSuccess: async () => {
      await Promise.all([
        queryClient.invalidateQueries({ queryKey: hospitalQueryKeys.patientAppointments }),
        queryClient.invalidateQueries({ queryKey: hospitalQueryKeys.patientNotifications }),
        queryClient.invalidateQueries({ queryKey: hospitalQueryKeys.patientOverview }),
        queryClient.invalidateQueries({ queryKey: hospitalQueryKeys.patientAppointmentOptions }),
      ]);
    },
  });
}
