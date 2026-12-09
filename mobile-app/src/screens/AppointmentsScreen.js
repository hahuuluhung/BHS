import React from 'react';
import { View, ScrollView, TouchableOpacity, StyleSheet } from 'react-native';
import Text from '../components/ReadableText';
import { Ionicons } from '@expo/vector-icons';
import ScreenHeader from '../components/ScreenHeader';

export default function AppointmentsScreen({ items = [], onBook, onCancel, onIntake, isError, error, onRetry, isRefetching }) {
  const formatMoney = (amount) => amount == null
    ? 'Chưa cập nhật'
    : `${Number(amount).toLocaleString('vi-VN')} ₫`;

  return (
    <ScrollView contentContainerStyle={s.content} showsVerticalScrollIndicator={false}>
      <ScreenHeader title="Lịch sử đặt khám" subtitle="Theo dõi lịch hẹn, trạng thái tiếp nhận và lịch đã hủy" />
      <View style={s.banner}>
        <View style={{ flex: 1 }}>
          <Text style={s.bannerTitle}>Bạn cần đặt lịch khám?</Text>
          <Text style={s.bannerText}>Chọn ca làm việc, ngày và giờ khám còn phù hợp với lịch bệnh viện.</Text>
        </View>
        <TouchableOpacity style={s.add} onPress={onBook}>
          <Ionicons name="add" size={21} color="#fff" />
        </TouchableOpacity>
      </View>

      <Text style={s.heading}>Lịch hẹn của tôi</Text>
      {isError ? (
        <View style={s.empty}>
          <Ionicons name="cloud-offline-outline" size={27} color="#8CA9B9" />
          <Text style={s.emptyText}>{error?.message || 'Không tải được lịch sử đặt khám.'}</Text>
          <TouchableOpacity style={s.retryButton} onPress={onRetry} disabled={isRefetching}>
            <Text style={s.retryText}>{isRefetching ? 'Đang tải...' : 'Thử tải lại'}</Text>
          </TouchableOpacity>
        </View>
      ) : items.length === 0 ? (
        <View style={s.empty}>
          <Ionicons name="calendar-outline" size={27} color="#8CA9B9" />
          <Text style={s.emptyText}>Chưa có lịch hẹn trong hồ sơ này.</Text>
        </View>
      ) : items.map((item) => (
        <View style={[s.card, item.status === 'Đã hủy' && s.cancelledCard]} key={item.id}>
          <View style={[s.date, item.status === 'Đã hủy' && s.cancelledDate]}>
            <Text style={[s.day, item.status === 'Đã hủy' && s.cancelledDay]}>{item.date?.slice(0, 2) || '--'}</Text>
            <Text style={s.month}>{item.date?.slice(3, 5) || ''}</Text>
          </View>
          <View style={s.details}>
            <View style={s.row}>
              <Text style={s.department}>{item.department}</Text>
              <View style={[s.badge, { backgroundColor: item.status === 'Đã xác nhận' ? '#E8F7F1' : item.status === 'Đã hủy' ? '#FFF0EF' : '#EEF3F6' }]}>
                <Text style={[s.badgeText, { color: item.status === 'Đã xác nhận' ? '#209777' : item.status === 'Đã hủy' ? '#B45B55' : '#788B99' }]}>{item.status}</Text>
              </View>
            </View>
            <Text style={s.doctor}>{item.doctor}</Text>
            <Text style={s.time}>{item.scheduleDay ? `${item.scheduleDay} · ` : ''}{item.scheduleTime || item.time || 'Chưa xác định'}</Text>
            {item.servicePrice != null ? <Text style={s.dateNote}>Phí khám dự kiến: {formatMoney(item.servicePrice)}</Text> : null}
            {item.checkedInAt ? <Text style={s.dateNote}>Tiếp tân check-in: {item.checkedInAt}</Text> : null}
            <Text style={s.dateNote}>{item.dateLabel || 'Ngày tạo lịch'}: {item.date}</Text>
            {item.canEditIntake && <TouchableOpacity style={s.intakeButton} onPress={() => onIntake?.(item)} activeOpacity={0.8}>
              <Ionicons name="clipboard-outline" size={14} color="#287FA9" />
              <Text style={s.intakeButtonText}>Khai phiếu tự khai</Text>
            </TouchableOpacity>}
            {item.canCancel ? (
              <TouchableOpacity
                style={s.cancelButton}
                onPress={() => onCancel?.(item)}
                activeOpacity={0.8}
              >
                <Ionicons name="close-circle-outline" size={14} color="#B45B55" />
                <Text style={s.cancelButtonText}>Hủy lịch hẹn</Text>
              </TouchableOpacity>
            ) : item.cancelReason ? (
              <Text style={s.cancelReason}>{item.cancelReason}</Text>
            ) : null}
          </View>
        </View>
      ))}
    </ScrollView>
  );
}

