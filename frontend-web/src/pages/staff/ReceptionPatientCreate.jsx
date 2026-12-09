import { useEffect, useState } from 'react';
import { useNavigate, useOutletContext } from 'react-router-dom';
import { ArrowLeft, CheckCircle2, Save, UserPlus } from 'lucide-react';
import { hospitalApi } from '../../api/client';
import { hospitalQueryKeys, useStaffMutation } from '../../api/queries';
import { useToast } from '../../components/ToastProvider';
import { clearLocalDraft, readLocalDraft, writeLocalDraft } from '../../utils/localDrafts';

const emptyForm = {
  name: '',
  dob: '',
  gender: 'Nam',
  cccd: '',
  phone: '',
  email: '',
  address: '',
};

export default function ReceptionPatientCreate() {
  const { staff } = useOutletContext();
  const navigate = useNavigate();
  const notify = useToast();
  const draftKey = `staff:${staff.accountId}:reception:new-patient`;
  const [form, setForm] = useState(() => readLocalDraft(draftKey) || emptyForm);
  const [error, setError] = useState('');
  const [created, setCreated] = useState(null);
  const createPatient = useStaffMutation(hospitalApi.createStaffPatient, [
    hospitalQueryKeys.staffPatients(),
  ]);

  useEffect(() => writeLocalDraft(draftKey, form), [draftKey, form]);

  function update(field, value) {
    setForm(previous => ({ ...previous, [field]: value }));
    setError('');
  }

  async function submit(event) {
    event.preventDefault();
    setError('');
    if (!form.name.trim() || !form.dob || !form.cccd.trim()) {
      setError('Vui lòng nhập họ tên, ngày sinh và CCCD.');
      return;
    }
    if (!/^\d{12}$/.test(form.cccd.trim())) {
      setError('Số CCCD phải gồm đúng 12 chữ số.');
      return;
    }
    if (form.phone.trim() && !/^\d{10}$/.test(form.phone.trim())) {
      setError('Số điện thoại phải gồm đúng 10 chữ số nếu được cung cấp.');
      return;
    }
    try {
      const result = await createPatient.mutateAsync({
        patient: {
          HoTen: form.name.trim(),
          NgaySinh: form.dob,
          GioiTinh: { Nam: 0, Nữ: 1, Khác: 2 }[form.gender],
          CCCD: form.cccd.trim(),
          SoDienThoai: form.phone.trim(),
          Email: form.email.trim(),
          DiaChi: form.address.trim(),
        },
      });
      clearLocalDraft(draftKey);
      setCreated(result.patient);
      notify('Đã tạo hồ sơ bệnh nhân.');
    } catch (mutationError) {
      setError(mutationError.message || 'Không thể lưu hồ sơ bệnh nhân. Vui lòng thử lại.');
      notify(mutationError.message || 'Không thể lưu hồ sơ bệnh nhân. Bản nháp vẫn được giữ trên thiết bị.', 'error');
    }
  }

  if (created) {
    return <div className="clinical-page">
      <div className="clinical-page-heading"><div><span className="clinical-eyebrow">TẠO HỒ SƠ THÀNH CÔNG</span><h1>Đã lưu hồ sơ bệnh nhân</h1><p>Hồ sơ chưa gắn với tài khoản người bệnh.</p></div></div>
      <section className="clinical-panel reception-created-card">
        <span className="reception-created-icon"><CheckCircle2 size={30} /></span>
        <h2>{created.name}</h2>
        <p>{created.phone || 'Chưa cung cấp số điện thoại'}</p>
        <div className="clinical-detail-pairs reception-created-details">
          <div><small>Số CCCD</small><b>{created.cccd}</b></div>
          <div><small>Ngày sinh</small><b>{created.dob.split('-').reverse().join('/')}</b></div>
          <div><small>Người tạo hồ sơ</small><b>{staff.name}</b></div>
        </div>
      <div className="reception-source-note"><UserPlus size={16}/><span>Người bệnh có thể đăng ký tài khoản sau bằng CCCD này để liên kết với hồ sơ.</span></div>
        <div className="reception-created-actions">
          <button className="clinical-outline-btn" onClick={() => { setForm(emptyForm); setCreated(null); }}>Tạo hồ sơ khác</button>
          <button className="clinical-primary-btn" onClick={() => navigate('/staff/reception/walk-in', { state: { patientId: created.id, patientName: created.name } })}>Tạo phiên khám cho bệnh nhân</button>
          <button className="clinical-text-button" onClick={() => navigate('/staff/reception')}>Về bàn tiếp nhận</button>
        </div>
      </section>
    </div>;
  }

  return <div className="clinical-page">
    <div className="clinical-page-heading">
      <div><span className="clinical-eyebrow">TIẾP ĐÓN NGƯỜI BỆNH</span><h1>Tạo hồ sơ bệnh nhân</h1><p>Đăng ký thông tin định danh cho người bệnh mới trước khi tạo phiên khám.</p></div>
      <button className="clinical-outline-btn" onClick={() => navigate('/staff/reception')}><ArrowLeft size={15} /> Quay lại</button>
    </div>
    <form className="clinical-panel reception-walkin-form" onSubmit={submit}>
      <div className="clinical-panel-head"><div><h3>Thông tin định danh</h3><p>Các trường có dấu * là thông tin bắt buộc</p></div><span className="clinical-status info">Hồ sơ mới</span></div>
      <div className="clinical-form-grid reception-new-patient-grid">
        <label>Họ và tên *<input maxLength={20} value={form.name} onChange={event => update('name', event.target.value)} placeholder="Nhập họ tên người bệnh" /></label>
        <label>Ngày sinh *<input type="date" value={form.dob} onChange={event => update('dob', event.target.value)} /></label>
        <label>Giới tính<select value={form.gender} onChange={event => update('gender', event.target.value)}><option>Nam</option><option>Nữ</option><option>Khác</option></select></label>
        <label>Số CCCD *<input inputMode="numeric" maxLength={12} value={form.cccd} onChange={event => update('cccd', event.target.value.replace(/\D/g, '').slice(0, 12))} placeholder="12 chữ số" /></label>
        <label>Số điện thoại<input inputMode="tel" maxLength={10} value={form.phone} onChange={event => update('phone', event.target.value.replace(/\D/g, '').slice(0, 10))} placeholder="10 chữ số nếu có" /></label>
        <label>Email<input type="email" maxLength={50} value={form.email} onChange={event => update('email', event.target.value)} placeholder="Email (nếu có)" /></label>
        <label className="wide">Địa chỉ<input maxLength={50} value={form.address} onChange={event => update('address', event.target.value)} placeholder="Địa chỉ hiện tại" /></label>
      </div>
      <div className="local-draft-status">Thông tin đang được tự động lưu trên thiết bị này cho tài khoản của bạn.</div>
      <div className="reception-source-note"><UserPlus size={16} /><span>Hồ sơ được tạo chưa kèm tài khoản. Người bệnh có thể đăng ký sau bằng CCCD để liên kết; nếu đến khám trong ngày, tiếp tân tạo phiên khám riêng.</span></div>
      {error && <div className="auth-error reception-form-error">{error}</div>}
      <div className="clinical-editor-actions"><span className="clinical-editor-meta">Người tạo hồ sơ: {staff.name}</span><button type="submit" className="clinical-primary-btn" disabled={createPatient.isPending}><Save size={16} /> {createPatient.isPending ? 'Đang lưu...' : 'Lưu hồ sơ bệnh nhân'}</button></div>
    </form>
  </div>;
}
