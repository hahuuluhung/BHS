import React, { useEffect, useState } from 'react';
import { View, ScrollView, TouchableOpacity, StyleSheet, Alert, ActivityIndicator } from 'react-native';
import Text from '../components/ReadableText';
import TextInput from '../components/ReadableTextInput';
import { Ionicons } from '@expo/vector-icons';
import ScreenHeader from '../components/ScreenHeader';

const emptyForm = {
  HoTen: '', NgaySinh: '', GioiTinh: '0', CCCD: '', SoDienThoai: '', Email: '', DiaChi: '',
};

function profileFormFromPatient(patient) {
  const rawBirthDate = patient?.NgaySinh || patient?.dob || '';
  const birthDate = /^\d{2}\/\d{2}\/\d{4}$/.test(rawBirthDate)
    ? rawBirthDate.split('/').reverse().join('-')
    : rawBirthDate;
  return {
    HoTen: patient?.HoTen || patient?.name || '',
    NgaySinh: birthDate,
    GioiTinh: String(patient?.GioiTinh ?? (patient?.gender === 'Nữ' ? 1 : 0)),
    CCCD: patient?.CCCD || '',
    SoDienThoai: patient?.SoDienThoai || patient?.phone || '',
    Email: patient?.Email || patient?.email || '',
    DiaChi: patient?.DiaChi || '',
  };
}

function formatBirthDate(value) {
  if (!value) return 'Chưa cập nhật';
  if (/^\d{4}-\d{2}-\d{2}$/.test(value)) {
    return new Date(`${value}T00:00:00`).toLocaleDateString('vi-VN');
  }
  return value;
}

