import { useEffect, useState } from 'react';
import { useNavigate, useParams } from 'react-router-dom';
import { AlertCircle, ArrowLeft, CheckCircle2, Save } from 'lucide-react';
import PageHeader from '../../components/PageHeader';
import { useAuth } from '../../AuthContext.jsx';
import { useToast } from '../../components/ToastProvider';
import { usePatientIntakeQuery, useSavePatientIntakeMutation } from '../../api/queries';
import { clearLocalDraft, readLocalDraft, writeLocalDraft } from '../../utils/localDrafts';

const emptyIntake = {
  symptoms: '',
  weight: '',
  height: '',
  allergy: '',
  medication: '',
};

export default function PortalIntake() {
  const { sessionId } = useParams();
  const navigate = useNavigate();
  const { user } = useAuth();
  const notify = useToast();
  const draftKey = `patient:${user?.MaTaiKhoan || user?.benhnhan?.MaBenhNhan}:intake:${sessionId}`;
  const { data, isPending, isError, error } = usePatientIntakeQuery(sessionId);
  const saveIntake = useSavePatientIntakeMutation(sessionId);
  const [draft, setDraft] = useState(emptyIntake);
  const [message, setMessage] = useState('');
  const [draftReady, setDraftReady] = useState(false);
  const [draftDirty, setDraftDirty] = useState(false);

  useEffect(() => {
    if (isPending && !isError) return;
    const savedDraft = readLocalDraft(draftKey);
    const item = data?.item || {};
    setDraft(savedDraft || Object.fromEntries(
      Object.keys(emptyIntake).map((field) => [field, item[field] ?? '']),
    ));
    setDraftDirty(Boolean(savedDraft));
    setDraftReady(true);
    setMessage('');
  }, [data?.item, draftKey, isError, isPending]);

  useEffect(() => {
    if (!draftReady || !draftDirty) return undefined;
    const timeout = window.setTimeout(() => writeLocalDraft(draftKey, draft), 200);
    return () => window.clearTimeout(timeout);
  }, [draft, draftDirty, draftKey, draftReady]);

  function update(field, value) {
    setDraft((current) => ({ ...current, [field]: value }));
    setDraftDirty(true);
    setMessage('');
  }

  async function submit(event) {
    event.preventDefault();
    try {
      await saveIntake.mutateAsync({
        TrieuChung: draft.symptoms,
        CanNang: draft.weight,
        ChieuCao: draft.height,
        DiUng: draft.allergy,
        ThuocDangSuDung: draft.medication,
      });
      clearLocalDraft(draftKey);
      setDraftDirty(false);
      setMessage('Phiếu tự khai đã được lưu và chuyển đến hồ sơ khám của bạn.');
      notify('Đã lưu phiếu tự khai.');
    } catch (saveError) {
      setMessage(saveError.message || 'Không thể lưu phiếu tự khai. Vui lòng thử lại.');
      notify(saveError.message || 'Không thể lưu phiếu tự khai. Bản nháp vẫn được lưu trên thiết bị.', 'error');
    }
  }

  return <div className="umc-info-page umc-intake-page">
    <PageHeader
      eyebrow="CHUẨN BỊ TRƯỚC KHI KHÁM"
      title="Phiếu tự khai"
      description="Nhân viên y tế sẽ rà soát thông tin khi bạn đến bệnh viện."
      action={<button className="button button-secondary" onClick={() => navigate('/portal/appointments')}><ArrowLeft size={15}/> Lịch hẹn</button>}
    />
    {isPending && !draftReady ? <div className="portal-panel clinical-empty">Đang tải phiếu tự khai...</div>
      : isError && [401, 403, 404].includes(error?.status) ? <div className="portal-panel clinical-intake-warning"><AlertCircle size={17}/><span>{error?.message || 'Phiếu không còn chỉnh sửa được. Bạn có thể liên hệ quầy tiếp nhận để cập nhật.'}</span></div>
        : <form className="portal-panel umc-intake-form" onSubmit={submit}>
          {isError && <div className="clinical-intake-warning"><AlertCircle size={17}/><span>Không kết nối được máy chủ. Nội dung bạn nhập sẽ được giữ trên thiết bị và có thể gửi lại khi kết nối được khôi phục. {error?.message}</span></div>}
          {draftDirty && <div className="local-draft-status">Bản nháp đang được lưu tự động trên thiết bị này.</div>}
          <label className="umc-field-label">Triệu chứng hiện tại
            <textarea className="umc-reason-input" rows={3} maxLength={1000} value={draft.symptoms} onChange={(event) => update('symptoms', event.target.value)} placeholder="Mô tả triệu chứng hoặc lý do bạn muốn khám..." />
          </label>
          <div className="umc-intake-measurements">
            <label className="umc-field-label">Cân nặng (kg)
              <input className="umc-reason-input" maxLength={200} value={draft.weight} onChange={(event) => update('weight', event.target.value)} placeholder="Nếu biết" />
            </label>
            <label className="umc-field-label">Chiều cao (cm)
              <input className="umc-reason-input" maxLength={200} value={draft.height} onChange={(event) => update('height', event.target.value)} placeholder="Nếu biết" />
            </label>
          </div>
          <label className="umc-field-label">Dị ứng
            <textarea className="umc-reason-input" rows={2} maxLength={1000} value={draft.allergy} onChange={(event) => update('allergy', event.target.value)} placeholder="Thông tin dị ứng đã biết hoặc để trống nếu chưa rõ" />
          </label>
          <label className="umc-field-label">Thuốc đang sử dụng
            <textarea className="umc-reason-input" rows={2} maxLength={1000} value={draft.medication} onChange={(event) => update('medication', event.target.value)} placeholder="Tên thuốc và liều dùng (nếu có)" />
          </label>
          {message && <div className={saveIntake.isError ? 'auth-error' : 'clinical-saved-note'}>{saveIntake.isError ? <AlertCircle size={16}/> : <CheckCircle2 size={16}/>} {message}</div>}
          <div className="umc-intake-actions"><span>Phiếu sẽ không chỉnh sửa được sau khi quầy tiếp nhận check-in.</span><button className="button button-primary" type="submit" disabled={saveIntake.isPending}><Save size={15}/>{saveIntake.isPending ? 'Đang lưu...' : 'Lưu phiếu tự khai'}</button></div>
        </form>}
  </div>;
}