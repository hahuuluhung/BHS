import React, { useState } from 'react';
import {
  ActivityIndicator,
  KeyboardAvoidingView,
  Platform,
  ScrollView,
  StyleSheet,
  TouchableOpacity,
  View,
} from 'react-native';
import Text from '../components/ReadableText';
import TextInput from '../components/ReadableTextInput';
import { Ionicons, MaterialCommunityIcons } from '@expo/vector-icons';

const emptyForm = {
  username: '',
  password: '',
  confirmPassword: '',
  name: '',
  dob: '',
  gender: '0',
  cccd: '',
  phone: '',
  email: '',
  address: '',
};

export default function RegistrationScreen({ onRegister, onBack }) {
  const [form, setForm] = useState(emptyForm);
  const [showPassword, setShowPassword] = useState(false);
  const [showConfirmPassword, setShowConfirmPassword] = useState(false);
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState('');

  function update(field, value) {
    setForm((current) => ({ ...current, [field]: value }));
    setError('');
  }

  async function submit() {
    if (![form.username, form.password, form.name, form.dob, form.cccd, form.email, form.address].every((value) => value.trim())) {
      setError('Vui lòng nhập đầy đủ tên đăng nhập, mật khẩu và thông tin bắt buộc.');
      return;
    }
    if (form.username.trim().length > 20) {
      setError('Tên đăng nhập tối đa 20 ký tự.');
      return;
    }
    if (form.password.length < 8 || form.password.length > 20) {
      setError('Mật khẩu phải có từ 8 đến 20 ký tự.');
      return;
    }
    if (form.password !== form.confirmPassword) {
      setError('Mật khẩu xác nhận không khớp.');
      return;
    }
    if (!/^\d{12}$/.test(form.cccd) || (form.phone && !/^\d{10}$/.test(form.phone))) {
      setError('CCCD phải gồm 12 chữ số; số điện thoại nếu nhập phải gồm 10 chữ số.');
      return;
    }
    if (!/^[^\s@]+@[^\s@]+\.[^\s@]+$/.test(form.email.trim())) {
      setError('Vui lòng nhập địa chỉ email hợp lệ.');
      return;
    }

    setBusy(true);
    setError('');
    try {
      await onRegister({
        username: form.username.trim(),
        password: form.password,
        patient: {
          HoTen: form.name.trim(),
          NgaySinh: form.dob,
          GioiTinh: Number(form.gender),
          CCCD: form.cccd,
          SoDienThoai: form.phone,
          Email: form.email.trim(),
          DiaChi: form.address.trim(),
        },
      });
    } catch (requestError) {
      setError(requestError?.message || 'Không thể đăng ký. Vui lòng kiểm tra kết nối và thử lại.');
    } finally {
      setBusy(false);
    }
  }

  return (
    <KeyboardAvoidingView style={s.screen} behavior={Platform.OS === 'ios' ? 'padding' : undefined}>
      <ScrollView contentContainerStyle={s.scroll} keyboardShouldPersistTaps="handled">
        <View style={s.card}>
          <TouchableOpacity style={s.back} onPress={onBack} disabled={busy}>
            <Ionicons name="arrow-back" size={17} color="#287FA9" />
            <Text style={s.backText}>Đăng nhập</Text>
          </TouchableOpacity>
          <View style={s.logo}><MaterialCommunityIcons name="hospital-box-outline" size={29} color="#fff" /></View>
          <Text style={s.brand}>BHS</Text>
          <Text style={s.kicker}>CỔNG NGƯỜI BỆNH</Text>
          <Text style={s.title}>Tạo tài khoản</Text>
          <Text style={s.subtitle}>Nhập CCCD để liên kết hồ sơ đã có hoặc tạo hồ sơ người bệnh mới.</Text>

          <Text style={s.label}>Tên đăng nhập *</Text>
          <TextInput style={s.input} value={form.username} onChangeText={(value) => update('username', value)} autoCapitalize="none" autoCorrect={false} maxLength={20} editable={!busy} placeholder="Tạo tên đăng nhập" />
          <View style={s.row}>
            <View style={s.half}>
              <Text style={s.label}>Mật khẩu *</Text>
              <View style={s.passwordInput}>
                <TextInput style={s.passwordText} value={form.password} onChangeText={(value) => update('password', value)} secureTextEntry={!showPassword} autoCapitalize="none" maxLength={20} editable={!busy} placeholder="8–20 ký tự" />
                <TouchableOpacity onPress={() => setShowPassword((value) => !value)} disabled={busy} accessibilityLabel="Hiện hoặc ẩn mật khẩu"><Ionicons name={showPassword ? 'eye-off-outline' : 'eye-outline'} size={18} color="#7F9AAA" /></TouchableOpacity>
              </View>
            </View>
            <View style={s.half}>
              <Text style={s.label}>Nhập lại *</Text>
              <View style={s.passwordInput}>
                <TextInput style={s.passwordText} value={form.confirmPassword} onChangeText={(value) => update('confirmPassword', value)} secureTextEntry={!showConfirmPassword} autoCapitalize="none" maxLength={20} editable={!busy} placeholder="Nhập lại mật khẩu" />
                <TouchableOpacity onPress={() => setShowConfirmPassword((value) => !value)} disabled={busy} accessibilityLabel="Hiện hoặc ẩn mật khẩu xác nhận"><Ionicons name={showConfirmPassword ? 'eye-off-outline' : 'eye-outline'} size={18} color="#7F9AAA" /></TouchableOpacity>
              </View>
            </View>
          </View>

          <Text style={s.label}>Họ và tên *</Text>
          <TextInput style={s.input} value={form.name} onChangeText={(value) => update('name', value)} maxLength={20} editable={!busy} placeholder="Nhập họ và tên" />
          <Text style={s.label}>Ngày sinh * (YYYY-MM-DD)</Text>
          <TextInput style={s.input} value={form.dob} onChangeText={(value) => update('dob', value)} maxLength={10} editable={!busy} placeholder="1990-01-31" />
          <Text style={s.label}>Giới tính</Text>
          <View style={s.genderRow}>
            {[['0', 'Nam'], ['1', 'Nữ'], ['2', 'Khác']].map(([value, label]) => (
              <TouchableOpacity key={value} style={[s.genderOption, form.gender === value && s.genderSelected]} onPress={() => update('gender', value)} disabled={busy}>
                <Text style={[s.genderText, form.gender === value && s.genderTextSelected]}>{label}</Text>
              </TouchableOpacity>
            ))}
          </View>
          <Text style={s.label}>CCCD *</Text>
          <TextInput style={s.input} value={form.cccd} onChangeText={(value) => update('cccd', value.replace(/\D/g, '').slice(0, 12))} keyboardType="number-pad" maxLength={12} editable={!busy} placeholder="12 chữ số" />
          <Text style={s.label}>Số điện thoại</Text>
          <TextInput style={s.input} value={form.phone} onChangeText={(value) => update('phone', value.replace(/\D/g, '').slice(0, 10))} keyboardType="phone-pad" maxLength={10} editable={!busy} placeholder="10 chữ số nếu có" />
          <Text style={s.label}>Email *</Text>
          <TextInput style={s.input} value={form.email} onChangeText={(value) => update('email', value)} keyboardType="email-address" autoCapitalize="none" maxLength={50} editable={!busy} placeholder="Nhập email" />
          <Text style={s.label}>Địa chỉ *</Text>
          <TextInput style={s.input} value={form.address} onChangeText={(value) => update('address', value)} maxLength={50} editable={!busy} placeholder="Địa chỉ hiện tại" />

          {error ? <Text accessibilityRole="alert" style={s.error}>{error}</Text> : null}
          <TouchableOpacity style={[s.button, busy && s.buttonDisabled]} onPress={submit} disabled={busy}>
            {busy ? <ActivityIndicator color="#fff" /> : <Text style={s.buttonText}>Đăng ký và tiếp tục</Text>}
          </TouchableOpacity>
          <Text style={s.requiredNote}>* Thông tin bắt buộc</Text>
        </View>
        <Text style={s.footer}>BHS · Better Health Solution</Text>
      </ScrollView>
    </KeyboardAvoidingView>
  );
}