export default function ProfileScreen({ patient, onSaveProfile, onOpenChangePassword, onNotify, onLogout }) {
  const [form, setForm] = useState(emptyForm);
  const [editing, setEditing] = useState(false);
  const [savingProfile, setSavingProfile] = useState(false);

  useEffect(() => {
    setForm(profileFormFromPatient(patient));
    setEditing(false);
  }, [patient?.HoTen, patient?.NgaySinh, patient?.GioiTinh, patient?.CCCD, patient?.SoDienThoai, patient?.Email, patient?.DiaChi, patient?.name, patient?.dob, patient?.gender, patient?.phone, patient?.email]);

  function updateProfileField(name, value) {
    setForm((current) => ({ ...current, [name]: value }));
  }

  function cancelProfileEdit() {
    setForm(profileFormFromPatient(patient));
    setEditing(false);
  }

  async function saveProfile() {
    if (![form.HoTen, form.NgaySinh, form.CCCD, form.Email, form.DiaChi].every((value) => value.trim())) {
      onNotify('Vui lòng nhập đầy đủ họ tên, ngày sinh, CCCD, email và địa chỉ.', 'error');
      return;
    }
    if (!/^\d{12}$/.test(form.CCCD)) {
      onNotify('Số CCCD phải gồm đúng 12 chữ số.', 'error');
      return;
    }
    if (form.SoDienThoai && !/^\d{1,10}$/.test(form.SoDienThoai)) {
      onNotify('Số điện thoại chỉ được gồm tối đa 10 chữ số.', 'error');
      return;
    }
    setSavingProfile(true);
    try {
      await onSaveProfile({ ...form, GioiTinh: Number(form.GioiTinh) });
      setEditing(false);
      onNotify('Đã cập nhật thông tin cá nhân.');
    } catch (error) {
      onNotify(error.message || 'Không thể cập nhật hồ sơ.', 'error');
    } finally {
      setSavingProfile(false);
    }
  }

  const profileRows = [
    ['Họ và tên', form.HoTen],
    ['Ngày sinh', formatBirthDate(form.NgaySinh)],
    ['Giới tính', form.GioiTinh === '0' ? 'Nam' : form.GioiTinh === '1' ? 'Nữ' : 'Khác'],
    ['CCCD', form.CCCD],
    ['Số điện thoại', form.SoDienThoai || 'Chưa cập nhật'],
    ['Email', form.Email],
    ['Địa chỉ', form.DiaChi],
  ];

  return (
    <ScrollView contentContainerStyle={s.content}>
      <ScreenHeader title="Cá nhân" subtitle="Thông tin cá nhân và tài khoản" />
      <View style={s.profile}>
        <View style={s.avatar}><Text style={s.avatarText}>{form.HoTen?.slice(0, 1) || 'BN'}</Text></View>
        <Text style={s.name}>{form.HoTen || 'Bệnh nhân'}</Text>
        <View style={s.member}>
          <Ionicons name="shield-checkmark" size={13} color="#1D9B85" />
          <Text style={s.memberText}>Hồ sơ tải từ tài khoản đã xác thực</Text>
        </View>
      </View>

      <View style={s.sectionHeading}><Text style={s.section}>THÔNG TIN CÁ NHÂN</Text><Text style={s.helper}>{editing ? 'Email và địa chỉ bắt buộc · Số điện thoại có thể để trống' : 'Thông tin hồ sơ đang ở chế độ chỉ xem.'}</Text></View>
      <View style={s.infoCard}>
        {editing ? <>
          <Text style={s.label}>Họ và tên *</Text>
          <TextInput style={s.input} value={form.HoTen} onChangeText={(value) => updateProfileField('HoTen', value)} maxLength={20} editable={!savingProfile} />
          <Text style={s.label}>Ngày sinh * (YYYY-MM-DD)</Text>
          <TextInput style={s.input} value={form.NgaySinh} onChangeText={(value) => updateProfileField('NgaySinh', value)} placeholder="1990-01-31" maxLength={10} editable={!savingProfile} />
          <Text style={s.label}>Giới tính *</Text>
          <View style={s.genderRow}>
            {[['0', 'Nam'], ['1', 'Nữ'], ['2', 'Khác']].map(([value, label]) => <TouchableOpacity key={value} style={[s.genderOption, form.GioiTinh === value && s.genderSelected]} onPress={() => updateProfileField('GioiTinh', value)} disabled={savingProfile}><Text style={[s.genderText, form.GioiTinh === value && s.genderTextSelected]}>{label}</Text></TouchableOpacity>)}
          </View>
          <Text style={s.label}>CCCD *</Text>
          <TextInput style={s.input} value={form.CCCD} onChangeText={(value) => updateProfileField('CCCD', value.replace(/\D/g, ''))} keyboardType="number-pad" maxLength={12} editable={!savingProfile} />
          <Text style={s.label}>Số điện thoại</Text>
          <TextInput style={s.input} value={form.SoDienThoai} onChangeText={(value) => updateProfileField('SoDienThoai', value.replace(/\D/g, ''))} keyboardType="phone-pad" maxLength={10} editable={!savingProfile} />
          <Text style={s.label}>Email *</Text>
          <TextInput style={s.input} value={form.Email} onChangeText={(value) => updateProfileField('Email', value)} keyboardType="email-address" autoCapitalize="none" maxLength={50} editable={!savingProfile} />
          <Text style={s.label}>Địa chỉ *</Text>
          <TextInput style={s.input} value={form.DiaChi} onChangeText={(value) => updateProfileField('DiaChi', value)} maxLength={50} editable={!savingProfile} />
          <View style={s.formActions}>
            <TouchableOpacity style={s.secondaryButton} onPress={cancelProfileEdit} disabled={savingProfile}><Text style={s.secondaryButtonText}>Hủy</Text></TouchableOpacity>
            <TouchableOpacity style={[s.primaryButton, s.actionButton, savingProfile && s.disabledButton]} onPress={saveProfile} disabled={savingProfile}>
              {savingProfile ? <ActivityIndicator color="#fff" /> : <Text style={s.primaryButtonText}>Lưu thay đổi</Text>}
            </TouchableOpacity>
          </View>
        </> : <>
          <View style={s.profileFields}>
            {profileRows.map(([label, value]) => <View style={s.profileField} key={label}>
              <Text style={s.viewLabel}>{label}</Text>
              <Text style={s.viewValue}>{value || 'Chưa cập nhật'}</Text>
            </View>)}
          </View>
          <TouchableOpacity style={s.primaryButton} onPress={() => setEditing(true)}>
            <Text style={s.primaryButtonText}>Chỉnh sửa thông tin</Text>
          </TouchableOpacity>
        </>}
      </View>

      <TouchableOpacity style={s.securityLink} onPress={onOpenChangePassword}>
        <View style={s.securityIcon}><Ionicons name="key-outline" size={18} color="#287DA5" /></View>
        <View style={s.securityCopy}>
          <Text style={s.securityTitle}>Đổi mật khẩu</Text>
          <Text style={s.securitySubtitle}>Cập nhật mật khẩu đăng nhập của bạn</Text>
        </View>
        <Ionicons name="chevron-forward" size={17} color="#8098A5" />
      </TouchableOpacity>

      <TouchableOpacity
        style={s.logout}
        onPress={() => Alert.alert('Đăng xuất', 'Bạn có chắc muốn đăng xuất?', [
          { text: 'Hủy', style: 'cancel' },
          { text: 'Đăng xuất', style: 'destructive', onPress: onLogout },
        ])}
      >
        <Ionicons name="log-out-outline" size={17} color="#C16F6B" />
        <Text style={s.logoutText}>Đăng xuất</Text>
      </TouchableOpacity>
      <Text style={s.version}>BHS · Better Health Solution</Text>
    </ScrollView>
  );
}

