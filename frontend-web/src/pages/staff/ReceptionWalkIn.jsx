import { useEffect, useState } from 'react';
import { useLocation, useNavigate, useOutletContext, useSearchParams } from 'react-router-dom';
import { ArrowLeft, CheckCircle2, ClipboardPlus, Search, UserPlus } from 'lucide-react';
import { hospitalApi } from '../../api/client';
import { hospitalQueryKeys, useStaffDoctorsQuery, useStaffMutation, useStaffPatientsQuery } from '../../api/queries';
import { useToast } from '../../components/ToastProvider';
import { clearLocalDraft, readLocalDraft, writeLocalDraft } from '../../utils/localDrafts';

const emptyPatient = { name: '', dob: '', gender: '', phone: '', cccd: '', address: '' };

export default function ReceptionWalkIn() {
  const { staff } = useOutletContext();
  const location = useLocation();
  const navigate = useNavigate();
  const notify = useToast();
  const draftKey = `staff:${staff.accountId}:reception:walk-in`;
  const savedDraft = readLocalDraft(draftKey);
  const [searchParams] = useSearchParams();
  const [mode, setMode] = useState(savedDraft?.mode || 'existing');
  const [patientQuery, setPatientQuery] = useState(location.state?.patientName || searchParams.get('q') || savedDraft?.patientQuery || '');
  const [submittedPatientQuery, setSubmittedPatientQuery] = useState('');
  const [selectedPatientId, setSelectedPatientId] = useState(location.state?.patientId || savedDraft?.selectedPatientId || '');
  const [newPatient, setNewPatient] = useState(savedDraft?.newPatient || emptyPatient);
  const [department, setDepartment] = useState(savedDraft?.department || '');
  const [doctorId, setDoctorId] = useState(savedDraft?.doctorId || '');
  const [error, setError] = useState('');
  const [created, setCreated] = useState(null);
  const { data: patients = [], isFetching: patientsLoading, error: patientsError, refetch: refetchPatients } = useStaffPatientsQuery(submittedPatientQuery);
  const { data: doctors = [], isPending: doctorsLoading, error: doctorsError } = useStaffDoctorsQuery();
  const createSessionMutation = useStaffMutation(hospitalApi.createWalkIn, [
    hospitalQueryKeys.staffSessions,
    hospitalQueryKeys.staffReceptionSummary,
    hospitalQueryKeys.staffPatients(),
  ]);

  useEffect(() => writeLocalDraft(draftKey, { mode, patientQuery, selectedPatientId, newPatient, department, doctorId }), [department, doctorId, draftKey, mode, newPatient, patientQuery, selectedPatientId]);

  const departments = [...new Set(doctors.map((doctor) => doctor.department))];
  const selectedDepartment = departments.includes(department) ? department : departments[0] || '';
  const doctorsForDepartment = doctors.filter((doctor) => doctor.department === selectedDepartment);
  const selectedDoctorId = doctorsForDepartment.some((doctor) => doctor.id === doctorId)
    ? doctorId
    : doctorsForDepartment[0]?.id || '';
  const matchingPatients = submittedPatientQuery ? patients : [];
  const selectedPatient = patients.find((patient) => patient.id === selectedPatientId);

  function searchPatients() {
    const searchTerm = patientQuery.trim();
    setSelectedPatientId('');
    setError('');
    if (!searchTerm) {
      setSubmittedPatientQuery('');
      return;
    }
    if (searchTerm === submittedPatientQuery) {
      refetchPatients();
      return;
    }
    setSubmittedPatientQuery(searchTerm);
  }

  function updatePatient(field, value) {
    setNewPatient((previous) => ({ ...previous, [field]: value }));
    setError('');
  }

  function changeDepartment(value) {
    setDepartment(value);
    const firstDoctor = doctors.find((doctor) => doctor.department === value);
    setDoctorId(firstDoctor?.id || '');
  }

  async function createSession(event) {
    event.preventDefault();
    setError('');

    let patient = selectedPatient;
    if (mode === 'existing' && !patient) {
      setError('Vui lòng tìm và chọn một hồ sơ bệnh nhân có sẵn.');
      return;
    }

    if (mode === 'new') {
      if (!newPatient.name.trim() || !newPatient.dob || !newPatient.gender || !newPatient.phone.trim() || !newPatient.cccd.trim() || !newPatient.address.trim()) {
        setError('Vui lòng nhập đầy đủ các thông tin có dấu *.');
        return;
      }
      if (!/^\d{12}$/.test(newPatient.cccd.trim())) {
        setError('Số CCCD phải gồm đúng 12 chữ số.');
        return;
      }
      if (!/^\d{10}$/.test(newPatient.phone.trim())) {
        setError('Số điện thoại phải gồm đúng 10 chữ số.');
        return;
      }
    }

    try {
      const payload = {
        doctorId: selectedDoctorId,
        ...(mode === 'existing' ? { patientId: patient.id } : {
          patient: {
            HoTen: newPatient.name.trim(),
            NgaySinh: newPatient.dob,
            GioiTinh: { Nam: 0, Nữ: 1, Khác: 2 }[newPatient.gender],
            SoDienThoai: newPatient.phone.trim(),
            CCCD: newPatient.cccd.trim(),
            DiaChi: newPatient.address.trim(),
          },
        }),
      };
      const result = await createSessionMutation.mutateAsync(payload);
      clearLocalDraft(draftKey);
      setCreated(result);
      notify('Đã tạo phiên khám trực tiếp.');
    } catch (mutationError) {
      setError(mutationError.message || 'Không thể tạo phiên khám. Vui lòng kiểm tra thông tin và thử lại.');
      notify(mutationError.message || 'Không thể tạo phiên khám. Bản nháp vẫn được giữ trên thiết bị.', 'error');
    }
  }

  function resetForm() {
    setCreated(null);
    setMode('existing');
    setSelectedPatientId('');
    setPatientQuery('');
    setNewPatient(emptyPatient);
    setError('');
  }

  if (created) {
    return <div className="clinical-page">
      <div className="clinical-page-heading"><div><span className="clinical-eyebrow">TẠO PHIÊN KHÁM THÀNH CÔNG</span><h1>Đã tạo phiên khám</h1><p>Thông tin phiên khám đã được ghi nhận và đưa vào danh sách chờ điều dưỡng tiếp nhận.</p></div></div>
      <section className="clinical-panel reception-created-card">
        <span className="reception-created-icon"><CheckCircle2 size={30} /></span>
        <h2>{created.patientName}</h2>
        <p>Phiên khám đã được tạo · Tiếp nhận trực tiếp</p>
        <p>Số thứ tự tạm thời (không lưu vào hồ sơ): <b>{created.queueTicket}</b></p>
        <div className="clinical-detail-pairs reception-created-details">
          <div><small>Bác sĩ phụ trách</small><b>{created.doctor}</b></div>
          <div><small>Nhân viên tiếp nhận</small><b>{created.receptionist}</b></div>
          <div><small>Trạng thái phiên khám</small><b>Chờ khám</b></div>
        </div>
        {mode === 'new' && <div className="reception-source-note"><UserPlus size={16}/><span>Hồ sơ người bệnh được tạo chưa kèm tài khoản; người bệnh có thể đăng ký bằng CCCD sau này để liên kết.</span></div>}
        <div className="clinical-human-note"><ClipboardPlus size={16} /><span>Quầy tiếp tân chỉ tạo Phiên khám. Phiếu tự khai và sinh hiệu sẽ được điều dưỡng thực hiện trong hồ sơ riêng của người bệnh.</span></div>
        <div className="reception-created-actions">
          <button className="clinical-outline-btn" onClick={resetForm}>Tạo phiên khám khác</button>
          <button className="clinical-primary-btn" onClick={() => navigate('/staff/reception')}>Về bàn tiếp nhận</button>
        </div>
      </section>
    </div>;
  }

  return <div className="clinical-page">
    <div className="clinical-page-heading">
      <div><span className="clinical-eyebrow">KHÁM TRỰC TIẾP / WALK-IN</span><h1>Tạo phiên khám trực tiếp</h1><p>Ghi nhận người bệnh, bác sĩ phụ trách và tạo một phiên khám mới cho lượt đến trực tiếp.</p></div>
      <button className="clinical-outline-btn" onClick={() => navigate('/staff/reception')}><ArrowLeft size={15} /> Quay lại</button>
    </div>

    <form className="clinical-panel reception-walkin-form" onSubmit={createSession}>
      <div className="clinical-panel-head"><div><h3>Thông tin người bệnh</h3><p>Tìm hồ sơ đã tồn tại hoặc tạo hồ sơ mới tại quầy.</p></div></div>
      <div className="reception-mode-tabs">
        <button type="button" className={mode === 'existing' ? 'active' : ''} onClick={() => { setMode('existing'); setError(''); }}><Search size={16} /> Người bệnh đã có hồ sơ</button>
        <button type="button" className={mode === 'new' ? 'active' : ''} onClick={() => { setMode('new'); setError(''); }}><UserPlus size={16} /> Người bệnh mới</button>
      </div>
      {mode === 'existing' ? <div className="reception-existing-panel">
        <div className="reception-patient-search">
          <div className="clinical-search-field"><Search size={16} /><input value={patientQuery} onChange={(event) => { setPatientQuery(event.target.value); setSubmittedPatientQuery(''); setSelectedPatientId(''); setError(''); }} onKeyDown={(event) => { if (event.key === 'Enter') { event.preventDefault(); searchPatients(); } }} placeholder="Tìm theo họ tên, số điện thoại hoặc CCCD..." /></div>
          <button type="button" className="clinical-primary-btn" onClick={searchPatients} disabled={!patientQuery.trim() || patientsLoading}><Search size={15} /> Tìm kiếm</button>
        </div>
        <div className="reception-patient-results">
          {!submittedPatientQuery ? <div className="clinical-empty">Nhập họ tên, số điện thoại hoặc CCCD rồi nhấn “Tìm kiếm”.</div> : patientsLoading ? <div className="clinical-empty">Đang tìm hồ sơ người bệnh...</div> : patientsError ? <div className="clinical-empty">Không thể tìm hồ sơ: {patientsError.message}</div> : matchingPatients.map((patient) => <button type="button" key={patient.id} className={`reception-patient-option ${selectedPatientId === patient.id ? 'selected' : ''}`} onClick={() => setSelectedPatientId(patient.id)}>
            <span className="clinical-patient-avatar">{patient.name.split(' ').slice(-2).map((part) => part[0]).join('')}</span>
            <span><b>{patient.name}</b><small>{patient.phone || 'Chưa có SĐT'} · CCCD {patient.cccd}</small></span>
            <i>{selectedPatientId === patient.id ? 'Đã chọn' : 'Chọn'}</i>
          </button>)}
          {submittedPatientQuery && !patientsLoading && !patientsError && !matchingPatients.length && <div className="clinical-empty">Không tìm thấy hồ sơ. Chuyển sang mục “Người bệnh mới” để tạo hồ sơ.</div>}
        </div>
        {selectedPatient && <div className="reception-selected-note"><CheckCircle2 size={16} /> Đã chọn {selectedPatient.name}</div>}
      </div> : <div className="clinical-form-grid reception-new-patient-grid">
        <label><span>Họ và tên <b className="patient-register-required-mark">*</b></span><input maxLength={20} required value={newPatient.name} onChange={(event) => updatePatient('name', event.target.value)} placeholder="Nhập họ tên người bệnh" /></label>
        <label><span>Ngày sinh <b className="patient-register-required-mark">*</b></span><input type="date" required value={newPatient.dob} onChange={(event) => updatePatient('dob', event.target.value)} /></label>
        <label><span>Giới tính <b className="patient-register-required-mark">*</b></span><select required value={newPatient.gender} onChange={(event) => updatePatient('gender', event.target.value)}><option value="" disabled>Chọn giới tính</option><option>Nam</option><option>Nữ</option><option>Khác</option></select></label>
        <label><span>Số điện thoại <b className="patient-register-required-mark">*</b></span><input inputMode="tel" maxLength={10} required value={newPatient.phone} onChange={(event) => updatePatient('phone', event.target.value.replace(/\D/g, '').slice(0, 10))} placeholder="10 chữ số" /></label>
        <label><span>Số CCCD <b className="patient-register-required-mark">*</b></span><input inputMode="numeric" maxLength={12} required value={newPatient.cccd} onChange={(event) => updatePatient('cccd', event.target.value.replace(/\D/g, '').slice(0, 12))} placeholder="12 chữ số" /></label>
        <label className="wide"><span>Địa chỉ <b className="patient-register-required-mark">*</b></span><input maxLength={50} required value={newPatient.address} onChange={(event) => updatePatient('address', event.target.value)} placeholder="Địa chỉ hiện tại" /></label>
      </div>}

      <div className="reception-form-divider" />
      <div className="clinical-panel-head"><div><h3>Thông tin phiên khám</h3><p>Chọn chuyên khoa và bác sĩ phụ trách phiên khám trực tiếp.</p></div></div>
      <div className="clinical-form-grid reception-visit-grid">
        <label><span>Chuyên khoa <b className="patient-register-required-mark">*</b></span><select required value={selectedDepartment} onChange={(event) => changeDepartment(event.target.value)} disabled={!departments.length}>{departments.length ? departments.map((item) => <option key={item}>{item}</option>) : <option value="">Không có bác sĩ đang trong ca</option>}</select></label>
        <label><span>Bác sĩ phụ trách <b className="patient-register-required-mark">*</b></span><select required value={selectedDoctorId} onChange={(event) => setDoctorId(event.target.value)} disabled={!doctorsForDepartment.length}>{doctorsForDepartment.length ? doctorsForDepartment.map((doctor) => <option key={doctor.id} value={doctor.id}>{doctor.name} · {doctor.degree}</option>) : <option value="">Không có bác sĩ trong ca này</option>}</select></label>
      </div>
      {!doctorsLoading && !doctorsError && !doctors.length && <div className="clinical-empty">Hiện không có bác sĩ nào đang trong ca làm việc. Vui lòng tạo phiên khám trong giờ trực của bác sĩ.</div>}
      <div className="local-draft-status">Thông tin đang được tự động lưu trên thiết bị này cho tài khoản của bạn.</div>
      <div className="reception-source-note"><ClipboardPlus size={16} /><span>Thao tác này chỉ tạo một bản ghi Phiên khám với bệnh nhân, bác sĩ và nhân viên tiếp tân phụ trách. Không tạo phiếu tự khai hoặc sinh hiệu tại quầy.</span></div>
      {(error || doctorsError) && <div className="auth-error reception-form-error">{error || doctorsError?.message}</div>}
      {doctorsLoading && <div className="clinical-empty">Đang tải danh sách bác sĩ...</div>}
      <div className="clinical-editor-actions"><span className="clinical-editor-meta">Người tiếp nhận: {staff.name}</span><button type="submit" className="clinical-primary-btn" disabled={createSessionMutation.isPending || !selectedDoctorId}><ClipboardPlus size={16} /> {createSessionMutation.isPending ? 'Đang tạo...' : 'Tạo phiên khám'}</button></div>
    </form>
  </div>;
}
