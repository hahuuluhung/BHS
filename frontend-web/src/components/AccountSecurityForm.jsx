import { useState } from 'react';
import { useChangePasswordMutation } from '../api/queries';
import { useToast } from './ToastProvider';

const EMPTY_PASSWORDS = {
  currentPassword: '',
  newPassword: '',
  confirmPassword: '',
};

export default function AccountSecurityForm() {
  const [passwords, setPasswords] = useState(EMPTY_PASSWORDS);
  const changePassword = useChangePasswordMutation();
  const notify = useToast();

  function updateField(event) {
    setPasswords((current) => ({ ...current, [event.target.name]: event.target.value }));
  }

  async function submit(event) {
    event.preventDefault();
    try {
      await changePassword.mutateAsync(passwords);
      setPasswords(EMPTY_PASSWORDS);
      notify('Đổi mật khẩu thành công.');
    } catch (error) {
      notify(error.message || 'Không thể đổi mật khẩu. Vui lòng thử lại.', 'error');
    }
  }

  return <section className="account-settings-panel">
    <form className="account-settings-form" onSubmit={submit}>
      <label>Mật khẩu hiện tại
        <input name="currentPassword" type="password" autoComplete="current-password" value={passwords.currentPassword} onChange={updateField} required maxLength={128} />
      </label>
      <label>Mật khẩu mới
        <input name="newPassword" type="password" autoComplete="new-password" value={passwords.newPassword} onChange={updateField} required minLength={8} maxLength={20} />
      </label>
      <label>Xác nhận mật khẩu mới
        <input name="confirmPassword" type="password" autoComplete="new-password" value={passwords.confirmPassword} onChange={updateField} required minLength={8} maxLength={20} />
      </label>
      <div className="account-settings-actions">
        <small>Mật khẩu mới cần có từ 8 đến 20 ký tự.</small>
        <button className="button button-primary" type="submit" disabled={changePassword.isPending}>
          {changePassword.isPending ? 'Đang cập nhật...' : 'Cập nhật mật khẩu'}
        </button>
      </div>
    </form>
  </section>;
}