import React, { useEffect, useState } from 'react';
import {
  ActivityIndicator,
  ScrollView,
  StyleSheet,
  TouchableOpacity,
  View,
} from 'react-native';
import Text from '../components/ReadableText';
import TextInput from '../components/ReadableTextInput';
import { Ionicons } from '@expo/vector-icons';
import { usePatientIntakeQuery, useSavePatientIntakeMutation } from '../api/queries';
import { clearDraft, readDraft, writeDraft } from '../storage/drafts';

const emptyIntake = {
  symptoms: '',
  weight: '',
  height: '',
  allergy: '',
  medication: '',
};

export default function IntakeScreen({ sessionId, patientId, onBack, onNotify }) {
  const draftKey = `patient:${patientId || 'current'}:intake:${sessionId}`;
  const { data, isPending, isError, error } = usePatientIntakeQuery(sessionId);
  const saveIntake = useSavePatientIntakeMutation(sessionId);
  const [draft, setDraft] = useState(emptyIntake);
  const [draftReady, setDraftReady] = useState(false);
  const [draftDirty, setDraftDirty] = useState(false);

  useEffect(() => {
    if (isPending && !isError) return undefined;
    let active = true;
    setDraftReady(false);
    readDraft(draftKey).then((savedDraft) => {
      if (!active) return;
      setDraft(savedDraft || { ...emptyIntake, ...(data?.item || {}) });
      setDraftDirty(Boolean(savedDraft));
      setDraftReady(true);
    });
    return () => { active = false; };
  }, [data?.item, draftKey, isError, isPending]);

  function update(field, value) {
    const updatedDraft = { ...draft, [field]: value };
    setDraft(updatedDraft);
    setDraftDirty(true);
    writeDraft(draftKey, updatedDraft);
  }

  async function submit() {
    try {
      await saveIntake.mutateAsync({
        TrieuChung: draft.symptoms,
        CanNang: draft.weight,
        ChieuCao: draft.height,
        DiUng: draft.allergy,
        ThuocDangSuDung: draft.medication,
      });
      await clearDraft(draftKey);
      setDraftDirty(false);
      onNotify?.('Đã lưu phiếu tự khai.');
    } catch (saveError) {
      onNotify?.(saveError?.message || 'Không thể lưu phiếu. Bản nháp vẫn được giữ trên thiết bị.', 'error');
    }
  }

  return <ScrollView contentContainerStyle={s.content} keyboardShouldPersistTaps="handled">
    <TouchableOpacity style={s.back} onPress={onBack}>
      <Ionicons name="arrow-back" size={17} color="#287FA9" />
      <Text style={s.backText}>Lịch hẹn</Text>
    </TouchableOpacity>
    <Text style={s.eyebrow}>CHUẨN BỊ TRƯỚC KHI KHÁM</Text>
    <Text style={s.title}>Phiếu tự khai</Text>
    <Text style={s.subtitle}>Nhân viên y tế sẽ rà soát thông tin khi bạn đến bệnh viện.</Text>
    <View style={s.notice}><Ionicons name="information-circle-outline" size={17} color="#9A7843"/><Text style={s.noticeText}>Thông tin này hỗ trợ nhân viên y tế chuẩn bị cho buổi khám; không thay thế tư vấn hoặc chẩn đoán y khoa.</Text></View>
    {!draftReady ? <View style={s.state}><ActivityIndicator color="#287FA9"/><Text style={s.stateText}>Đang tải phiếu tự khai...</Text></View>
      : isError && (error?.status === 401 || error?.status === 403 || error?.status === 404) ? <View style={s.state}><Ionicons name="alert-circle-outline" size={25} color="#B45B55"/><Text style={s.stateText}>{error?.message || 'Phiếu không còn chỉnh sửa được.'}</Text></View>
        : <View style={s.form}>
          {isError ? <View style={s.offlineNotice}><Ionicons name="cloud-offline-outline" size={16} color="#9A7843"/><Text style={s.offlineText}>Máy chủ chưa kết nối. Bản nháp sẽ được giữ trên thiết bị, hãy gửi lại khi kết nối được khôi phục.</Text></View> : null}
          {draftDirty ? <Text style={s.draftStatus}>Đang tự động lưu bản nháp trên thiết bị này.</Text> : null}
          <Text style={s.label}>Triệu chứng hiện tại</Text>
          <TextInput style={[s.input, s.multiline]} value={draft.symptoms} onChangeText={(value) => update('symptoms', value)} placeholder="Mô tả triệu chứng hoặc lý do bạn muốn khám..." multiline maxLength={1000} textAlignVertical="top" />
          <View style={s.row}>
            <View style={s.half}><Text style={s.label}>Cân nặng (kg)</Text><TextInput style={s.input} value={draft.weight} onChangeText={(value) => update('weight', value)} placeholder="Nếu biết" maxLength={200} keyboardType="decimal-pad" /></View>
            <View style={s.half}><Text style={s.label}>Chiều cao (cm)</Text><TextInput style={s.input} value={draft.height} onChangeText={(value) => update('height', value)} placeholder="Nếu biết" maxLength={200} keyboardType="decimal-pad" /></View>
          </View>
          <Text style={s.label}>Dị ứng</Text>
          <TextInput style={[s.input, s.multiline]} value={draft.allergy} onChangeText={(value) => update('allergy', value)} placeholder="Thông tin dị ứng đã biết hoặc để trống nếu chưa rõ" multiline maxLength={1000} textAlignVertical="top" />
          <Text style={s.label}>Thuốc đang sử dụng</Text>
          <TextInput style={[s.input, s.multiline]} value={draft.medication} onChangeText={(value) => update('medication', value)} placeholder="Tên thuốc và liều dùng (nếu có)" multiline maxLength={1000} textAlignVertical="top" />
          <Text style={s.lockNote}>Phiếu sẽ không chỉnh sửa được sau khi quầy tiếp nhận check-in.</Text>
          <TouchableOpacity style={[s.save, saveIntake.isPending && s.disabled]} onPress={submit} disabled={saveIntake.isPending}>
            {saveIntake.isPending ? <ActivityIndicator color="#fff"/> : <Ionicons name="save-outline" size={17} color="#fff"/>}
            <Text style={s.saveText}>{saveIntake.isPending ? 'Đang lưu...' : 'Lưu phiếu tự khai'}</Text>
          </TouchableOpacity>
        </View>}
  </ScrollView>;
}

