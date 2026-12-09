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
import { Ionicons } from '@expo/vector-icons';
import ScreenHeader from '../components/ScreenHeader';

const emptyPasswords = { currentPassword: '', newPassword: '', confirmPassword: '' };

export default function ChangePasswordScreen({ onBack, onSavePassword, onNotify }) {
  const [passwords, setPasswords] = useState(emptyPasswords);
  const [visible, setVisible] = useState({ current: false, next: false, confirm: false });
  const [editing, setEditing] = useState(false);
  const [saving, setSaving] = useState(false);

  function update(field, value) {
    setPasswords((current) => ({ ...current, [field]: value }));
  }

  async function submit() {
    if (!passwords.currentPassword || !passwords.newPassword || !passwords.confirmPassword) {
      onNotify('Vui lòng nhập đầy đủ các trường mật khẩu.', 'error');
      return;
    }
    if (passwords.newPassword.length < 8 || passwords.newPassword.length > 20) {
      onNotify('Mật khẩu mới cần có từ 8 đến 20 ký tự.', 'error');
      return;
    }
    if (passwords.newPassword !== passwords.confirmPassword) {
      onNotify('Mật khẩu xác nhận không khớp.', 'error');
      return;
    }

    setSaving(true);
    try {
      await onSavePassword(passwords);
      setPasswords(emptyPasswords);
      setEditing(false);
      onNotify('Đổi mật khẩu thành công.');
    } catch (error) {
      onNotify(error.message || 'Không thể đổi mật khẩu.', 'error');
    } finally {
      setSaving(false);
    }
  }

  const fields = [
    ['currentPassword', 'Mật khẩu hiện tại', 'current', 128],
    ['newPassword', 'Mật khẩu mới', 'next', 20],
    ['confirmPassword', 'Xác nhận mật khẩu mới', 'confirm', 20],
  ];

  function cancelEdit() {
    setPasswords(emptyPasswords);
    setEditing(false);
  }

  return (
    <KeyboardAvoidingView style={s.screen} behavior={Platform.OS === 'ios' ? 'padding' : undefined}>
      <ScrollView contentContainerStyle={s.content} keyboardShouldPersistTaps="handled">
        <TouchableOpacity style={s.back} onPress={onBack}>
          <Ionicons name="arrow-back" size={17} color="#287FA9" />
          <Text style={s.backText}>Hồ sơ cá nhân</Text>
        </TouchableOpacity>
        <ScreenHeader title="Đổi mật khẩu" subtitle="Nhập mật khẩu hiện tại để xác nhận thay đổi." />
        <View style={s.card}>
          {editing ? <>
            {fields.map(([key, label, visibilityKey, maxLength]) => (
              <View key={key}>
                <Text style={s.label}>{label}</Text>
                <View style={s.passwordInput}>
                  <TextInput
                    style={s.input}
                    value={passwords[key]}
                    onChangeText={(value) => update(key, value)}
                    secureTextEntry={!visible[visibilityKey]}
                    autoCapitalize="none"
                    autoCorrect={false}
                    maxLength={maxLength}
                    editable={!saving}
                  />
                  <TouchableOpacity onPress={() => setVisible((current) => ({ ...current, [visibilityKey]: !current[visibilityKey] }))} disabled={saving} accessibilityLabel={`Hiện hoặc ẩn ${label.toLowerCase()}`}>
                    <Ionicons name={visible[visibilityKey] ? 'eye-off-outline' : 'eye-outline'} size={18} color="#7F9AAA" />
                  </TouchableOpacity>
                </View>
              </View>
            ))}
            <Text style={s.note}>Mật khẩu mới cần có từ 8 đến 20 ký tự.</Text>
            <View style={s.actions}>
              <TouchableOpacity style={s.cancelButton} onPress={cancelEdit} disabled={saving}><Text style={s.cancelText}>Hủy</Text></TouchableOpacity>
              <TouchableOpacity style={[s.button, s.actionButton, saving && s.disabled]} onPress={submit} disabled={saving}>
                {saving ? <ActivityIndicator color="#fff" /> : <Text style={s.buttonText}>Lưu mật khẩu mới</Text>}
              </TouchableOpacity>
            </View>
          </> : <>
            <View style={s.securitySummary}>
              <View style={s.securityIcon}><Ionicons name="key-outline" size={22} color="#287FA9" /></View>
              <Text style={s.summaryTitle}>Bảo mật tài khoản</Text>
              <Text style={s.summaryText}>Mật khẩu hiện tại sẽ được giữ nguyên cho đến khi bạn chủ động chỉnh sửa và lưu mật khẩu mới.</Text>
            </View>
            <TouchableOpacity style={s.button} onPress={() => setEditing(true)}>
              <Text style={s.buttonText}>Chỉnh sửa mật khẩu</Text>
            </TouchableOpacity>
          </>}
        </View>
      </ScrollView>
    </KeyboardAvoidingView>
  );
}

const s = StyleSheet.create({
  screen: { flex: 1, backgroundColor: '#F4F8FB' },
  content: { flexGrow: 1, padding: 18, paddingBottom: 35 },
  back: { flexDirection: 'row', alignItems: 'center', gap: 6, alignSelf: 'flex-start', marginBottom: 14 },
  backText: { color: '#287FA9', fontSize: 10, fontWeight: '800' },
  card: { padding: 16, borderWidth: 1, borderColor: '#E5EDF2', borderRadius: 12, backgroundColor: '#fff' },
  label: { fontSize: 11, fontWeight: '800', color: '#527287', marginBottom: 6, marginTop: 11 },
  passwordInput: { minHeight: 44, flexDirection: 'row', alignItems: 'center', gap: 8, paddingHorizontal: 10, borderWidth: 1, borderColor: '#DDE8EE', borderRadius: 8, backgroundColor: '#FBFDFE' },
  input: { flex: 1, minWidth: 0, color: '#34566D', fontSize: 13, paddingVertical: 9 },
  note: { color: '#8198A5', fontSize: 10, marginTop: 10 },
  button: { minHeight: 45, alignItems: 'center', justifyContent: 'center', marginTop: 17, borderRadius: 9, backgroundColor: '#2485A9' },
  actions: { flexDirection: 'row', gap: 9, marginTop: 17 },
  cancelButton: { flex: 1, minHeight: 45, alignItems: 'center', justifyContent: 'center', borderRadius: 9, borderWidth: 1, borderColor: '#D9E5EB', backgroundColor: '#F7FAFC' },
  cancelText: { color: '#547184', fontSize: 12, fontWeight: '800' },
  actionButton: { flex: 1, marginTop: 0 },
  securitySummary: { alignItems: 'center', paddingHorizontal: 8, paddingVertical: 8 },
  securityIcon: { width: 52, height: 52, alignItems: 'center', justifyContent: 'center', borderRadius: 16, backgroundColor: '#EAF4F9' },
  summaryTitle: { color: '#34566D', fontSize: 14, fontWeight: '800', marginTop: 12 },
  summaryText: { color: '#8198A5', fontSize: 11, lineHeight: 17, textAlign: 'center', marginTop: 6 },
  disabled: { opacity: 0.65 },
  buttonText: { color: '#fff', fontSize: 13, fontWeight: '800' },
});