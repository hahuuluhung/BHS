import { useEffect, useMemo, useState } from 'react';
import { useNavigate } from 'react-router-dom';
import { ArrowLeft, ArrowRight, CheckCircle2, CalendarDays, UserRound, Stethoscope, ShieldCheck } from 'lucide-react';
import { useCreateAppointmentMutation, usePatientAppointmentOptionsQuery } from '../../api/queries';
import { useAuth } from '../../AuthContext.jsx';
import { useToast } from '../../components/ToastProvider';
import { clearLocalDraft } from '../../utils/localDrafts';

function displayDate(value) {
  if (!value) return '';
  const [year, month, day] = value.split('-');
  return `${day}/${month}/${year}`;
}

const WEEKDAY_ORDER = ['Thứ Hai', 'Thứ Ba', 'Thứ Tư', 'Thứ Năm', 'Thứ Sáu', 'Thứ Bảy', 'Chủ Nhật'];
const formatServicePrice = (amount) => amount == null
  ? 'Chưa cập nhật'
  : `${Number(amount).toLocaleString('vi-VN')} ₫`;

export default function PortalBooking() {
  const { user } = useAuth();
  const navigate = useNavigate();
  const notify = useToast();
  const draftKey = `patient:${user?.MaTaiKhoan || user?.benhnhan?.MaBenhNhan}:booking`;
  const [step, setStep] = useState(1);
  const [department, setDepartment] = useState('');
  const [doctorId, setDoctorId] = useState('');
  const [scheduleId, setScheduleId] = useState('');
  const [date, setDate] = useState('');
  const [slotId, setSlotId] = useState('');
  const createAppointment = useCreateAppointmentMutation();
  const { data: options, isPending: optionsLoading, error: optionsError } = usePatientAppointmentOptionsQuery();
  const [done, setDone] = useState(false);

  useEffect(() => clearLocalDraft(draftKey), [draftKey]);
  const schedules = options?.schedules || [];
  const doctors = useMemo(() => {
    const doctorsById = new Map();
    schedules.forEach((schedule) => {
      if (!doctorsById.has(String(schedule.doctorId))) {
        doctorsById.set(String(schedule.doctorId), {
          id: schedule.doctorId,
          name: schedule.doctor,
          specialty: schedule.specialty,
          department: schedule.department,
          servicePrice: schedule.servicePrice,
        });
      }
    });
    return [...doctorsById.values()];
  }, [schedules]);
  const specialties = useMemo(
    () => [...new Map(doctors.filter((doctor) => doctor.department).map((doctor) => [
      doctor.department,
      { name: doctor.department, servicePrice: doctor.servicePrice },
    ])).values()],
    [doctors],
  );
  const availableDoctors = doctors.filter((doctor) => doctor.department === department);
  const selectedDoctor = doctors.find((doctor) => String(doctor.id) === String(doctorId));
  const doctorSchedules = schedules
    .filter((schedule) => String(schedule.doctorId) === String(doctorId))
    .sort((left, right) => (
      WEEKDAY_ORDER.indexOf(left.weekday) - WEEKDAY_ORDER.indexOf(right.weekday)
      || left.startTime.localeCompare(right.startTime)
    ));
  const selectedSchedule = schedules.find((schedule) => String(schedule.id) === String(scheduleId));
  const availableDates = selectedSchedule?.availableDates || [];
  const selectedDate = availableDates.find((item) => item.date === date);
  const availableSlots = selectedDate?.availableSlots || [];
  const selectedSlot = availableSlots.find((slot) => String(slot.id) === String(slotId));

  const next = () => setStep(s => Math.min(4, s + 1));
  const back = () => setStep(s => Math.max(1, s - 1));
  const submit = async () => {
    try {
      await createAppointment.mutateAsync({
        slotId,
        date,
      });
      clearLocalDraft(draftKey);
      setDone(true);
      notify('Đã lưu lịch khám. Quầy tiếp nhận có thể xác nhận khi bạn đến khám.');
    } catch (error) {
      notify(error.message || 'Chưa gửi được yêu cầu. Vui lòng kiểm tra kết nối API hoặc thử lại.', 'error');
    }
  };
  if (done) return <div className="umc-booking-page"><div className="umc-booking-success"><CheckCircle2 size={54}/><h1>Đã lưu lịch khám</h1><p>Lịch hẹn đã được lưu vào hệ thống. Bạn có thể khai phiếu tự khai trong mục lịch hẹn; quầy tiếp nhận sẽ thấy lịch để xác nhận khi bạn đến khám.</p><button className="button button-primary" onClick={() => navigate('/portal/appointments')}>Xem lịch hẹn <ArrowRight size={15}/></button></div></div>;
  return <div className="umc-booking-page">
    <button className="umc-back-link" onClick={() => navigate('/portal')}><ArrowLeft size={16}/> Về trang chủ</button>
    <div className="umc-booking-title"><span className="umc-eyebrow">ĐĂNG KÝ KHÁM TRỰC TUYẾN</span><h1>Đặt lịch khám</h1><p>Thực hiện theo từng bước để đăng ký lịch khám phù hợp.</p></div>
    <div className="umc-stepper">{['Hồ sơ', 'Thông tin khám', 'Ngày & giờ', 'Xác nhận'].map((label, i) => <div className={`umc-step ${step === i + 1 ? 'active' : ''} ${step > i + 1 ? 'done' : ''}`} key={label}><span>{step > i + 1 ? <CheckCircle2 size={17}/> : i + 1}</span><small>{label}</small></div>)}</div>
    <section className="umc-booking-card">
      {step === 1
        && <>
        <div className="umc-booking-card-title"><UserRound size={20}/>
          <div>
            <h2>Chọn hồ sơ người bệnh</h2>
            <p>Chọn hồ sơ cần sử dụng cho lần đặt khám này.</p>
          </div>
        </div>
        <label className="umc-profile-option selected">
          <input type="radio" checked readOnly/>
          <span className="umc-profile-avatar">TN</span>
          <span>
            <b>{user?.benhnhan?.HoTen}</b>
            <small>Hồ sơ cá nhân</small>
          </span>
          <CheckCircle2 size={19}/>
        </label>
        <div className="umc-inline-note">Thông tin hồ sơ được lấy từ tài khoản đã đăng nhập.</div>
        </>
      }
      {step === 2
          && <>
            <div className="umc-booking-card-title"><Stethoscope size={20}/>
              <div>
                <h2>Chọn thông tin khám</h2>
                  <p>Chọn chuyên khoa trước, sau đó chọn bác sĩ phù hợp.</p>
              </div>
            </div>
              {optionsLoading && <p>Đang tải danh sách bác sĩ...</p>}
              {optionsError && <p role="alert">Không tải được danh sách bác sĩ: {optionsError.message}</p>}
              {!optionsLoading && !optionsError && !doctors.length && <p>Hiện chưa có bác sĩ mở lịch khám.</p>}
              <label className="umc-field-label" htmlFor="booking-department">1. Chọn chuyên khoa</label>
              <select
                id="booking-department"
                className="umc-booking-department-select"
                value={department}
                disabled={!specialties.length}
                onChange={(event) => {
                  setDepartment(event.target.value);
                  setDoctorId('');
                  setScheduleId('');
                  setDate('');
                  setSlotId('');
                }}>
                <option value="" disabled>-- Chọn chuyên khoa --</option>
                {specialties.map((item) => <option key={item.name} value={item.name}>
                  {item.name} · {formatServicePrice(item.servicePrice)}
                </option>)}
              </select>
              {department && <>
              <label className="umc-field-label">2. Chọn bác sĩ</label>
              <div className="umc-doctor-options">
                {
                  availableDoctors.map(doctor =>
                      <button
                          key={doctor.id}
                          className={`umc-doctor-option ${String(doctorId) === String(doctor.id) ? 'selected' : ''}`}
                          onClick={() => {
                            setDoctorId(doctor.id);
                            setScheduleId('');
                            setDate('');
                            setSlotId('');
                          }}>
                        <span className="umc-doctor-avatar"><Stethoscope size={18}/></span>
                        <span>
                          <b>{doctor.name}</b>
                          <small>{doctor.department}{doctor.specialty ? ` · ${doctor.specialty}` : ''} · Phí khám: {formatServicePrice(doctor.servicePrice)}</small>
                        </span>{String(doctorId) === String(doctor.id) && <CheckCircle2 size={18}/>}
                      </button>)
                }
            </div>
              </>}
              {!department && <div className="umc-inline-note">Chọn chuyên khoa ở trên để xem danh sách bác sĩ.</div>}
          </>
      }
      {step === 3 && <>
        <div className="umc-booking-card-title"><CalendarDays size={20}/><div><h2>Chọn thứ, ngày và giờ khám</h2><p>Chọn thứ bác sĩ làm việc, ngày khám rồi chọn khung giờ còn trống.</p></div></div>
        {!selectedDoctor ? <div className="clinical-empty">Quay lại để chọn bác sĩ.</div> : <div className="umc-slot-availability">
          <div className="umc-slot-doctor">
            <span className="umc-slot-doctor-avatar"><Stethoscope size={21}/></span>
            <span><b>{selectedDoctor.name}</b><small>{selectedDoctor.department}{selectedDoctor.specialty ? ` · ${selectedDoctor.specialty}` : ''} · Phí khám: {formatServicePrice(selectedDoctor.servicePrice)}</small></span>
            <button type="button" className="umc-slot-change" onClick={() => setStep(2)}>Đổi bác sĩ</button>
          </div>
          <div className="umc-slot-divider"/>
          <label className="umc-field-label">Thứ khám</label>
          <div className="umc-slot-day-grid">{doctorSchedules.map((schedule) => <button type="button" key={schedule.id} onClick={() => { setScheduleId(schedule.id); setDate(''); setSlotId(''); }} className={`umc-slot-day ${String(scheduleId) === String(schedule.id) ? 'selected' : ''}`} aria-pressed={String(scheduleId) === String(schedule.id)}>
              <small>{schedule.weekday}</small>
              <b>{schedule.note || 'Lịch khám'}</b>
              <small>{schedule.startTime} - {schedule.endTime}</small>
            </button>)}</div>
          {!selectedSchedule && <div className="umc-inline-note">Chọn thứ bác sĩ làm việc để xem các ngày có thể đặt.</div>}
          {selectedSchedule && <>
            <label className="umc-field-label">Ngày khám</label>
            <div className="umc-slot-day-grid">
              {availableDates.map((item) =>
                  <button
                      type="button"
                      key={item.date}
                      disabled={!item.available}
                      onClick={() => { setDate(item.date); setSlotId(''); }}
                      className={`umc-slot-day ${date === item.date ? 'selected' : ''}`}
                      aria-pressed={date === item.date}
                  >
                <small>{item.weekday}</small>
                <b>{displayDate(item.date)}</b>
                {!item.available && <small>Hết chỗ</small>}
              </button>)}</div>
          </>}
          {selectedDate && <>
            <h3 className="umc-slot-date-heading">{displayDate(date)} · {selectedDate.weekday}</h3>
            <label className="umc-field-label">Khung giờ khám</label>
            <div className="umc-slot-time-grid">
              {availableSlots.map((slot) =>
                  <button
                      type="button"
                      key={slot.id}
                      disabled={!slot.available}
                      onClick={() => setSlotId(slot.id)}
                      className={`umc-slot-time ${String(slotId) === String(slot.id) ? 'selected' : ''}`}
                      aria-pressed={String(slotId) === String(slot.id)}
                  >
              <span>{slot.label || slot.startTime}</span>
              <small>{slot.available ? `Còn ${slot.remaining} chỗ` : 'Hết chỗ'}</small>
            </button>)}</div>
          </>}
          {selectedSchedule && !selectedDate && <div className="umc-inline-note">Chọn một ngày còn chỗ để xem khung giờ khám.</div>}
        </div>}
      </>}
      {step === 4 && <>
        <div className="umc-booking-card-title"><ShieldCheck size={20}/><div><h2>Xác nhận thông tin</h2><p>Kiểm tra thông tin trước khi gửi yêu cầu.</p></div></div>
        <div className="umc-confirm-list"><div><small>Người bệnh</small><b>{user?.benhnhan?.HoTen}</b></div><div><small>Chuyên khoa</small><b>{selectedDoctor?.department}</b></div><div><small>Bác sĩ</small><b>{selectedDoctor?.name}</b></div><div><small>Phí khám dự kiến</small><b>{formatServicePrice(selectedDoctor?.servicePrice)}</b></div><div><small>Thứ khám</small><b>{selectedSchedule?.weekday} · {selectedSchedule?.note}</b></div><div><small>Ngày khám</small><b>{displayDate(date)}</b></div><div><small>Giờ khám</small><b>{selectedSlot?.label || selectedSlot?.startTime}</b></div></div>
        <div className="clinical-intake-warning"><ShieldCheck size={16}/><span>Phiếu tự khai được liên kết với phiên khám và có thể điền trong mục “Lịch sử đặt khám” sau khi lưu lịch.</span></div>
      </>}
      <div className="umc-booking-actions">
        {step > 1 && <button className="button button-secondary" onClick={back}><ArrowLeft size={15}/> Quay lại</button>}
        {step < 4 ? <button className="button button-primary" onClick={() => {
          if (step === 2 && (!department || !selectedDoctor)) return notify('Vui lòng chọn chuyên khoa và bác sĩ.', 'error');
          if (step === 3 && (!selectedSchedule || !date || !selectedSlot?.available)) return notify('Vui lòng chọn thứ, ngày và khung giờ còn chỗ.', 'error');
          next();
        }}>Tiếp tục <ArrowRight size={15}/></button> : <button className="button button-primary" onClick={submit} disabled={createAppointment.isPending}>{createAppointment.isPending ? 'Đang gửi...' : 'Gửi yêu cầu đặt khám'} <ArrowRight size={15}/></button>}
      </div>
    </section>
  </div>;
}
