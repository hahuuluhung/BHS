import React, { useCallback, useEffect, useRef, useState } from 'react';
import { ActivityIndicator, Alert, Image, Modal, Platform, ScrollView, StyleSheet, TouchableOpacity, View } from 'react-native';
import { SafeAreaProvider, SafeAreaView } from 'react-native-safe-area-context';
import { Ionicons, MaterialCommunityIcons } from '@expo/vector-icons';
import { StatusBar as ExpoStatusBar } from 'expo-status-bar';
import HomeScreen from './src/screens/HomeScreen';
import AppointmentsScreen from './src/screens/AppointmentsScreen';
import HealthScreen from './src/screens/HealthRecordsScreen';
import ProfileScreen from './src/screens/ProfileScreen';
import LoginScreen from './src/screens/LoginScreen';
import NotificationScreen from './src/screens/NotificationScreen';
import SupportScreen from './src/screens/SupportScreen';
import InvoiceScreen from './src/screens/InvoiceScreen';
import IntakeScreen from './src/screens/IntakeScreen';
import RegistrationScreen from './src/screens/RegistrationScreen';
import ChangePasswordScreen from './src/screens/ChangePasswordScreen';
import { patientApi, setSessionActive } from './src/api/client';
import { usePatientAppointmentsQuery, usePatientOverviewQuery, usePatientProfileQuery, usePatientAppointmentOptionsQuery, usePatientNotificationsQuery, useCreateAppointmentMutation, useCancelAppointmentMutation, useUpdatePatientProfileMutation, useChangePasswordMutation } from './src/api/queries';
import { QueryClient, QueryClientProvider } from '@tanstack/react-query';
import Text from './src/components/ReadableText';
import TextInput from './src/components/ReadableTextInput';
import { clearDraft } from './src/storage/drafts';

const bottomTabs = [
  { key: 'home', label: 'Trang chủ', icon: 'home-outline' },
  { key: 'appointments', label: 'Lịch sử đặt khám', icon: 'calendar-outline' },
  { key: 'health', label: 'Chỉ số sức khỏe', icon: 'heart-outline' },
  { key: 'notifications', label: 'Thông báo', icon: 'notifications-outline' },
  { key: 'profile', label: 'Cá nhân', icon: 'person-outline' },
];
const queryClient = new QueryClient({
  defaultOptions: {
    queries: { staleTime: 30 * 1000, retry: 1 },
    mutations: { retry: 0 },
  },
});
const formatMoney = (amount) => amount == null
  ? 'Chưa cập nhật'
  : `${Number(amount).toLocaleString('vi-VN')} ₫`;

export default function App() {
  return (
    <SafeAreaProvider>
      <QueryClientProvider client={queryClient}>
        <PatientApp />
      </QueryClientProvider>
    </SafeAreaProvider>
  );
}

