import { createContext, useCallback, useContext, useEffect, useState } from 'react';
import { AlertCircle, CheckCircle2, Info, X } from 'lucide-react';

const ToastContext = createContext(null);
const icons = { success: CheckCircle2, error: AlertCircle, info: Info };

export function ToastProvider({ children }) {
  const [toast, setToast] = useState(null);
  const notify = useCallback((message, type = 'success') => {
    setToast({ id: Date.now(), message, type });
  }, []);

  useEffect(() => {
    if (!toast) return undefined;
    const timeout = window.setTimeout(() => setToast(null), 4200);
    return () => window.clearTimeout(timeout);
  }, [toast]);

  const Icon = toast ? icons[toast.type] || icons.info : null;
  return <ToastContext.Provider value={notify}>
    {children}
    {toast && <div className={`bhs-toast ${toast.type}`} role={toast.type === 'error' ? 'alert' : 'status'} aria-live="polite" key={toast.id}>
      <Icon size={19} aria-hidden="true" />
      <span>{toast.message}</span>
      <button type="button" onClick={() => setToast(null)} aria-label="Đóng thông báo"><X size={16} /></button>
    </div>}
  </ToastContext.Provider>;
}

export function useToast() {
  const notify = useContext(ToastContext);
  if (!notify) throw new Error('useToast phải nằm trong <ToastProvider>');
  return notify;
}