const s = StyleSheet.create({
  content: { padding: 18, paddingBottom: 35 },
  profile: { alignItems: 'center', backgroundColor: '#fff', borderWidth: 1, borderColor: '#E9EFF3', borderRadius: 14, padding: 20, marginBottom: 21 },
  avatar: { width: 66, height: 66, borderRadius: 22, backgroundColor: '#E4F2F9', alignItems: 'center', justifyContent: 'center', marginBottom: 10 },
  avatarText: { fontSize: 20, fontWeight: '800', color: '#2A7DAA' },
  name: { fontSize: 16, fontWeight: '800', color: '#2E4F65' },
  member: { flexDirection: 'row', alignItems: 'center', gap: 5, backgroundColor: '#EAF7F2', paddingHorizontal: 9, paddingVertical: 5, borderRadius: 20, marginTop: 10 },
  memberText: { fontSize: 10, fontWeight: '700', color: '#229579' },
  sectionHeading: { marginBottom: 8 },
  section: { fontSize: 11, fontWeight: '800', color: '#718a99', letterSpacing: 1, marginBottom: 4, marginLeft: 2 },
  helper: { fontSize: 10, color: '#8198a5', marginBottom: 8 },
  infoCard: { backgroundColor: '#fff', borderWidth: 1, borderColor: '#E9EFF3', borderRadius: 12, padding: 14, marginBottom: 19 },
  label: { fontSize: 12, fontWeight: '700', color: '#527287', marginBottom: 6, marginTop: 10 },
  input: { minHeight: 42, borderWidth: 1, borderColor: '#dce7ec', borderRadius: 8, paddingHorizontal: 11, color: '#34566d', backgroundColor: '#fbfdfe', fontSize: 14 },
  profileFields: { marginTop: -4 },
  profileField: { paddingVertical: 8, borderBottomWidth: 1, borderBottomColor: '#EDF2F5' },
  viewLabel: { color: '#8198A5', fontSize: 10, marginBottom: 3 },
  viewValue: { color: '#34566D', fontSize: 13, fontWeight: '700' },
  genderRow: { flexDirection: 'row', gap: 8 },
  genderOption: { flex: 1, alignItems: 'center', paddingVertical: 10, borderWidth: 1, borderColor: '#dce7ec', borderRadius: 8, backgroundColor: '#fff' },
  genderSelected: { borderColor: '#56a8c9', backgroundColor: '#eaf6fb' },
  genderText: { fontSize: 12, color: '#527287', fontWeight: '700' },
  genderTextSelected: { color: '#177fa6' },
  primaryButton: { alignItems: 'center', justifyContent: 'center', minHeight: 45, marginTop: 17, borderRadius: 9, backgroundColor: '#2485a9' },
  primaryButtonText: { fontSize: 13, fontWeight: '800', color: '#fff' },
  formActions: { flexDirection: 'row', gap: 9, marginTop: 17 },
  secondaryButton: { flex: 1, alignItems: 'center', justifyContent: 'center', minHeight: 45, borderRadius: 9, borderWidth: 1, borderColor: '#D9E5EB', backgroundColor: '#F7FAFC' },
  secondaryButtonText: { color: '#547184', fontSize: 12, fontWeight: '800' },
  actionButton: { flex: 1, marginTop: 0 },
  securityLink: { flexDirection: 'row', alignItems: 'center', gap: 10, padding: 13, marginBottom: 18, borderWidth: 1, borderColor: '#E5EDF2', borderRadius: 11, backgroundColor: '#fff' },
  securityIcon: { width: 36, height: 36, borderRadius: 10, alignItems: 'center', justifyContent: 'center', backgroundColor: '#EAF4F9' },
  securityCopy: { flex: 1 },
  securityTitle: { fontSize: 12, fontWeight: '800', color: '#34566D' },
  securitySubtitle: { fontSize: 9, color: '#8198A5', marginTop: 3 },
  disabledButton: { opacity: 0.65 },
  logout: { flexDirection: 'row', alignItems: 'center', justifyContent: 'center', gap: 8, borderWidth: 1, borderColor: '#F1DEDD', backgroundColor: '#FFF9F8', padding: 12, borderRadius: 10 },
  logoutText: { fontSize: 10, fontWeight: '700', color: '#C16F6B' },
  version: { textAlign: 'center', fontSize: 8, color: '#AAB6BE', marginTop: 15 },
});