const s = StyleSheet.create({
  content: { padding: 18, paddingBottom: 35 },
  banner: { backgroundColor: '#E8F4F8', borderRadius: 13, padding: 15, flexDirection: 'row', alignItems: 'center', justifyContent: 'space-between', marginBottom: 22 },
  bannerTitle: { fontSize: 14, fontWeight: '800', color: '#2D5B72' },
  bannerText: { fontSize: 11, lineHeight: 16, color: '#7B9AAA', marginTop: 5 },
  add: { width: 36, height: 36, borderRadius: 11, backgroundColor: '#1781B2', alignItems: 'center', justifyContent: 'center', marginLeft: 12 },
  heading: { fontSize: 15, fontWeight: '800', color: '#29495F', marginBottom: 11 },
  card: { backgroundColor: '#fff', borderRadius: 12, borderWidth: 1, borderColor: '#E9EFF3', padding: 12, marginBottom: 9, flexDirection: 'row', alignItems: 'center', gap: 11 },
  cancelledCard: { backgroundColor: '#FFF5F4', borderColor: '#E8B8B5', borderLeftWidth: 4, borderLeftColor: '#C94F4B' },
  date: { width: 49, height: 54, borderRadius: 9, backgroundColor: '#EAF5FA', justifyContent: 'center', alignItems: 'center' },
  cancelledDate: { backgroundColor: '#FBE2E0' },
  day: { fontSize: 22, fontWeight: '800', color: '#1A7BAC' },
  cancelledDay: { color: '#A93632' },
  month: { fontSize: 10, fontWeight: '800', color: '#7DA4B8' },
  details: { flex: 1, gap: 5 },
  row: { flexDirection: 'row', justifyContent: 'space-between', alignItems: 'center', gap: 4 },
  department: { fontSize: 12, fontWeight: '800', color: '#3A586D', flex: 1 },
  badge: { borderRadius: 20, paddingHorizontal: 7, paddingVertical: 4 },
  badgeText: { fontSize: 9, fontWeight: '800' },
  doctor: { fontSize: 10, color: '#859AA8' },
  time: { fontSize: 10, color: '#718894' },
  dateNote: { fontSize: 9, color: '#8799A4' },
  intakeButton: { alignSelf: 'flex-start', flexDirection: 'row', alignItems: 'center', gap: 5, borderWidth: 1, borderColor: '#CDE5EF', backgroundColor: '#F3FAFD', borderRadius: 8, paddingHorizontal: 10, paddingVertical: 7, marginTop: 5 },
  intakeButtonText: { fontSize: 10, fontWeight: '800', color: '#287FA9' },
  cancelButton: { alignSelf: 'flex-start', flexDirection: 'row', alignItems: 'center', gap: 5, borderWidth: 1, borderColor: '#F0D4D1', backgroundColor: '#FFF7F6', borderRadius: 8, paddingHorizontal: 10, paddingVertical: 7, marginTop: 5 },
  cancelButtonText: { fontSize: 10, fontWeight: '800', color: '#B45B55' },
  cancelReason: { fontSize: 9, lineHeight: 14, color: '#9A8A76', marginTop: 5 },
  empty: { backgroundColor: '#fff', borderWidth: 1, borderColor: '#E9EFF3', borderRadius: 11, padding: 25, alignItems: 'center', gap: 8 },
  emptyText: { fontSize: 11, lineHeight: 16, color: '#859AA8', textAlign: 'center' },
  retryButton: { backgroundColor: '#EAF4F9', paddingHorizontal: 15, paddingVertical: 9, borderRadius: 8, marginTop: 4 },
  retryText: { color: '#287FA9', fontSize: 11, fontWeight: '800' },
});