function PatientApp() {
  const [screen, setScreen] = useState('home');
  const [authScreen, setAuthScreen] = useState('login');
  const [selectedIntakeSession, setSelectedIntakeSession] = useState('');
  const [hasSession, setHasSession] = useState(false);
  const [sessionLoading, setSessionLoading] = useState(true);
  const { data: overview, isPending: overviewLoading, error: overviewError } = usePatientOverviewQuery();
  const { data: accountProfile } = usePatientProfileQuery();
  const { data: appointments = [], isPending: appointmentsLoading, error: appointmentsError, refetch: refetchAppointments, isRefetching: appointmentsRefetching } = usePatientAppointmentsQuery();
  const { data: appointmentOptions = { schedules: [] }, isPending: appointmentOptionsLoading, error: appointmentOptionsError } = usePatientAppointmentOptionsQuery();
  const {
    data: serverNotifications = [],
    isPending: notificationsLoading,
    isError: notificationsError,
    error: notificationsErrorDetail,
    refetch: refetchNotifications,
    isRefetching: notificationsRefetching,
  } = usePatientNotificationsQuery();
  const createAppointmentMutation = useCreateAppointmentMutation();
  const cancelAppointmentMutation = useCancelAppointmentMutation();
  const updatePatientProfileMutation = useUpdatePatientProfileMutation();
  const changePasswordMutation = useChangePasswordMutation();
  const [toast, setToast] = useState(null);
  const errorToastShown = useRef(false);
  const notify = useCallback((message, type = 'success') => setToast({ id: Date.now(), message, type }), []);

  useEffect(() => {
    if (!toast) return undefined;
    const timeout = setTimeout(() => setToast(null), 4200);
    return () => clearTimeout(timeout);
  }, [toast]);

  useEffect(() => {
    let active = true;
    patientApi.session()
      .then((session) => {
        if (!active) return;
        const authenticated = Boolean(session);
        setSessionActive(authenticated);
        setHasSession(authenticated);
      })
      .catch(() => {
        if (!active) return;
        setSessionActive(false);
        setHasSession(false);
      })
      .finally(() => {
        if (active) setSessionLoading(false);
      });

    return () => { active = false; };
  }, []);

  const loading = overviewLoading || appointmentsLoading;
  const handleLogin = async (credentials) => {
    await patientApi.login(credentials);
    setSessionActive(true);
    setHasSession(true);
    await queryClient.invalidateQueries();
  };
  const handleRegistration = async (payload) => {
    const result = await patientApi.registerPatient(payload);
    setSessionActive(true);
    setHasSession(true);
    await queryClient.invalidateQueries();
    notify(result.linkedExistingProfile ? 'Tài khoản đã được liên kết với hồ sơ có sẵn.' : 'Đã tạo tài khoản và hồ sơ người bệnh.');
    return result;
  };
  const handleLogout = async () => {
    try {
      await patientApi.logout();
    } catch (error) {
      notify(error?.message || 'Không thể kết thúc phiên.');
    } finally {
      setSessionActive(false);
      queryClient.clear();
      setHasSession(false);
      setAuthScreen('login');
      setScreen('home');
    }
  };
  const [bookingOpen, setBookingOpen] = useState(false);
  const [bookingStep, setBookingStep] = useState(1);
  const [selectedDepartment, setSelectedDepartment] = useState('');
  const [selectedScheduleId, setSelectedScheduleId] = useState('');
  const [selectedDoctorId, setSelectedDoctorId] = useState('');
  const [expandedDoctorInfoId, setExpandedDoctorInfoId] = useState('');
  const [selectedDate, setSelectedDate] = useState('');
  const [selectedSlotId, setSelectedSlotId] = useState('');
  const bookingDraftKey = `patient:${overview?.patient?.patientId || 'current'}:booking`;

  useEffect(() => {
    clearDraft(bookingDraftKey);
  }, [bookingDraftKey]);

  const schedules = appointmentOptions?.schedules || [];
  const departments = Array.from(new Map(
    schedules.filter((item) => item.department).map((item) => [
      item.department,
      { name: item.department, servicePrice: item.servicePrice },
    ])
  ).values()).sort((a, b) => a.name.localeCompare(b.name, 'vi'));
  const departmentSchedules = selectedDepartment
    ? schedules.filter((item) => item.department === selectedDepartment)
    : [];
  const doctorGroupsById = new Map();

  departmentSchedules.forEach((schedule) => {
    const doctorId = String(schedule.doctorId || schedule.doctor);
    let doctorGroup = doctorGroupsById.get(doctorId);

    if (!doctorGroup) {
      doctorGroup = {
        id: doctorId,
        doctor: schedule.doctor,
        doctorImage: schedule.doctorImage,
        degree: schedule.degree,
        specialty: schedule.specialty,
        servicePrice: schedule.servicePrice,
        schedules: [],
        datesByValue: new Map(),
      };
      doctorGroupsById.set(doctorId, doctorGroup);
    }

    doctorGroup.schedules.push(schedule);
    (schedule.availableDates || []).forEach((dateOption) => {
      let dateGroup = doctorGroup.datesByValue.get(dateOption.date);
      if (!dateGroup) {
        dateGroup = {
          date: dateOption.date,
          label: dateOption.label,
          entries: [],
        };
        doctorGroup.datesByValue.set(dateOption.date, dateGroup);
      }
      dateGroup.entries.push({ schedule, dateOption });
    });
  });

  const doctorGroups = Array.from(doctorGroupsById.values()).map((group) => ({
    ...group,
    dates: Array.from(group.datesByValue.values()).sort((a, b) => a.date.localeCompare(b.date)),
  }));
  const selectedSchedule = schedules.find((item) => item.id === selectedScheduleId);
  const formatDate = (value) => {
    if (!value) return '';
    const [year, month, day] = value.split('-');
    return `${day}/${month}/${year}`;
  };

  const selectedDateOption = selectedSchedule?.availableDates?.find(
    (item) => item.date === selectedDate
  );
  const selectedSlot = selectedDateOption?.availableSlots?.find(
    (slot) => String(slot.id) === String(selectedSlotId)
  );

  useEffect(() => {
    if (overviewError || appointmentsError) {
      if (errorToastShown.current) return;
      errorToastShown.current = true;
      notify('Không thể tải dữ liệu mới. Kiểm tra kết nối và thử lại.', 'error');
    } else {
      errorToastShown.current = false;
    }
  }, [overviewError, appointmentsError, notify]);

  if (sessionLoading) {
    return <View style={s.loading}><ActivityIndicator size="large" color="#1684B8"/><Text style={s.loadingText}>Đang kiểm tra phiên đăng nhập...</Text></View>;
  }
  if (!hasSession) {
    return authScreen === 'register'
      ? <RegistrationScreen onRegister={handleRegistration} onBack={() => setAuthScreen('login')} />
      : <LoginScreen onLogin={handleLogin} onRegister={() => setAuthScreen('register')} />;
  }

  const resetBooking = () => {
    setBookingStep(1);
    setSelectedDepartment('');
    setSelectedScheduleId('');
    setSelectedDoctorId('');
    setExpandedDoctorInfoId('');
    setSelectedDate('');
    setSelectedSlotId('');
  };

  const openScreen = (next) => {
    if (next === 'book') {
      resetBooking();
      setBookingOpen(true);
      return;
    }
    setScreen(next);
  };

  const closeBooking = () => {
    setBookingOpen(false);
    resetBooking();
  };

  const confirmCancelAppointment = (appointment) => {
    Alert.alert(
      'Xác nhận hủy lịch',
      'Bạn có chắc chắn muốn hủy lịch hẹn này? Sau khi hủy, bạn có thể đặt một lịch khám mới nếu còn khung giờ phù hợp.',
      [
        { text: 'Không', style: 'cancel' },
        {
          text: 'Hủy lịch',
          style: 'destructive',
          onPress: async () => {
            try {
              const result = await cancelAppointmentMutation.mutateAsync(appointment.id);
              notify(result?.detail || 'Đã hủy lịch hẹn.');
            } catch (error) {
              notify(error?.message || 'Lịch hẹn không còn đủ điều kiện hủy. Vui lòng tải lại danh sách.', 'error');
            }
          },
        },
      ],
    );
  };

  const submitBooking = async () => {
    if (!selectedScheduleId || !selectedDate || !selectedSlot?.available) {
      notify('Vui lòng chọn lịch, ngày khám và khung giờ còn chỗ.', 'error');
      return;
    }

    try {
      const payload = {
        slotId: selectedSlot.id,
        date: selectedDate,
      };
      await createAppointmentMutation.mutateAsync(payload);
      let notificationResult;
      try {
        notificationResult = await refetchNotifications();
      } catch {
        notificationResult = { isError: true };
      }
      setBookingOpen(false);
      setScreen('notifications');
      notify(notificationResult.isError
        ? 'Đã lưu lịch khám, nhưng chưa tải được thông báo. Vui lòng thử tải lại.'
        : 'Đã lưu lịch khám. Thông báo lịch hẹn đã được cập nhật. Quầy tiếp nhận sẽ xác nhận khi bạn đến khám.', notificationResult.isError ? 'error' : 'success');
      resetBooking();
    } catch (error) {
      notify(error?.message || 'Chưa thể đặt khám. Vui lòng kiểm tra kết nối và thử lại.', 'error');
    }
  };

  const renderScreen = () => {
    if (loading) return <View style={s.loading}><ActivityIndicator size="large" color="#1684B8"/><Text style={s.loadingText}>Đang tải thông tin...</Text></View>;
    switch (screen) {
      case 'appointments': return (
        <AppointmentsScreen
          items={appointments}
          isError={Boolean(appointmentsError)}
          error={appointmentsError}
          onRetry={refetchAppointments}
          isRefetching={appointmentsRefetching}
          onBook={() => openScreen('book')}
          onCancel={confirmCancelAppointment}
          onIntake={(item) => {
            setSelectedIntakeSession(item.sessionId);
            setScreen('intake');
          }}
        />
      );
      case 'intake': return <IntakeScreen sessionId={selectedIntakeSession} patientId={overview?.patient?.patientId} onBack={() => setScreen('appointments')} onNotify={notify} />;
      case 'health': return <HealthScreen overview={overview}/>;
      case 'profile': return <ProfileScreen
        patient={accountProfile?.benhnhan || overview?.patient}
        onSaveProfile={(payload) => updatePatientProfileMutation.mutateAsync(payload)}
        onOpenChangePassword={() => setScreen('change-password')}
        onNotify={notify}
        onLogout={handleLogout}
      />;
      case 'change-password': return <ChangePasswordScreen
        onBack={() => setScreen('profile')}
        onSavePassword={(payload) => changePasswordMutation.mutateAsync(payload)}
        onNotify={notify}
      />;
      case 'notifications': return <NotificationScreen
        items={serverNotifications.map((item) => ({
          ...item,
          id: `announcement-${item.id}`,
          createdAt: item.createdAt ? new Date(item.createdAt).toLocaleString('vi-VN') : '',
        }))}
        isPending={notificationsLoading}
        isError={notificationsError}
        error={notificationsErrorDetail}
        onRetry={refetchNotifications}
        isRefetching={notificationsRefetching}
      />;
      case 'support': return <SupportScreen />;
      case 'invoice': return <InvoiceScreen />;
      default: return <HomeScreen overview={overview} onBook={() => openScreen('book')} onNavigate={openScreen}/>;
    }
  };

  const activeTab = screen === 'intake' ? 'appointments' : (['home', 'appointments', 'health', 'notifications', 'profile', 'change-password'].includes(screen) ? (screen === 'change-password' ? 'profile' : screen) : 'home');
  return <SafeAreaView style={s.safe}>
    <ExpoStatusBar style="dark"/>
    <View style={s.topline}>
      <TouchableOpacity style={s.brand} onPress={() => setScreen('home')}>
        <View style={s.brandIcon}><MaterialCommunityIcons name="hospital-box-outline" size={21} color="#fff"/></View>
        <View><Text style={s.brandName}>BHS</Text><Text style={s.brandSub}>BETTER HEALTH SOLUTION</Text></View>
      </TouchableOpacity>
      <View style={s.topRight}><View style={s.onlineDot}/><Text style={s.topStatus}>SESSION</Text></View>
    </View>
    {toast && <View style={[s.toast, toast.type === 'error' && s.toastError]} accessibilityLiveRegion="polite">
      <Ionicons name={toast.type === 'error' ? 'alert-circle' : 'checkmark-circle'} size={20} color={toast.type === 'error' ? '#B95C56' : '#16896F'} />
      <Text style={s.toastText}>{toast.message}</Text>
      <TouchableOpacity onPress={() => setToast(null)} accessibilityLabel="Đóng thông báo"><Ionicons name="close" size={18} color="#738997" /></TouchableOpacity>
    </View>}
    <View style={s.screen}>{renderScreen()}</View>
    <View style={s.tabBar}>{bottomTabs.map(item => {
      const active = activeTab === item.key;
      return <TouchableOpacity key={item.key} style={s.tab} onPress={() => setScreen(item.key)}>
        <View style={[s.tabIcon, active && s.tabIconActive]}><Ionicons name={item.icon} size={20} color={active ? '#167FAF' : '#91A4B0'}/></View>
        <Text style={[s.tabLabel, active && s.tabLabelActive]}>{item.label}</Text>
      </TouchableOpacity>;
    })}</View>

    <Modal visible={bookingOpen} transparent animationType="slide" onRequestClose={closeBooking}>
      <View style={s.modalBackdrop}>
        {toast && <View style={[s.toast, s.toastModal, toast.type === 'error' && s.toastError]} accessibilityLiveRegion="polite">
          <Ionicons name={toast.type === 'error' ? 'alert-circle' : 'checkmark-circle'} size={20} color={toast.type === 'error' ? '#B95C56' : '#16896F'} />
          <Text style={s.toastText}>{toast.message}</Text>
          <TouchableOpacity onPress={() => setToast(null)} accessibilityLabel="Đóng thông báo"><Ionicons name="close" size={18} color="#738997" /></TouchableOpacity>
        </View>}
        <View style={s.modalCard}>
          <View style={s.modalHeader}>
            <View>
              <Text style={s.modalTitle}>Đặt khám</Text>
              <Text style={s.modalSub}>Bước {bookingStep}/3 · Thông tin lấy từ hệ thống bệnh viện</Text>
            </View>
            <TouchableOpacity onPress={closeBooking} style={s.close}>
              <Ionicons name="close" size={20} color="#688294"/>
            </TouchableOpacity>
          </View>

          <View style={s.stepRow}>
            {[1, 2, 3].map((number) => (
              <View key={number} style={[s.stepDot, bookingStep >= number && s.stepDotActive]} />
            ))}
          </View>

          <ScrollView showsVerticalScrollIndicator={false} contentContainerStyle={s.modalScroll}>
            {bookingStep === 1 && (
              <>
                <Text style={s.stepTitle}>1. Chọn chuyên khoa</Text>
                <Text style={s.stepDesc}>
                  Chọn chuyên khoa bạn muốn đăng ký khám. Ở bước tiếp theo, bạn sẽ chọn bác sĩ, ngày và giờ khám.
                </Text>
                {appointmentOptionsLoading ? (
                  <View style={s.emptyOptions}>
                    <ActivityIndicator color="#1684B8" />
                    <Text style={s.optionSub}>Đang tải danh sách chuyên khoa...</Text>
                  </View>
                ) : appointmentOptionsError ? (
                  <View style={s.emptyOptions}>
                    <Text style={s.emptyOptionsTitle}>Không tải được danh sách chuyên khoa</Text>
                    <Text style={s.optionSub}>{appointmentOptionsError.message}</Text>
                  </View>
                ) : departments.length === 0 ? (
                  <View style={s.emptyOptions}>
                    <Ionicons name="medical-outline" size={25} color="#8CA9B9" />
                    <Text style={s.emptyOptionsTitle}>Chưa có chuyên khoa đang nhận khám</Text>
                    <Text style={s.optionSub}>Backend chưa có lịch làm việc đang hoạt động trong database.</Text>
                  </View>
                ) : (
                  <View style={s.specialtyList}>
                    {departments.map((department) => {
                      const selected = selectedDepartment === department.name;
                      return (
                        <TouchableOpacity
                          key={department.name}
                          style={[s.specialtyChoice, selected && s.doctorChoiceActive]}
                          onPress={() => {
                            setSelectedDepartment(department.name);
                            setSelectedDoctorId('');
                            setSelectedScheduleId('');
                            setSelectedDate('');
                            setSelectedSlotId('');
                          }}
                        >
                          <Text style={s.specialtyText}>{department.name}</Text>
                          <Text style={s.specialtyPrice}>{formatMoney(department.servicePrice)}</Text>
                          {selected && <Ionicons name="checkmark-circle" size={18} color="#1686B5" />}
                        </TouchableOpacity>
                      );
                    })}
                  </View>
                )}
              </>
            )}

            {bookingStep === 2 && (
              <>
                <Text style={s.stepTitle}>2. Chọn bác sĩ, ngày và giờ khám</Text>
                <Text style={s.stepDesc}>
                  Mỗi bác sĩ có lịch ngày và khung giờ riêng. Chọn ngày bên dưới bác sĩ phù hợp để xem giờ khám còn chỗ.
                </Text>
                <TouchableOpacity
                  style={s.specialtyBack}
                  onPress={() => {
                    setBookingStep(1);
                    setSelectedDoctorId('');
                    setSelectedScheduleId('');
                    setSelectedDate('');
                    setSelectedSlotId('');
                  }}
                >
                  <Ionicons name="chevron-back" size={15} color="#287FA9" />
                  <Text style={s.specialtyBackText}>Chuyên khoa: {selectedDepartment || 'Chưa chọn'} · Chọn lại</Text>
                </TouchableOpacity>

                <View style={s.bookingIntro}>
                  <View style={s.bookingIntroBar} />
                  <View style={{ flex: 1 }}>
                    <Text style={s.bookingIntroTitle}>CHỌN KHUNG GIỜ KHÁM</Text>
                    <Text style={s.bookingIntroText}>
                      Mỗi bác sĩ có lịch khám riêng. Chọn ngày ngay trong phần của bác sĩ đó để xem các khung giờ còn chỗ. Kéo xuống để xem những bác sĩ tiếp theo.
                    </Text>
                  </View>
                </View>

                {doctorGroups.length === 0 ? (
                  <View style={s.emptyOptions}>
                    <Text style={s.emptyOptionsTitle}>Chuyên khoa chưa có lịch làm việc</Text>
                  </View>
                ) : (
                  doctorGroups.map((doctorGroup) => (
                    <View style={s.doctorScheduleSection} key={doctorGroup.id}>
                      <View style={s.doctorScheduleHeader}>
                        {doctorGroup.doctorImage && /^https?:\/\//i.test(doctorGroup.doctorImage) ? (
                          <Image source={{ uri: doctorGroup.doctorImage }} style={s.doctorPhoto} />
                        ) : (
                          <View style={s.doctorAvatarLarge}>
                            <Ionicons name="person-outline" size={24} color="#277FA9" />
                          </View>
                        )}
                        <View style={{ flex: 1 }}>
                          <Text style={s.assignedDoctorName}>
                            {doctorGroup.degree ? `${doctorGroup.degree} · ` : ''}{doctorGroup.doctor}
                          </Text>
                          <Text style={s.assignedDoctorMeta}>
                            {doctorGroup.specialty || selectedDepartment}
                          </Text>
                        </View>
                      </View>

                      <TouchableOpacity
                        style={s.doctorInfoButton}
                        onPress={() => setExpandedDoctorInfoId(
                          expandedDoctorInfoId === doctorGroup.id ? '' : doctorGroup.id
                        )}
                        activeOpacity={0.8}
                      >
                        <Text style={s.doctorInfoButtonText}>Thông tin bác sĩ</Text>
                        <Ionicons
                          name={expandedDoctorInfoId === doctorGroup.id ? 'chevron-up' : 'chevron-down'}
                          size={15}
                          color="#287FA9"
                        />
                      </TouchableOpacity>

                      {expandedDoctorInfoId === doctorGroup.id ? (
                        <View style={s.doctorInfoPanel}>
                          <Text style={s.doctorInfoLabel}>Chuyên môn</Text>
                          <Text style={s.doctorInfoValue}>{doctorGroup.specialty || selectedDepartment}</Text>
                          {doctorGroup.degree ? (
                            <>
                              <Text style={s.doctorInfoLabel}>Học vị</Text>
                              <Text style={s.doctorInfoValue}>{doctorGroup.degree}</Text>
                            </>
                          ) : null}
                          <Text style={s.doctorInfoLabel}>Lịch làm việc</Text>
                          <Text style={s.doctorInfoValue}>
                            {Array.from(new Set(doctorGroup.schedules.map((item) => `${item.weekday} · ${item.startTime} - ${item.endTime}`))).join('  |  ')}
                          </Text>
                        </View>
                      ) : null}

                      <Text style={s.dateSelectTitle}>CHỌN NGÀY KHÁM</Text>
                      {doctorGroup.dates.length === 0 ? (
                        <View style={s.emptyOptions}>
                          <Text style={s.optionSub}>Bác sĩ chưa có ngày khám khả dụng trong ba tháng tới.</Text>
                        </View>
                      ) : (
                        <ScrollView
                          horizontal
                          showsHorizontalScrollIndicator={false}
                          contentContainerStyle={s.dateStrip}
                        >
                          {doctorGroup.dates.map((dateGroup) => {
                            const [year, month, day] = dateGroup.date.split('-');
                            const available = dateGroup.entries.some((entry) => entry.dateOption.available);
                            const selected = selectedDoctorId === doctorGroup.id && selectedDate === dateGroup.date;
                            return (
                              <TouchableOpacity
                                key={dateGroup.date}
                                disabled={!available}
                                onPress={() => {
                                  setSelectedDoctorId(doctorGroup.id);
                                  setSelectedDate(dateGroup.date);
                                  setSelectedScheduleId('');
                                  setSelectedSlotId('');
                                }}
                                style={[
                                  s.dateTile,
                                  selected && s.dateTileSelected,
                                  !available && s.dateTileDisabled,
                                ]}
                              >
                                {selected && <View style={s.dateCheck}><Ionicons name="checkmark" size={12} color="#fff" /></View>}
                                <Text style={[
                                  s.dateTileDay,
                                  selected && s.dateTileTextSelected,
                                  !available && s.dateTileTextDisabled,
                                ]}>{day}/{month}</Text>
                                <Text style={[
                                  s.dateTileYear,
                                  selected && s.dateTileTextSelected,
                                  !available && s.dateTileTextDisabled,
                                ]}>{year}</Text>
                                {available ? (
                                  <Text style={[s.dateTileRemaining, selected && s.dateTileTextSelected]}>
                                    Còn {Math.max(...dateGroup.entries.map((entry) => entry.dateOption.remaining || 0))}
                                  </Text>
                                ) : (
                                  <Text style={s.dateTileRemaining}>Hết lượt</Text>
                                )}
                              </TouchableOpacity>
                            );
                          })}
                        </ScrollView>
                      )}

                      {selectedDoctorId === doctorGroup.id && selectedDate ? (
                        <>
                          <Text style={s.selectedDateHeading}>
                            CHỌN KHUNG GIỜ KHÁM · {formatDate(selectedDate)}
                          </Text>
                          {(doctorGroup.dates.find((item) => item.date === selectedDate)?.entries || [])
                            .map(({ schedule, dateOption }) => (
                              <View style={s.doctorTimeGroup} key={schedule.id}>
                                <Text style={s.doctorTimeLabel}>
                                  {schedule.weekday} · {schedule.startTime} - {schedule.endTime}
                                </Text>
                                {schedule.note ? <Text style={s.doctorTimeNote}>Ghi chú: {schedule.note}</Text> : null}
                                {(dateOption.availableSlots || []).length === 0 ? (
                                  <Text style={s.optionSub}>Không có khung giờ trong ca này.</Text>
                                ) : (
                                  <View style={s.slotGrid}>
                                    {dateOption.availableSlots.map((slot) => {
                                      const selected = selectedScheduleId === schedule.id
                                        && String(selectedSlotId) === String(slot.id);
                                      const disabled = !slot.available;
                                      return (
                                        <TouchableOpacity
                                          key={slot.id}
                                          disabled={disabled}
                                          onPress={() => {
                                            setSelectedDoctorId(doctorGroup.id);
                                            setSelectedScheduleId(schedule.id);
                                            setSelectedDate(selectedDate);
                                            setSelectedSlotId(slot.id);
                                          }}
                                          style={[
                                            s.slotCard,
                                            selected && s.slotCardSelected,
                                            disabled && s.slotCardDisabled,
                                          ]}
                                        >
                                          <Text style={[
                                            s.slotText,
                                            selected && s.slotTextSelected,
                                            disabled && s.slotTextDisabled,
                                          ]}>{slot.label}</Text>
                                          {disabled ? <Text style={s.slotFullText}>Hết chỗ</Text> : <Text style={s.optionSub}>Còn {slot.remaining} chỗ</Text>}
                                          {!disabled && selected && <Ionicons name="checkmark-circle" size={15} color="#176BB7" />}
                                        </TouchableOpacity>
                                      );
                                    })}
                                  </View>
                                )}
                              </View>
                            ))}
                        </>
                      ) : (
                        <Text style={s.bookingInfo}>Chọn một ngày ở phần này để hiển thị khung giờ khám của bác sĩ.</Text>
                      )}
                    </View>
                  ))
                )}
              </>
            )}

            {bookingStep === 3 && (
              <>
                <Text style={s.stepTitle}>3. Xác nhận lịch khám</Text>
                <Text style={s.stepDesc}>Phiếu tự khai sẽ được điền riêng sau khi lịch khám được lưu.</Text>
                <View style={s.bookingInfo}>
                  <Text style={s.optionText}>{selectedSchedule?.doctor || 'Bác sĩ'} · {selectedSchedule?.department || selectedDepartment}</Text>
                  <Text style={s.optionSub}>{formatDate(selectedDate)} · {selectedSlot?.label || selectedSlot?.startTime}</Text>
                  <Text style={s.specialtyPrice}>Phí khám dự kiến: {formatMoney(selectedSchedule?.servicePrice)}</Text>
                </View>
              </>
            )}
          </ScrollView>

          <View style={s.modalActions}>
            {bookingStep > 1 && (
              <TouchableOpacity
                style={s.backButton}
                onPress={() => setBookingStep((step) => step - 1)}
              >
                <Text style={s.backButtonText}>Quay lại</Text>
              </TouchableOpacity>
            )}
            <TouchableOpacity
              style={[s.confirmButton, createAppointmentMutation.isPending && { opacity: 0.6 }]}
              disabled={createAppointmentMutation.isPending}
              onPress={() => {
                if (bookingStep === 1) {
                  if (!selectedDepartment) {
                    notify('Vui lòng chọn một chuyên khoa.', 'error');
                    return;
                  }
                  setBookingStep(2);
                } else if (bookingStep === 2) {
                  if (!selectedScheduleId) {
                    notify('Vui lòng chọn bác sĩ thuộc chuyên khoa đã chọn.', 'error');
                    return;
                  }
                  if (!selectedDate) {
                    notify('Vui lòng chọn một ngày khám.', 'error');
                    return;
                  }
                  if (!selectedSlot?.available) {
                    notify('Vui lòng chọn một khung giờ còn chỗ.', 'error');
                    return;
                  }
                  setBookingStep(3);
                } else {
                  submitBooking();
                }
              }}
            >
              {createAppointmentMutation.isPending ? (
                <ActivityIndicator color="#fff"/>
              ) : (
                <>
                  <Text style={s.confirmText}>{bookingStep === 3 ? 'Lưu phiếu đặt khám' : 'Tiếp tục'}</Text>
                  <Ionicons name={bookingStep === 3 ? 'save-outline' : 'arrow-forward'} size={15} color="#fff"/>
                </>
              )}
            </TouchableOpacity>
          </View>
        </View>
      </View>
    </Modal>
  </SafeAreaView>;
}


