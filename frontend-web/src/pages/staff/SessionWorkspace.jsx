import { useEffect, useMemo, useState } from 'react';
import { useNavigate, useOutletContext, useParams, useSearchParams } from 'react-router-dom';
import {
  Activity, AlertCircle, ArrowLeft, Check, CheckCircle2, ClipboardCheck,
  FileHeart, HeartPulse, Save, Stethoscope, UserRound,
} from 'lucide-react';
import { calculateAge, getSessionStatus } from '../../data/clinicalSession';
import { hospitalApi } from '../../api/client';
import { hospitalQueryKeys, useStaffMutation, useStaffSessionQuery } from '../../api/queries';
import { useToast } from '../../components/ToastProvider';
import { clearLocalDraft, readLocalDraft, writeLocalDraft } from '../../utils/localDrafts';

const emptyIntake = {
  symptoms: '', weight: '', height: '', allergy: '', medication: '', confirmed: false,
};
const emptyVitals = {
  systolic: '', diastolic: '', pulse: '', temperature: '', spo2: '',
  weight: '', height: '', bmi: '', note: '',
};
const emptyConclusion = { exam: '', diagnosis: '', treatment: '', advice: '' };

function localDateKey(date = new Date()) {
  return `${date.getFullYear()}-${String(date.getMonth() + 1).padStart(2, '0')}-${String(date.getDate()).padStart(2, '0')}`;
}

function calculateBmi(weight, height) {
  const kilograms = Number(weight);
  const centimeters = Number(height);
  if (!Number.isFinite(kilograms) || !Number.isFinite(centimeters) || kilograms <= 0 || centimeters <= 0) return '';
  return (kilograms / ((centimeters / 100) ** 2)).toFixed(1);
}

function InfoItem({ label, value }) {
  return <div className="session-info-item"><small>{label}</small><b>{value || 'Chưa cập nhật'}</b></div>;
}

function SectionHeading({ icon: Icon, eyebrow, title, description, action }) {
  return <div className="session-section-heading">
    <span className="session-section-icon"><Icon size={19} /></span>
    <div className="session-section-title"><span>{eyebrow}</span><h3>{title}</h3>{description && <p>{description}</p>}</div>
    {action && <div className="session-section-action">{action}</div>}
  </div>;
}