const s = StyleSheet.create({
  screen: { flex: 1, backgroundColor: '#F1F6F9' },
  scroll: { flexGrow: 1, alignItems: 'center', justifyContent: 'center', padding: 18 },
  card: { width: '100%', maxWidth: 480, backgroundColor: '#fff', borderRadius: 18, padding: 20, borderWidth: 1, borderColor: '#E4EDF2' },
  back: { flexDirection: 'row', alignItems: 'center', gap: 6, alignSelf: 'flex-start', marginBottom: 8 },
  backText: { color: '#287FA9', fontSize: 12, fontWeight: '800' },
  logo: { width: 48, height: 48, borderRadius: 14, backgroundColor: '#1882B1', alignItems: 'center', justifyContent: 'center', alignSelf: 'center', marginBottom: 6 },
  brand: { textAlign: 'center', fontSize: 22, fontWeight: '900', color: '#185575' },
  kicker: { textAlign: 'center', fontSize: 8, letterSpacing: 1.2, color: '#87A1B0', marginTop: 2, marginBottom: 12 },
  title: { fontSize: 19, fontWeight: '900', color: '#294F67' },
  subtitle: { fontSize: 11, color: '#8298A6', lineHeight: 16, marginTop: 5, marginBottom: 8 },
  label: { fontSize: 10, fontWeight: '800', color: '#66879A', marginBottom: 5, marginTop: 10 },
  input: { minHeight: 42, borderWidth: 1, borderColor: '#DDE8EE', borderRadius: 9, paddingHorizontal: 10, color: '#34576D', backgroundColor: '#FBFDFE', fontSize: 13 },
  row: { flexDirection: 'row', gap: 8 },
  half: { flex: 1, minWidth: 0 },
  passwordInput: { minHeight: 42, borderWidth: 1, borderColor: '#DDE8EE', borderRadius: 9, paddingHorizontal: 9, flexDirection: 'row', alignItems: 'center', gap: 4, backgroundColor: '#FBFDFE' },
  passwordText: { flex: 1, minWidth: 0, color: '#34576D', fontSize: 12, paddingVertical: 8 },
  genderRow: { flexDirection: 'row', gap: 8 },
  genderOption: { flex: 1, alignItems: 'center', paddingVertical: 10, borderWidth: 1, borderColor: '#DDE8EE', borderRadius: 8, backgroundColor: '#fff' },
  genderSelected: { borderColor: '#56A8C9', backgroundColor: '#EAF6FB' },
  genderText: { fontSize: 11, color: '#527287', fontWeight: '700' },
  genderTextSelected: { color: '#177FA6' },
  error: { color: '#B84D4D', backgroundColor: '#FFF1F0', padding: 10, borderRadius: 8, marginTop: 12, fontSize: 11, lineHeight: 16 },
  button: { minHeight: 46, borderRadius: 9, backgroundColor: '#1681B0', alignItems: 'center', justifyContent: 'center', marginTop: 15 },
  buttonDisabled: { opacity: 0.65 },
  buttonText: { color: '#fff', fontWeight: '900', fontSize: 13 },
  requiredNote: { color: '#91A8B6', fontSize: 9, textAlign: 'right', marginTop: 8 },
  footer: { color: '#94A8B4', fontSize: 9, marginTop: 14 },
});