const s = StyleSheet.create({
  content: { flexGrow: 1, padding: 18, paddingBottom: 35, backgroundColor: '#F4F8FB' },
  back: { flexDirection: 'row', alignItems: 'center', gap: 6, alignSelf: 'flex-start', marginBottom: 14 },
  backText: { color: '#287FA9', fontSize: 9, fontWeight: '800' },
  eyebrow: { color: '#72A4BE', fontSize: 7, fontWeight: '900', letterSpacing: 1 },
  title: { color: '#194F72', fontSize: 19, lineHeight: 25, fontWeight: '900', marginTop: 4 },
  subtitle: { color: '#8BA1AF', fontSize: 9, lineHeight: 14, marginTop: 4, marginBottom: 13 },
  notice: { flexDirection: 'row', alignItems: 'flex-start', gap: 7, backgroundColor: '#FFF8EC', borderRadius: 9, padding: 10, marginBottom: 14 },
  noticeText: { flex: 1, fontSize: 8, lineHeight: 13, color: '#947642' },
  offlineNotice: { flexDirection: 'row', alignItems: 'flex-start', gap: 7, backgroundColor: '#FFF8EC', borderRadius: 9, padding: 10, marginBottom: 10 },
  offlineText: { flex: 1, fontSize: 9, lineHeight: 14, color: '#947642' },
  draftStatus: { fontSize: 9, lineHeight: 14, color: '#357B68', marginBottom: 9 },
  form: { backgroundColor: '#fff', borderWidth: 1, borderColor: '#E5EDF2', borderRadius: 12, padding: 13 },
  label: { fontSize: 8, fontWeight: '900', color: '#6A8A9E', marginTop: 10, marginBottom: 6 },
  input: { minHeight: 39, borderWidth: 1, borderColor: '#DDE8EE', borderRadius: 8, paddingHorizontal: 10, paddingVertical: 8, fontSize: 9, color: '#34576D', backgroundColor: '#FBFDFE' },
  multiline: { minHeight: 70, textAlignVertical: 'top' },
  row: { flexDirection: 'row', gap: 9 },
  half: { flex: 1 },
  lockNote: { fontSize: 7, lineHeight: 12, color: '#8A9EAA', marginTop: 12 },
  save: { minHeight: 42, borderRadius: 9, backgroundColor: '#1781B2', flexDirection: 'row', alignItems: 'center', justifyContent: 'center', gap: 7, marginTop: 11 },
  disabled: { opacity: 0.6 },
  saveText: { color: '#fff', fontSize: 9, fontWeight: '900' },
  state: { minHeight: 160, backgroundColor: '#fff', borderRadius: 12, alignItems: 'center', justifyContent: 'center', gap: 10, padding: 18 },
  stateText: { fontSize: 9, lineHeight: 14, color: '#8096A3', textAlign: 'center' },
});