export default function SessionWorkspace() {
  const { sessionId } = useParams();
  const { staff } = useOutletContext();
  const notify = useToast();
  const intakeDraftKey = `staff:${staff.accountId}:session:${sessionId}:intake`;
  const vitalsDraftKey = `staff:${staff.accountId}:session:${sessionId}:vitals`;
  const conclusionDraftKey = `staff:${staff.accountId}:session:${sessionId}:conclusion`;
  const navigate = useNavigate();
  const [searchParams] = useSearchParams();
  const isDoctor = staff.role === 'doctor';
  const isNurse = staff.role === 'nurse';
  const requestedTab = searchParams.get('tab') || 'patient';
  const activeTab = ['patient', 'intake', 'vitals', ...(isDoctor ? ['conclusion'] : [])].includes(requestedTab)
    ? requestedTab
    : 'patient';

  const { data: detail, isPending, error } = useStaffSessionQuery(sessionId);
  const session = detail?.session ? {
    ...detail.session,
    start: detail.session.time,
  } : null;
  const patient = detail?.patient;
  const appointment = session ? {
    time: session.time,
    scheduleTime: session.scheduleTime,
  } : null;
  const doctor = session ? { name: session.doctor } : null;
  const intake = detail?.intake;
  const vital = detail?.vitals ? { ...detail.vitals, staffName: detail.vitals.nurseName || 'Chưa ghi nhận' } : null;
  const conclusion = detail?.conclusion;
  const [today, setToday] = useState(() => localDateKey());
  const [currentTime, setCurrentTime] = useState(() => Date.now());
  const canEditConclusion = session?.status !== 2 || Boolean(conclusion?.canEdit && conclusion?.createdDate === today);
  const nurseEditDeadline = Date.parse(session?.nurseEditDeadline || '');
  const canEditNursing = Boolean(
    isNurse
    && session?.nurseCanEdit
    && Number.isFinite(nurseEditDeadline)
    && currentTime < nurseEditDeadline,
  );
  const lockedNurseView = Boolean(isNurse && session && !canEditNursing);
  const nurseEditLockReason = session?.nurseEditLockReason
    || (!session?.startAt
      ? 'Phiên khám chưa có thời điểm check-in hợp lệ; không thể chỉnh sửa hồ sơ.'
      : Number.isFinite(nurseEditDeadline) && currentTime >= nurseEditDeadline
        ? 'Đã quá 24 giờ kể từ thời điểm check-in; hồ sơ điều dưỡng chỉ còn xem.'
        : 'Phiên khám đã kết thúc hoặc hồ sơ chỉ còn quyền xem.');
  const conclusionCreatedDate = conclusion?.createdDate
    ? new Date(`${conclusion.createdDate}T00:00:00`).toLocaleDateString('vi-VN')
    : '';

  const hasAccess = Boolean(session && patient);
  const backPath = isDoctor ? '/staff/clinical' : '/staff/care';

  const invalidateKeys = [hospitalQueryKeys.staffSession(sessionId), hospitalQueryKeys.staffSessions];
  const saveIntakeMutation = useStaffMutation(
    (payload) => hospitalApi.saveStaffIntake(sessionId, payload),
    invalidateKeys,
  );
  const saveVitalsMutation = useStaffMutation(
    (payload) => hospitalApi.saveStaffVitals(sessionId, payload),
    invalidateKeys,
  );
  const saveConclusionMutation = useStaffMutation(
    (payload) => hospitalApi.saveStaffConclusion(sessionId, payload),
    invalidateKeys,
  );

  const [intakeDraft, setIntakeDraft] = useState({ ...emptyIntake });
  const [vitalsDraft, setVitalsDraft] = useState({ ...emptyVitals });
  const [conclusionDraft, setConclusionDraft] = useState({ ...emptyConclusion });
  const [hydratedDraftKeys, setHydratedDraftKeys] = useState({});
  const [dirtyDrafts, setDirtyDrafts] = useState({});
  const [intakeMessage, setIntakeMessage] = useState('');
  const [vitalsMessage, setVitalsMessage] = useState('');
  const [conclusionMessage, setConclusionMessage] = useState('');
  const [intakeError, setIntakeError] = useState('');
  const [vitalsError, setVitalsError] = useState('');
  const [conclusionError, setConclusionError] = useState('');

  useEffect(() => {
    const timer = window.setInterval(() => {
      setToday(localDateKey());
      setCurrentTime(Date.now());
    }, 30_000);
    return () => window.clearInterval(timer);
  }, []);

  useEffect(() => {
    const savedDraft = lockedNurseView ? null : readLocalDraft(intakeDraftKey);
    if (lockedNurseView) clearLocalDraft(intakeDraftKey);
    setIntakeDraft(savedDraft || (intake ? { ...emptyIntake, ...intake } : { ...emptyIntake }));
    setDirtyDrafts((previous) => ({ ...previous, intake: Boolean(savedDraft) }));
    setHydratedDraftKeys((previous) => ({ ...previous, intake: intakeDraftKey }));
    setIntakeMessage('');
    setIntakeError('');
  }, [intake?.id, intakeDraftKey, lockedNurseView, sessionId]);

  useEffect(() => {
    const intakeMeasurements = {
      weight: intake?.weight || '',
      height: intake?.height || '',
    };
    const savedDraft = lockedNurseView ? null : readLocalDraft(vitalsDraftKey);
    if (lockedNurseView) clearLocalDraft(vitalsDraftKey);
    const nextDraft = savedDraft || (vital ? { ...emptyVitals, ...vital } : {
      ...emptyVitals,
      ...intakeMeasurements,
    });
    nextDraft.bmi = calculateBmi(nextDraft.weight, nextDraft.height);
    setVitalsDraft(nextDraft);
    setDirtyDrafts((previous) => ({ ...previous, vitals: Boolean(savedDraft) }));
    setHydratedDraftKeys((previous) => ({ ...previous, vitals: vitalsDraftKey }));
    setVitalsMessage('');
    setVitalsError('');
  }, [sessionId, vital?.id, intake?.id, intake?.weight, intake?.height, vitalsDraftKey, lockedNurseView]);

  useEffect(() => {
    const savedDraft = readLocalDraft(conclusionDraftKey);
    setConclusionDraft(savedDraft || (conclusion ? { ...emptyConclusion, ...conclusion } : { ...emptyConclusion }));
    setDirtyDrafts((previous) => ({ ...previous, conclusion: Boolean(savedDraft) }));
    setHydratedDraftKeys((previous) => ({ ...previous, conclusion: conclusionDraftKey }));
    setConclusionMessage('');
    setConclusionError('');
  }, [sessionId, conclusion?.id, conclusionDraftKey]);

  useEffect(() => {
    if (canEditNursing && hydratedDraftKeys.intake === intakeDraftKey && dirtyDrafts.intake) writeLocalDraft(intakeDraftKey, intakeDraft);
  }, [canEditNursing, dirtyDrafts.intake, hydratedDraftKeys.intake, intakeDraft, intakeDraftKey]);

  useEffect(() => {
    if (canEditNursing && hydratedDraftKeys.vitals === vitalsDraftKey && dirtyDrafts.vitals) writeLocalDraft(vitalsDraftKey, vitalsDraft);
  }, [canEditNursing, dirtyDrafts.vitals, hydratedDraftKeys.vitals, vitalsDraft, vitalsDraftKey]);

  useEffect(() => {
    if (hydratedDraftKeys.conclusion === conclusionDraftKey && dirtyDrafts.conclusion) writeLocalDraft(conclusionDraftKey, conclusionDraft);
  }, [dirtyDrafts.conclusion, hydratedDraftKeys.conclusion, conclusionDraft, conclusionDraftKey]);

  const age = useMemo(() => calculateAge(patient?.dob), [patient?.dob]);
  const previousVisits = detail?.previousVisits || [];

  function updateIntake(field, value) {
    setIntakeDraft((previous) => ({ ...previous, [field]: value }));
    setDirtyDrafts((previous) => ({ ...previous, intake: true }));
    setIntakeMessage('');
    setIntakeError('');
  }

  async function saveIntake(shouldConfirm = false) {
    if (!session) return;
    try {
      const result = await saveIntakeMutation.mutateAsync({
        TrieuChung: intakeDraft.symptoms,
        CanNang: intakeDraft.weight,
        ChieuCao: intakeDraft.height,
        DiUng: intakeDraft.allergy,
        ThuocDangSuDung: intakeDraft.medication,
        confirm: shouldConfirm,
      });
      setIntakeDraft({ ...emptyIntake, ...result.item });
      clearLocalDraft(intakeDraftKey);
      setDirtyDrafts((previous) => ({ ...previous, intake: false }));
      setIntakeError('');
      setIntakeMessage(shouldConfirm ? 'Đã lưu và xác nhận phiếu tự khai.' : 'Đã lưu bản nháp phiếu tự khai.');
      notify(shouldConfirm ? 'Đã lưu và xác nhận phiếu tự khai.' : 'Đã lưu bản nháp phiếu tự khai.');
    } catch (mutationError) {
      setIntakeMessage('');
      setIntakeError(mutationError.message || 'Không thể lưu phiếu tự khai.');
      notify(mutationError.message || 'Không thể lưu phiếu tự khai. Bản nháp vẫn được lưu trên thiết bị.', 'error');
    }
  }

  function updateVitals(field, value) {
    setVitalsDraft((previous) => {
      const next = { ...previous, [field]: value };
      if (field === 'weight' || field === 'height') {
        next.bmi = calculateBmi(next.weight, next.height);
      }
      return next;
    });
    setDirtyDrafts((previous) => ({ ...previous, vitals: true }));
    setVitalsMessage('');
    setVitalsError('');
  }

  async function saveVitals() {
    if (!session) return;
    const requiredFields = ['systolic', 'diastolic', 'pulse', 'temperature', 'spo2', 'weight', 'height', 'bmi'];
    if (requiredFields.some((field) => String(vitalsDraft[field] ?? '').trim() === '')) {
      setVitalsError('Vui lòng nhập đầy đủ các chỉ số sinh hiệu trước khi lưu.');
      return;
    }
    try {
      const result = await saveVitalsMutation.mutateAsync({
        HuyetApTamThu: vitalsDraft.systolic,
        HuyetApTamTruong: vitalsDraft.diastolic,
        NhipTim: vitalsDraft.pulse,
        NhietDo: vitalsDraft.temperature,
        SpO2: vitalsDraft.spo2,
        CanNang: vitalsDraft.weight,
        ChieuCao: vitalsDraft.height,
        GhiChu: vitalsDraft.note,
      });
      setVitalsDraft({ ...emptyVitals, ...result.item });
      clearLocalDraft(vitalsDraftKey);
      setDirtyDrafts((previous) => ({ ...previous, vitals: false }));
      setVitalsError('');
      setVitalsMessage('Đã lưu thông số sinh hiệu cho phiên khám này. Hồ sơ đã sẵn sàng chuyển đến bác sĩ.');
      notify('Đã lưu sinh hiệu cho phiên khám.');
    } catch (mutationError) {
      setVitalsMessage('');
      setVitalsError(mutationError.message || 'Không thể lưu sinh hiệu.');
      notify(mutationError.message || 'Không thể lưu sinh hiệu. Bản nháp vẫn được lưu trên thiết bị.', 'error');
    }
  }

  function updateConclusion(field, value) {
    setConclusionDraft((previous) => ({ ...previous, [field]: value }));
    setDirtyDrafts((previous) => ({ ...previous, conclusion: true }));
    setConclusionMessage('');
    setConclusionError('');
  }

  async function saveConclusion(complete = false) {
    if (!session) return;
    const fields = ['exam', 'diagnosis', 'treatment', 'advice'];
    const hasAnyValue = fields.some((field) => String(conclusionDraft[field] || '').trim());
    if (!hasAnyValue) {
      setConclusionError('Nhập ít nhất một nội dung kết luận trước khi lưu bản nháp.');
      return;
    }
    if (complete && ['exam', 'diagnosis'].some((field) => !String(conclusionDraft[field] || '').trim())) {
      setConclusionError('Để kết thúc phiên khám, vui lòng nhập kết quả khám lâm sàng và chẩn đoán.');
      return;
    }
    if (complete && (!vital || !intake?.confirmed)) {
      setConclusionError('Chưa thể kết thúc phiên khám vì cần có sinh hiệu và phiếu tự khai đã được điều dưỡng xác nhận.');
      return;
    }

    try {
      const result = await saveConclusionMutation.mutateAsync({
        KetQuaKham: conclusionDraft.exam,
        ChanDoan: conclusionDraft.diagnosis,
        HuongDieuTri: conclusionDraft.treatment,
        LoiDan: conclusionDraft.advice,
        complete,
      });
      setConclusionDraft({ ...emptyConclusion, ...result.item });
      clearLocalDraft(conclusionDraftKey);
      setDirtyDrafts((previous) => ({ ...previous, conclusion: false }));
      setConclusionError('');
      setConclusionMessage(complete
        ? 'Đã lưu kết luận minh họa và hoàn tất phiên khám.'
        : 'Đã lưu bản nháp kết luận khám minh họa.');
      notify(complete ? 'Đã lưu kết luận và hoàn tất phiên khám.' : 'Đã lưu bản nháp kết luận khám.');
    } catch (mutationError) {
      setConclusionMessage('');
      setConclusionError(mutationError.message || 'Không thể lưu kết luận khám.');
      notify(mutationError.message || 'Không thể lưu kết luận khám. Bản nháp vẫn được lưu trên thiết bị.', 'error');
    }
  }

  if (!hasAccess) {
    return <div className="clinical-page">
      <div className="clinical-panel session-not-found">
        <AlertCircle size={24} />
        <h2>{isPending ? 'Đang tải hồ sơ' : 'Không thể mở phiên khám'}</h2>
        <p>{isPending ? 'Đang tải dữ liệu từ hệ thống bệnh viện.' : error?.message || 'Không tìm thấy phiên khám hoặc tài khoản hiện tại không được phân công truy cập.'}</p>
        <button className="clinical-outline-btn" onClick={() => navigate(backPath)}><ArrowLeft size={15} /> Về bàn làm việc</button>
      </div>
    </div>;
  }

  return <div className="clinical-page session-workspace">
    <div className="clinical-page-heading session-workspace-heading">
      <div>
        <span className="clinical-eyebrow">HỒ SƠ LÀM VIỆC RIÊNG</span>
        <h1>{patient.name}</h1>
        <p>{session.source || 'Phiên khám theo lịch'} · {appointment?.scheduleTime || appointment?.time || session.start || 'Chưa có giờ khám'}</p>
      </div>
      <button className="clinical-outline-btn" onClick={() => navigate(backPath)}><ArrowLeft size={15} /> Về bàn làm việc</button>
    </div>

    {activeTab === 'patient' && <section className="clinical-panel session-patient-panel">
      <SectionHeading icon={UserRound} eyebrow="THÔNG TIN NGƯỜI BỆNH" title="Thông tin bệnh nhân" description="Thông tin định danh để đối chiếu trong phiên khám hiện tại." />
      <div className="session-patient-summary">
        <span className="clinical-profile-avatar">{patient.name.split(' ').slice(-2).map((part) => part[0]).join('')}</span>
        <div><h2>{patient.name}</h2><p>{patient.gender} · {age}</p></div>
        <span className={`clinical-status ${session.status === 2 ? 'complete' : session.status === 1 ? 'progress' : 'waiting'}`}>{getSessionStatus(session.status)}</span>
      </div>
      <div className="session-info-grid">
        <InfoItem label="Ngày sinh" value={patient.dob ? patient.dob.split('-').reverse().join('/') : ''} />
        <InfoItem label="Số điện thoại" value={patient.phone} />
        <InfoItem label="CCCD" value={patient.cccd} />
        <InfoItem label="Email" value={patient.email} />
        <InfoItem label="Địa chỉ" value={patient.address} />
        <InfoItem label="Bác sĩ phụ trách" value={doctor?.name || 'Chưa phân công'} />
        <InfoItem label="Hình thức tiếp nhận" value={session.source || 'Theo lịch hẹn'} />
      </div>
      {isDoctor && <div className="session-history-block">
        <h4><FileHeart size={16} /> 3 lần khám gần nhất</h4>
        {previousVisits.length ? <div className="session-history-list">{previousVisits.map((previous) => <div key={previous.id}>
          <b>{previous.department || 'Khám bệnh'} · {(previous.endAt || previous.date || '').split('T')[0].split('-').reverse().join('/') || 'Ngày chưa rõ'}</b>
          <span>{previous.doctor || 'Chưa ghi nhận bác sĩ'}</span>
          <p><strong>Kết quả khám:</strong> {previous.conclusion?.exam || 'Chưa ghi nhận'}</p>
          <p><strong>Chẩn đoán:</strong> {previous.conclusion?.diagnosis || 'Chưa ghi nhận'}</p>
        </div>)}</div> : <div className="clinical-empty session-empty-note">Chưa có phiên khám nào đã hoàn tất trước phiên hiện tại.</div>}
      </div>}
    </section>}

    {activeTab === 'intake' && <section className="clinical-panel session-record-panel">
      <SectionHeading icon={ClipboardCheck} eyebrow="THÔNG TIN DO NGƯỜI BỆNH KHAI" title="Phiếu tự khai" description="Phiếu được khởi tạo theo lịch hẹn hoặc bổ sung tại hồ sơ khám trực tiếp khi cần." action={<span className={`clinical-status ${intake?.confirmed ? 'complete' : 'waiting'}`}>{intake?.confirmed ? 'Đã xác nhận' : intake ? 'Chưa xác nhận' : 'Chưa tạo phiếu'}</span>} />
      {isDoctor ? <>
        {intake ? <div className="session-readonly-grid">
          <InfoItem label="Triệu chứng hiện tại" value={intake.symptoms} />
          <InfoItem label="Cân nặng khai báo" value={intake.weight} />
          <InfoItem label="Chiều cao khai báo" value={intake.height} />
          <InfoItem label="Dị ứng" value={intake.allergy} />
          <InfoItem label="Thuốc đang sử dụng" value={intake.medication} />
        </div> : <div className="clinical-empty session-empty-note">Phiên khám này chưa phát sinh phiếu tự khai. Điều dưỡng có thể bổ sung khi cần thiết.</div>}
      </> : <>
        {!canEditNursing && <p className="clinical-help-text session-lock-note">{nurseEditLockReason}</p>}
        <div className="clinical-form-grid session-edit-grid">
          <label className="wide">Triệu chứng hiện tại<textarea disabled={!canEditNursing} rows="3" maxLength={1000} value={intakeDraft.symptoms || ''} onChange={(event) => updateIntake('symptoms', event.target.value)} placeholder="Người bệnh mô tả triệu chứng..." /></label>
          <label>Cân nặng<input disabled={!canEditNursing} maxLength={200} value={intakeDraft.weight || ''} onChange={(event) => updateIntake('weight', event.target.value)} placeholder="kg" /></label>
          <label>Chiều cao<input disabled={!canEditNursing} maxLength={200} value={intakeDraft.height || ''} onChange={(event) => updateIntake('height', event.target.value)} placeholder="cm" /></label>
          <label className="wide">Dị ứng<textarea disabled={!canEditNursing} rows="2" maxLength={1000} value={intakeDraft.allergy || ''} onChange={(event) => updateIntake('allergy', event.target.value)} placeholder="Ghi dị ứng đã biết hoặc chưa ghi nhận..." /></label>
          <label className="wide">Thuốc đang sử dụng<textarea disabled={!canEditNursing} rows="2" maxLength={1000} value={intakeDraft.medication || ''} onChange={(event) => updateIntake('medication', event.target.value)} placeholder="Tên thuốc, liều dùng nếu có..." /></label>
        </div>
        {dirtyDrafts.intake && <div className="local-draft-status">Bản nháp được tự động lưu trên thiết bị này.</div>}
        <div className="session-editor-footer"><span className="clinical-editor-meta">Điều dưỡng: {staff.name}</span><button type="button" className="clinical-primary-btn" disabled={!canEditNursing || saveIntakeMutation.isPending} onClick={() => saveIntake(true)}><Check size={15} /> Lưu và xác nhận</button></div>
        {intakeError && <div className="auth-error session-feedback-error">{intakeError}</div>}
        {intakeMessage && <div className="clinical-saved-note"><CheckCircle2 size={16} /> {intakeMessage}</div>}
      </>}
    </section>}

    {activeTab === 'vitals' && <section className="clinical-panel session-record-panel">
      <SectionHeading icon={HeartPulse} eyebrow="CHỈ SỐ SỨC KHỎE" title="Đo sinh hiệu" description="Cân nặng và chiều cao có thể được điền từ phiếu tự khai; điều dưỡng đối chiếu và cập nhật theo số đo thực tế." action={<span className={`clinical-status ${vital ? 'complete' : 'waiting'}`}>{vital ? 'Đã có dữ liệu' : 'Chưa đo'}</span>} />
      {isDoctor ? (vital ? <div className="session-vitals-summary-grid">
        <InfoItem label="Huyết áp" value={`${vital.systolic}/${vital.diastolic} mmHg`} />
        <InfoItem label="Nhịp tim" value={`${vital.pulse} lần/phút`} />
        <InfoItem label="Nhiệt độ" value={`${vital.temperature} °C`} />
        <InfoItem label="SpO₂" value={`${vital.spo2} %`} />
        <InfoItem label="Cân nặng" value={`${vital.weight} kg`} />
        <InfoItem label="Chiều cao" value={`${vital.height} cm`} />
        <InfoItem label="BMI" value={vital.bmi} />
        <InfoItem label="Điều dưỡng thực hiện" value={vital.staffName} />
        <InfoItem label="Ghi chú điều dưỡng" value={vital.note || 'Chưa ghi chú'} />
      </div> : <div className="clinical-empty session-empty-note">Phiên khám này chưa có bản ghi sinh hiệu.</div>) : <>
        {!canEditNursing && <p className="clinical-help-text session-lock-note">{nurseEditLockReason}</p>}
        <div className="clinical-vitals-form session-vitals-form">
          <label>Huyết áp tâm thu (mmHg)<input disabled={!canEditNursing} type="number" value={vitalsDraft.systolic || ''} onChange={(event) => updateVitals('systolic', event.target.value)} /></label>
          <label>Huyết áp tâm trương (mmHg)<input disabled={!canEditNursing} type="number" value={vitalsDraft.diastolic || ''} onChange={(event) => updateVitals('diastolic', event.target.value)} /></label>
          <label>Nhịp tim (lần/phút)<input disabled={!canEditNursing} type="number" value={vitalsDraft.pulse || ''} onChange={(event) => updateVitals('pulse', event.target.value)} /></label>
          <label>SpO₂ (%)<input disabled={!canEditNursing} type="number" value={vitalsDraft.spo2 || ''} onChange={(event) => updateVitals('spo2', event.target.value)} /></label>
          <label>Cân nặng (kg)<input disabled={!canEditNursing} type="number" step="0.1" value={vitalsDraft.weight || ''} onChange={(event) => updateVitals('weight', event.target.value)} /></label>
          <label>Chiều cao (cm)<input disabled={!canEditNursing} type="number" step="0.1" value={vitalsDraft.height || ''} onChange={(event) => updateVitals('height', event.target.value)} /></label>
          <label>Nhiệt độ (°C)<input disabled={!canEditNursing} type="number" step="0.1" value={vitalsDraft.temperature || ''} onChange={(event) => updateVitals('temperature', event.target.value)} /></label>
          <label>BMI (tự tính)<input value={vitalsDraft.bmi || ''} readOnly /></label>
          <label className="wide">Ghi chú điều dưỡng<textarea disabled={!canEditNursing} rows="3" maxLength={1000} value={vitalsDraft.note || ''} onChange={(event) => updateVitals('note', event.target.value)} placeholder="Ghi nhận bối cảnh hoặc quan sát khi đo sinh hiệu..." /></label>
        </div>
        {dirtyDrafts.vitals && <div className="local-draft-status">Bản nháp được tự động lưu trên thiết bị này.</div>}
        <div className="session-editor-footer"><span className="clinical-editor-meta">Người thực hiện: {staff.name}</span><button type="button" className="clinical-primary-btn" disabled={!canEditNursing || !intake?.confirmed || saveVitalsMutation.isPending} onClick={saveVitals}><Save size={15} /> {saveVitalsMutation.isPending ? 'Đang lưu...' : 'Lưu sinh hiệu'}</button></div>
        {vitalsError && <div className="auth-error session-feedback-error">{vitalsError}</div>}
        {vitalsMessage && <div className="clinical-saved-note"><CheckCircle2 size={16} /> {vitalsMessage}</div>}
      </>}
    </section>}

    {activeTab === 'conclusion' && isDoctor && <section className="clinical-panel session-record-panel session-conclusion-panel">
      <SectionHeading icon={Stethoscope} eyebrow="KẾT THÚC PHIÊN KHÁM" title="Lập kết luận khám" description="Ghi nhận kết quả và hướng dẫn sau khi khám." action={<span className={`clinical-status ${session.status === 2 ? 'complete' : 'progress'}`}>{session.status === 2 ? 'Đã hoàn tất' : 'Đang xử lý'}</span>} />
      {!vital && session.status !== 2 && <div className="clinical-intake-warning"><AlertCircle size={16} /><span>Cần có bản ghi sinh hiệu của điều dưỡng trước khi kết thúc phiên khám. Có thể lưu kết luận nháp trong lúc chờ bổ sung.</span></div>}
      {session.status === 2 && <div className="clinical-saved-note"><CheckCircle2 size={16} /><span>{canEditConclusion
        ? `Có thể chỉnh sửa kết luận trong ngày lập${conclusionCreatedDate ? ` (${conclusionCreatedDate})` : ''}. Phiên khám vẫn giữ trạng thái hoàn tất.`
        : `Đã quá ngày lập kết luận${conclusionCreatedDate ? ` (${conclusionCreatedDate})` : ''}; hồ sơ chỉ còn xem.`}</span></div>}
      <div className="clinical-form-grid conclusion-form session-conclusion-form">
        <label className="wide">Kết quả khám<textarea rows="3" maxLength={1000} disabled={!canEditConclusion} value={conclusionDraft.exam || ''} onChange={(event) => updateConclusion('exam', event.target.value)} placeholder="Ghi nhận kết quả khám..." /></label>
        <label className="wide">Chẩn đoán<textarea rows="2" maxLength={1000} disabled={!canEditConclusion} value={conclusionDraft.diagnosis || ''} onChange={(event) => updateConclusion('diagnosis', event.target.value)} placeholder="Nhập kết luận minh họa..." /></label>
        <label className="wide">Hướng điều trị (không bắt buộc)<textarea rows="3" maxLength={1000} disabled={!canEditConclusion} value={conclusionDraft.treatment || ''} onChange={(event) => updateConclusion('treatment', event.target.value)} placeholder="Ghi hướng điều trị minh họa..." /></label>
        <label className="wide">Lời dặn (không bắt buộc)<textarea rows="3" maxLength={1000} disabled={!canEditConclusion} value={conclusionDraft.advice || ''} onChange={(event) => updateConclusion('advice', event.target.value)} placeholder="Tái khám, theo dõi và hướng dẫn người bệnh..." /></label>
      </div>
      {dirtyDrafts.conclusion && <div className="local-draft-status">Bản nháp được tự động lưu trên thiết bị này.</div>}
      {session.status !== 2 ? <div className="session-editor-footer"><span className="clinical-editor-meta">Bác sĩ phụ trách: {staff.name}</span><button type="button" className="clinical-primary-btn" onClick={() => saveConclusion(true)} disabled={!vital || !intake?.confirmed || saveConclusionMutation.isPending}><CheckCircle2 size={16} /> Lưu và kết thúc phiên khám</button></div> : canEditConclusion && <div className="session-editor-footer"><span className="clinical-editor-meta">Bác sĩ phụ trách: {staff.name}</span><button type="button" className="clinical-primary-btn" disabled={saveConclusionMutation.isPending} onClick={() => saveConclusion(false)}><Save size={15} /> {saveConclusionMutation.isPending ? 'Đang lưu...' : 'Lưu thay đổi'}</button></div>}
      {conclusionError && <div className="auth-error session-feedback-error">{conclusionError}</div>}
      {conclusionMessage && <div className="clinical-saved-note"><CheckCircle2 size={16} /> {conclusionMessage}</div>}
    </section>}

    {activeTab === 'conclusion' && !isDoctor && <div className="clinical-panel session-not-found"><AlertCircle size={22}/><h2>Không có quyền truy cập</h2><p>Mục kết luận khám chỉ dành cho bác sĩ phụ trách.</p></div>}

    <div className="clinical-human-note"><Activity size={16} /><span>Dữ liệu phiếu tự khai, sinh hiệu và kết quả khám được lưu trong hồ sơ này; chỉ hiển thị thông tin của người bệnh đang mở.</span></div>
  </div>;
}
