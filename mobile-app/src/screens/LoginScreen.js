import React, { useState } from 'react';
import {
  ActivityIndicator,
  KeyboardAvoidingView,
  Platform,
  StyleSheet,
  TouchableOpacity,
  View,
} from 'react-native';
import Text from '../components/ReadableText';
import TextInput from '../components/ReadableTextInput';
import { Ionicons, MaterialCommunityIcons } from '@expo/vector-icons';

export default function LoginScreen({ onLogin, onRegister }) {
  const [username, setUsername] = useState('');
  const [password, setPassword] = useState('');
  const [showPassword, setShowPassword] = useState(false);
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState('');

  const submit = async () => {
    if (!username.trim() || !password) {
      setError('Vui lòng nhập tên đăng nhập và mật khẩu.');
      return;
    }
    setBusy(true);
    setError('');
    try {
      await onLogin({ username, password });
    } catch (requestError) {
      setError(requestError?.message || 'Không thể đăng nhập. Vui lòng thử lại.');
    } finally {
      setBusy(false);
    }
  };

  return (
    <KeyboardAvoidingView
      style={styles.screen}
      behavior={Platform.OS === 'ios' ? 'padding' : undefined}
    >
      <View style={styles.card}>
        <View style={styles.logo}>
          <MaterialCommunityIcons name="hospital-box-outline" size={31} color="#fff" />
        </View>
        <Text style={styles.brand}>BHS</Text>
        <Text style={styles.kicker}>CỔNG SỨC KHỎE ĐIỆN TỬ</Text>
        <Text style={styles.title}>Đăng nhập người bệnh</Text>
        <Text style={styles.subtitle}>Đăng nhập bằng tài khoản của bạn hoặc tạo tài khoản để liên kết hồ sơ người bệnh.</Text>

        <Text style={styles.label}>TÊN ĐĂNG NHẬP</Text>
        <View style={styles.inputWrap}>
          <Ionicons name="person-outline" size={18} color="#7F9AAA" />
          <TextInput
            value={username}
            onChangeText={setUsername}
            style={styles.input}
            placeholder="Ví dụ: bn_an"
            placeholderTextColor="#A3B4BE"
            autoCapitalize="none"
            autoCorrect={false}
            autoComplete="username"
            editable={!busy}
            returnKeyType="next"
          />
        </View>

        <Text style={styles.label}>MẬT KHẨU</Text>
        <View style={styles.inputWrap}>
          <Ionicons name="lock-closed-outline" size={18} color="#7F9AAA" />
          <TextInput
            value={password}
            onChangeText={setPassword}
            style={styles.input}
            placeholder="Nhập mật khẩu"
            placeholderTextColor="#A3B4BE"
            secureTextEntry={!showPassword}
            autoComplete="password"
            editable={!busy}
            onSubmitEditing={submit}
            returnKeyType="done"
          />
          <TouchableOpacity onPress={() => setShowPassword((value) => !value)} disabled={busy}>
            <Ionicons name={showPassword ? 'eye-off-outline' : 'eye-outline'} size={19} color="#7F9AAA" />
          </TouchableOpacity>
        </View>

        {error ? <Text accessibilityRole="alert" style={styles.error}>{error}</Text> : null}

        <TouchableOpacity style={[styles.button, busy && styles.buttonDisabled]} onPress={submit} disabled={busy}>
          {busy ? <ActivityIndicator color="#fff" /> : <Text style={styles.buttonText}>Đăng nhập</Text>}
        </TouchableOpacity>

        <View style={styles.privacy}>
          <Ionicons name="shield-checkmark-outline" size={16} color="#228F7D" />
          <Text style={styles.privacyText}>Thông tin hồ sơ được tải từ tài khoản đã xác thực.</Text>
        </View>
        <TouchableOpacity style={styles.registerLink} onPress={onRegister} disabled={busy}>
          <Text style={styles.registerText}>Chưa có tài khoản? <Text style={styles.registerTextStrong}>Đăng ký người bệnh</Text></Text>
        </TouchableOpacity>
      </View>
      <Text style={styles.footer}>BHS · Better Health Solution</Text>
    </KeyboardAvoidingView>
  );
}

const styles = StyleSheet.create({
  screen: { flex: 1, backgroundColor: '#F1F6F9', alignItems: 'center', justifyContent: 'center', padding: 22 },
  card: { width: '100%', maxWidth: 430, backgroundColor: '#fff', borderRadius: 20, padding: 24, borderWidth: 1, borderColor: '#E4EDF2' },
  logo: { width: 58, height: 58, borderRadius: 17, backgroundColor: '#1882B1', alignItems: 'center', justifyContent: 'center', alignSelf: 'center', marginBottom: 10 },
  brand: { textAlign: 'center', fontSize: 25, fontWeight: '900', color: '#185575' },
  kicker: { textAlign: 'center', fontSize: 8, letterSpacing: 1.4, color: '#87A1B0', marginTop: 3, marginBottom: 25 },
  title: { fontSize: 19, fontWeight: '900', color: '#294F67' },
  subtitle: { fontSize: 11, color: '#8298A6', lineHeight: 17, marginTop: 6, marginBottom: 22 },
  label: { fontSize: 9, fontWeight: '900', letterSpacing: .8, color: '#66879A', marginBottom: 7, marginTop: 13 },
  inputWrap: { minHeight: 48, borderWidth: 1, borderColor: '#DDE8EE', borderRadius: 10, paddingHorizontal: 12, flexDirection: 'row', alignItems: 'center', gap: 9, backgroundColor: '#FBFDFE' },
  input: { flex: 1, minWidth: 0, fontSize: 13, color: '#34576D', paddingVertical: 10 },
  button: { height: 48, borderRadius: 10, backgroundColor: '#1681B0', alignItems: 'center', justifyContent: 'center', marginTop: 22 },
  buttonDisabled: { opacity: .65 },
  buttonText: { color: '#fff', fontWeight: '900', fontSize: 13 },
  error: { color: '#B84D4D', backgroundColor: '#FFF1F0', padding: 10, borderRadius: 8, marginTop: 13, fontSize: 11, lineHeight: 16 },
  privacy: { flexDirection: 'row', justifyContent: 'center', alignItems: 'center', gap: 7, marginTop: 18 },
  privacyText: { color: '#779292', fontSize: 9 },
  registerLink: { alignItems: 'center', marginTop: 15, paddingVertical: 5 },
  registerText: { color: '#779292', fontSize: 10 },
  registerTextStrong: { color: '#1681B0', fontWeight: '900' },
  footer: { color: '#94A8B4', fontSize: 9, marginTop: 18 },
});
