import { useMutation, useQuery, useQueryClient } from '@tanstack/react-query';
import { getSessionActive, patientApi } from './client';

const REFRESH_INTERVAL = 5_000;

export const patientQueryKeys = {
  overview: ['mobile-patient', 'overview'],
  profile: ['mobile-patient', 'profile'],
  appointments: ['mobile-patient', 'appointments'],
  notifications: ['mobile-patient', 'notifications'],
  invoices: ['mobile-patient', 'invoices'],
  appointmentOptions: ['mobile-patient', 'appointment-options'],
  intake: (sessionId) => ['mobile-patient', 'intake', sessionId],
};

const canQuery = () => getSessionActive();

export function usePatientOverviewQuery() {
  return useQuery({
    queryKey: patientQueryKeys.overview,
    queryFn: ({ signal }) => patientApi.overview({ signal }),
    enabled: canQuery(),
    refetchInterval: REFRESH_INTERVAL,
  });
}

export function usePatientProfileQuery() {
  return useQuery({
    queryKey: patientQueryKeys.profile,
    queryFn: ({ signal }) => patientApi.profile({ signal }),
    enabled: canQuery(),
  });
}

export function useUpdatePatientProfileMutation() {
  const queryClient = useQueryClient();
  return useMutation({
    mutationFn: patientApi.updateProfile,
    onSuccess: async () => {
      await Promise.all([
        queryClient.invalidateQueries({ queryKey: patientQueryKeys.profile }),
        queryClient.invalidateQueries({ queryKey: patientQueryKeys.overview }),
      ]);
    },
  });
}

export function useChangePasswordMutation() {
  return useMutation({ mutationFn: patientApi.changePassword });
}

export function usePatientAppointmentsQuery() {
  return useQuery({
    queryKey: patientQueryKeys.appointments,
    queryFn: ({ signal }) => patientApi.appointments({ signal }),
    enabled: canQuery(),
    refetchInterval: REFRESH_INTERVAL,
  });
}

export function usePatientNotificationsQuery() {
  return useQuery({
    queryKey: patientQueryKeys.notifications,
    queryFn: ({ signal }) => patientApi.notifications({ signal }),
    enabled: canQuery(),
    refetchInterval: REFRESH_INTERVAL,
  });
}

export function usePatientIntakeQuery(sessionId) {
  return useQuery({
    queryKey: patientQueryKeys.intake(sessionId),
    queryFn: ({ signal }) => patientApi.intake(sessionId, { signal }),
    enabled: canQuery() && Boolean(sessionId),
  });
}

export function useSavePatientIntakeMutation(sessionId) {
  const queryClient = useQueryClient();
  return useMutation({
    mutationFn: (payload) => patientApi.saveIntake(sessionId, payload),
    onSuccess: async () => {
      await Promise.all([
        queryClient.invalidateQueries({ queryKey: patientQueryKeys.intake(sessionId) }),
        queryClient.invalidateQueries({ queryKey: patientQueryKeys.appointments }),
      ]);
    },
  });
}

export function usePatientInvoicesQuery() {
  return useQuery({
    queryKey: patientQueryKeys.invoices,
    queryFn: ({ signal }) => patientApi.invoices({ signal }),
    enabled: canQuery(),
    refetchInterval: REFRESH_INTERVAL,
    staleTime: 30 * 1000,
  });
}

export function usePatientAppointmentOptionsQuery() {
  return useQuery({
    queryKey: patientQueryKeys.appointmentOptions,
    queryFn: ({ signal }) => patientApi.appointmentOptions({ signal }),
    enabled: getSessionActive(),
    staleTime: 30 * 1000,
    refetchInterval: REFRESH_INTERVAL,
  });
}

export function useCreateAppointmentMutation() {
  const queryClient = useQueryClient();

  return useMutation({
    mutationFn: patientApi.createAppointment,
    onSuccess: async () => {
      await Promise.all([
        queryClient.invalidateQueries({ queryKey: patientQueryKeys.appointments }),
        queryClient.invalidateQueries({ queryKey: patientQueryKeys.invoices }),
        queryClient.invalidateQueries({ queryKey: patientQueryKeys.overview }),
        queryClient.invalidateQueries({ queryKey: patientQueryKeys.appointmentOptions }),
      ]);
    },
  });
}

export function useCancelAppointmentMutation() {
  const queryClient = useQueryClient();

  return useMutation({
    mutationFn: patientApi.cancelAppointment,
    onSuccess: async () => {
      await Promise.all([
        queryClient.invalidateQueries({ queryKey: patientQueryKeys.appointments }),
        queryClient.invalidateQueries({ queryKey: patientQueryKeys.notifications }),
        queryClient.invalidateQueries({ queryKey: patientQueryKeys.appointmentOptions }),
        queryClient.invalidateQueries({ queryKey: patientQueryKeys.overview }),
      ]);
    },
  });
}