const s = StyleSheet.create({
  safe:{flex:1,backgroundColor:'#F4F8FB'},
  toast:{position:'absolute',top:64,left:12,right:12,zIndex:100,flexDirection:'row',alignItems:'center',gap:9,padding:12,borderRadius:11,borderWidth:1,borderColor:'#DCE9E4',backgroundColor:'#fff',shadowColor:'#203B4B',shadowOpacity:.16,shadowRadius:12,elevation:8},toastModal:{top:18},toastError:{borderColor:'#F0D6D3'},toastText:{flex:1,fontSize:13,lineHeight:18,color:'#35586C'},
  topline:{height:57,backgroundColor:'#fff',paddingHorizontal:15,flexDirection:'row',alignItems:'center',justifyContent:'space-between',borderBottomWidth:1,borderBottomColor:'#E8F0F4'},
  brand:{flexDirection:'row',alignItems:'center',gap:8},brandIcon:{width:34,height:34,borderRadius:10,backgroundColor:'#1882B1',alignItems:'center',justifyContent:'center'},brandName:{fontSize:17,fontWeight:'900',color:'#185575',letterSpacing:-.5},brandAccent:{color:'#20A2A0'},brandSub:{fontSize:6,color:'#91A8B6',letterSpacing:1,marginTop:2},
  topRight:{flexDirection:'row',alignItems:'center',gap:5,backgroundColor:'#EEF8F4',borderRadius:18,paddingHorizontal:8,paddingVertical:5},onlineDot:{width:6,height:6,borderRadius:4,backgroundColor:'#24A27F'},topStatus:{fontSize:7,fontWeight:'900',letterSpacing:.5,color:'#2A917C'},screen:{flex:1},
  loading:{flex:1,alignItems:'center',justifyContent:'center',gap:12},loadingText:{fontSize:10,color:'#8BA0AD'},
  tabBar:{height:66,backgroundColor:'#fff',borderTopWidth:1,borderTopColor:'#E7EEF2',flexDirection:'row',justifyContent:'space-around',alignItems:'center',paddingBottom:Platform.OS==='ios'?5:2},tab:{flex:1,alignItems:'center',justifyContent:'center',gap:2},tabIcon:{width:32,height:29,borderRadius:9,alignItems:'center',justifyContent:'center'},tabIconActive:{backgroundColor:'#E8F4F9'},tabLabel:{fontSize:9,color:'#94A6B1',fontWeight:'600',textAlign:'center'},tabLabelActive:{color:'#1779A8',fontWeight:'900'},
  bookingInfo:{fontSize:8,lineHeight:13,color:'#6C91A3',backgroundColor:'#EFF7FA',padding:9,borderRadius:7,marginTop:10},
  bookingIntro:{flexDirection:'row',alignItems:'flex-start',gap:9,marginBottom:15},
  bookingIntroBar:{width:4,height:31,borderRadius:3,backgroundColor:'#1556C0'},
  bookingIntroTitle:{fontSize:12,fontWeight:'900',color:'#283747'},
  bookingIntroText:{fontSize:9,fontStyle:'italic',color:'#7E8991',marginTop:5,lineHeight:14},
  assignedDoctorCard:{flexDirection:'row',alignItems:'center',gap:11,backgroundColor:'#fff',borderRadius:12,borderWidth:1,borderColor:'#E9EEF2',padding:12},
  assignedDoctorAvatar:{width:58,height:66,borderRadius:9,backgroundColor:'#E8F3F8',alignItems:'center',justifyContent:'center'},
  assignedDoctorName:{fontSize:12,fontWeight:'900',color:'#1762B9',lineHeight:17},
  assignedDoctorDepartment:{fontSize:9,color:'#687A88',marginTop:5},
  assignedDoctorMeta:{fontSize:8,color:'#84939E',marginTop:3},
  assignedDoctorNote:{fontSize:8,color:'#526D7A',marginTop:4},
  bookingDivider:{height:1,borderStyle:'dashed',borderWidth:0.7,borderColor:'#D4DCE1',marginVertical:13},
  dateSelectTitle:{fontSize:9,fontWeight:'900',color:'#3D5364',marginBottom:9},
  dateStrip:{gap:8,paddingBottom:8},
  dateTile:{width:70,minHeight:82,borderRadius:11,backgroundColor:'#F0F3F8',alignItems:'center',justifyContent:'center',paddingVertical:10,gap:4,position:'relative'},
  dateTileSelected:{backgroundColor:'#1556C0'},
  dateTileDisabled:{opacity:0.45},
  dateTileDay:{fontSize:12,fontWeight:'900',color:'#344252'},
  dateTileYear:{fontSize:11,fontWeight:'700',color:'#344252'},
  dateTileTextSelected:{color:'#fff'},
  dateTileTextDisabled:{color:'#9AA5AE'},
  dateTileRemaining:{fontSize:7,color:'#51758B',marginTop:2},
  dateCheck:{position:'absolute',right:0,top:0,width:18,height:18,borderTopRightRadius:10,borderBottomLeftRadius:7,backgroundColor:'#2F8AD1',alignItems:'center',justifyContent:'center'},
  selectedDateHeading:{fontSize:11,fontWeight:'900',color:'#28715E',marginTop:9,marginBottom:6},
  slotInstruction:{fontSize:8,color:'#83939D',marginBottom:10,lineHeight:13},
  slotGrid:{flexDirection:'row',flexWrap:'wrap',justifyContent:'space-between',rowGap:9},
  slotCard:{width:'48.5%',minHeight:53,borderRadius:10,backgroundColor:'#EAF4FC',alignItems:'center',justifyContent:'center',paddingVertical:9,paddingHorizontal:5},
  slotCardSelected:{borderWidth:1.5,borderColor:'#2E86CD',backgroundColor:'#DDEEFF'},
  slotCardDisabled:{backgroundColor:'#F0F0F0',opacity:0.85},
  slotText:{fontSize:11,fontWeight:'800',color:'#155CAA'},
  slotTextSelected:{color:'#064C9A'},
  slotTextDisabled:{fontWeight:'500',color:'#929292'},
  slotFullText:{fontSize:8,color:'#969696',marginTop:2},
  emptyOptions:{backgroundColor:'#fff',borderWidth:1,borderColor:'#E7EEF2',borderRadius:10,padding:18,alignItems:'center',gap:8,marginTop:8},
  emptyOptionsTitle:{fontSize:10,fontWeight:'900',color:'#34566D',textAlign:'center'},
  dateOption:{flexDirection:'row',alignItems:'center',backgroundColor:'#fff',borderWidth:1,borderColor:'#E5EDF2',borderRadius:9,padding:11,marginBottom:7},
  dateOptionSelected:{backgroundColor:'#EAF5FA',borderColor:'#82BFD9'},
  dateOptionTitle:{fontSize:9,fontWeight:'900',color:'#36586D'},
  dateOptionSub:{fontSize:8,color:'#879EAC',marginTop:4},
  dateOptionTextSelected:{color:'#1778A5'},
  reasonInput:{minHeight:105,borderWidth:1,borderColor:'#DDE8EE',borderRadius:9,padding:11,fontSize:10,color:'#34576D',backgroundColor:'#FBFDFE'},
  timeInput:{height:42,borderWidth:1,borderColor:'#DDE8EE',borderRadius:9,paddingHorizontal:11,fontSize:10,color:'#34576D',backgroundColor:'#FBFDFE'},
  reasonCount:{fontSize:7,color:'#9AADB8',textAlign:'right',marginTop:5},
  modalBackdrop:{flex:1,backgroundColor:'#102F4388',justifyContent:'flex-end'},modalCard:{backgroundColor:'#fff',borderTopLeftRadius:20,borderTopRightRadius:20,paddingHorizontal:17,paddingTop:17,paddingBottom:Platform.OS==='ios'?25:17,maxHeight:'91%'},modalHeader:{flexDirection:'row',justifyContent:'space-between',alignItems:'flex-start',marginBottom:12},modalTitle:{fontSize:16,fontWeight:'900',color:'#294A60'},modalSub:{fontSize:8,color:'#91A2AE',marginTop:4},close:{width:30,height:30,borderRadius:9,backgroundColor:'#F2F6F8',alignItems:'center',justifyContent:'center'},stepRow:{height:5,flexDirection:'row',gap:5,marginBottom:15},stepDot:{height:4,flex:1,backgroundColor:'#E9F0F4',borderRadius:5},stepDotActive:{backgroundColor:'#1986B7'},modalScroll:{paddingBottom:8},stepTitle:{fontSize:13,fontWeight:'900',color:'#31566D'},stepDesc:{fontSize:8,color:'#8EA2AE',marginTop:4,marginBottom:14},profileChoice:{borderWidth:1,borderColor:'#B9DCEB',borderRadius:9,backgroundColor:'#F5FBFD',padding:11,flexDirection:'row',alignItems:'center',gap:10},profileInitial:{width:36,height:36,borderRadius:18,backgroundColor:'#DDEFF7',alignItems:'center',justifyContent:'center'},profileInitialText:{fontSize:11,color:'#1B7EA9',fontWeight:'900'},optionTitle:{fontSize:9,color:'#35586F',fontWeight:'900'},optionSub:{fontSize:7,color:'#8BA1AF',marginTop:3},fieldLabel:{fontSize:8,fontWeight:'900',letterSpacing:.6,color:'#6A8A9E',marginTop:16,marginBottom:8},choiceWrap:{flexDirection:'row',flexWrap:'wrap',gap:6},choice:{borderWidth:1,borderColor:'#E3EDF2',borderRadius:7,paddingHorizontal:9,paddingVertical:8,backgroundColor:'#fff'},choiceActive:{backgroundColor:'#E9F5FA',borderColor:'#81BFDA'},choiceText:{fontSize:8,color:'#77909F'},choiceTextActive:{fontWeight:'900',color:'#176F9A'},specialtyList:{gap:9},
  specialtyChoice:{minHeight:54,flexDirection:'row',alignItems:'center',justifyContent:'space-between',gap:8,backgroundColor:'#fff',borderWidth:1,borderColor:'#E5EDF2',borderRadius:10,paddingHorizontal:14,paddingVertical:13},
  specialtyText:{flex:1,fontSize:12,fontWeight:'800',color:'#35586F'},
  specialtyPrice:{fontSize:12,fontWeight:'900',color:'#1556C0'},
  specialtyBack:{flexDirection:'row',alignItems:'center',alignSelf:'flex-start',gap:5,backgroundColor:'#EAF5FA',borderRadius:8,paddingHorizontal:10,paddingVertical:8,marginBottom:12},
  specialtyBackText:{fontSize:8,fontWeight:'800',color:'#287FA9'},
  doctorScheduleSection:{backgroundColor:'#fff',borderWidth:1,borderColor:'#E7EEF2',borderRadius:12,padding:12,marginBottom:16},
  doctorScheduleHeader:{flexDirection:'row',alignItems:'center',gap:11,marginBottom:8},
  doctorAvatarLarge:{width:72,height:72,borderRadius:12,backgroundColor:'#E3F2F8',alignItems:'center',justifyContent:'center'},
  doctorPhoto:{width:72,height:72,borderRadius:12,backgroundColor:'#E3F2F8'},
  doctorInfoButton:{alignSelf:'flex-start',flexDirection:'row',alignItems:'center',gap:6,borderWidth:1,borderColor:'#D7E8F0',backgroundColor:'#F4FAFD',borderRadius:8,paddingHorizontal:10,paddingVertical:7,marginBottom:12},
  doctorInfoButtonText:{fontSize:8,fontWeight:'800',color:'#287FA9'},
  doctorInfoPanel:{backgroundColor:'#F7FAFC',borderRadius:9,padding:10,marginBottom:12},
  doctorInfoLabel:{fontSize:7,fontWeight:'800',color:'#8BA0AD',marginTop:4},
  doctorInfoValue:{fontSize:8,color:'#3A5C72',lineHeight:13,marginTop:2},
  doctorTimeGroup:{marginTop:8,paddingTop:9,borderTopWidth:1,borderTopColor:'#EEF2F4'},
  doctorTimeLabel:{fontSize:8,fontWeight:'800',color:'#66869A',marginBottom:8},
  doctorTimeNote:{fontSize:8,color:'#287FA9',marginBottom:8},
  doctorChoice:{flexDirection:'row',alignItems:'center',gap:9,borderWidth:1,borderColor:'#E7EEF2',borderRadius:8,padding:9,marginBottom:7},doctorChoiceActive:{backgroundColor:'#F2FAFC',borderColor:'#83C1DB'},doctorAvatar:{width:31,height:31,borderRadius:16,backgroundColor:'#E3F2F8',alignItems:'center',justifyContent:'center'},dayWrap:{flexDirection:'row',gap:6},dayChoice:{flex:1,borderWidth:1,borderColor:'#E5EDF2',borderRadius:8,alignItems:'center',paddingVertical:8,gap:3},dayChoiceActive:{backgroundColor:'#EAF5FA',borderColor:'#7DBBD7'},dayLabel:{fontSize:7,color:'#91A5B1'},dayNumber:{fontSize:17,fontWeight:'900',color:'#45697E'},dayMonth:{fontSize:6,color:'#91A5B1'},dayTextActive:{color:'#1778A5'},timeWrap:{flexDirection:'row',flexWrap:'wrap',gap:7},timeChoice:{borderWidth:1,borderColor:'#E5EDF2',borderRadius:7,paddingHorizontal:11,paddingVertical:8},timeChoiceActive:{backgroundColor:'#EAF5FA',borderColor:'#82BFD9'},timeText:{fontSize:8,color:'#7893A2'},timeTextActive:{color:'#1778A5',fontWeight:'900'},summaryCard:{backgroundColor:'#F7FAFC',borderWidth:1,borderColor:'#E7EEF2',borderRadius:8,paddingHorizontal:10,marginTop:4},summaryLine:{flexDirection:'row',justifyContent:'space-between',gap:8,paddingVertical:9,borderBottomWidth:1,borderBottomColor:'#EAF0F3'},summaryLabel:{fontSize:8,color:'#8BA0AD'},summaryValue:{fontSize:8,color:'#3A5C72',fontWeight:'800',textAlign:'right',flex:1},insuranceChoice:{flexDirection:'row',alignItems:'center',gap:7,marginBottom:9},note:{flexDirection:'row',alignItems:'center',gap:6,backgroundColor:'#EFF7FA',padding:9,borderRadius:7,marginTop:10},noteText:{fontSize:7,lineHeight:11,color:'#6C91A3',flex:1},modalActions:{flexDirection:'row',gap:8,marginTop:13,borderTopWidth:1,borderTopColor:'#EEF2F4',paddingTop:12},backButton:{height:41,paddingHorizontal:14,borderRadius:8,borderWidth:1,borderColor:'#E3EBF0',alignItems:'center',justifyContent:'center'},backButtonText:{fontSize:9,fontWeight:'800',color:'#698699'},confirmButton:{height:41,flex:1,backgroundColor:'#1681B0',borderRadius:8,alignItems:'center',justifyContent:'center',flexDirection:'row',gap:7},confirmText:{fontSize:9,fontWeight:'900',color:'#fff'},
  infoScreen:{padding:17,paddingBottom:30,backgroundColor:'#F4F8FB',flexGrow:1},infoTitle:{fontSize:21,color:'#194F72',fontWeight:'900'},infoSubtitle:{fontSize:9,lineHeight:14,color:'#8BA1AF',marginTop:5,marginBottom:18},noticeCard:{flexDirection:'row',gap:10,backgroundColor:'#fff',borderWidth:1,borderColor:'#E6EEF3',borderRadius:9,padding:12,marginBottom:9},noticeIcon:{width:33,height:33,borderRadius:9,backgroundColor:'#E7F3FA',alignItems:'center',justifyContent:'center'},noticeTitle:{fontSize:9,fontWeight:'900',color:'#34566D'},noticeBody:{fontSize:8,lineHeight:12,color:'#849CA9',marginTop:4},noticeDate:{fontSize:7,color:'#A6B5BE',marginTop:6},settingsRow:{minHeight:48,backgroundColor:'#fff',borderWidth:1,borderColor:'#E7EEF2',borderRadius:9,paddingHorizontal:12,marginBottom:8,flexDirection:'row',alignItems:'center',gap:10},settingsText:{flex:1,fontSize:9,color:'#46677D',fontWeight:'700'},infoHero:{height:115,backgroundColor:'#E3F2F8',borderRadius:12,alignItems:'center',justifyContent:'center',marginBottom:15},infoBullet:{flexDirection:'row',gap:10,backgroundColor:'#fff',borderWidth:1,borderColor:'#E7EEF2',borderRadius:8,padding:12,marginBottom:8},infoNumber:{width:22,height:22,borderRadius:11,backgroundColor:'#E5F3F9',color:'#2484AE',textAlign:'center',textAlignVertical:'center',fontSize:9,fontWeight:'900',overflow:'hidden'},infoBody:{flex:1,fontSize:9,lineHeight:15,color:'#547287'}
});
