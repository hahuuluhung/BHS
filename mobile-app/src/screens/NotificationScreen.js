import React from 'react';
import { View, ScrollView, StyleSheet, TouchableOpacity } from 'react-native';
import Text from '../components/ReadableText';
import { Ionicons } from '@expo/vector-icons';
import ScreenHeader from '../components/ScreenHeader';

function isCancelledNotice(item) {
  const type = String(item.type || '').toUpperCase();
  const content = `${item.title || ''} ${item.message || ''}`
    .normalize('NFD')
    .replace(/[\u0300-\u036f]/g, '')
    .toLowerCase();

  return type.startsWith('HUY_LICH') || (content.includes('huy') && (content.includes('lich') || content.includes('hen')));
}

export default function NotificationScreen({ items = [], isPending, isError, error, onRetry, isRefetching }) {
  return (
    <ScrollView contentContainerStyle={s.content} showsVerticalScrollIndicator={false}>
      <ScreenHeader
        title="Thông báo"
        subtitle="Lịch hẹn và thông tin quan trọng dành riêng cho bạn"
      />

      {isPending ? (
        <View style={s.empty}>
          <Text style={s.emptyText}>Đang tải thông báo...</Text>
        </View>
      ) : isError ? (
        <View style={s.empty}>
          <Ionicons name="cloud-offline-outline" size={28} color="#8CA9B9" />
          <Text style={s.emptyTitle}>Không tải được thông báo</Text>
          <Text style={s.emptyText}>{error?.message || 'Vui lòng kiểm tra kết nối và thử lại.'}</Text>
          <TouchableOpacity style={s.retryButton} onPress={onRetry} disabled={isRefetching}>
            <Text style={s.retryText}>{isRefetching ? 'Đang tải...' : 'Thử lại'}</Text>
          </TouchableOpacity>
        </View>
      ) : items.length === 0 ? (
        <View style={s.empty}>
          <Ionicons name="notifications-outline" size={30} color="#8CA9B9" />
          <Text style={s.emptyTitle}>Chưa có thông báo</Text>
          <Text style={s.emptyText}>Nhắc lịch khám và thông tin dành riêng cho bạn sẽ xuất hiện tại đây.</Text>
        </View>
      ) : (
        items.map((item) => {
          const isCancelled = isCancelledNotice(item);
          return (
            <View style={s.card} key={item.id}>
              <View style={s.noticeIcon}>
                <Ionicons name="notifications" size={19} color="#2385B2" />
              </View>
              <View style={s.noticeContent}>
                <Text style={[s.noticeTitle, isCancelled && s.cancelledTitle]}>{item.title}</Text>
                <Text style={s.noticeBody}>{item.message}</Text>
                <Text style={s.noticeDate}>{item.createdAt}</Text>
              </View>
            </View>
          );
        })
      )}
    </ScrollView>
  );
}

const s = StyleSheet.create({
  content: { flexGrow: 1, padding: 18, paddingBottom: 35 },
  empty: {
    flex: 1,
    minHeight: 210,
    alignItems: 'center',
    justifyContent: 'center',
    gap: 9,
    backgroundColor: '#fff',
    borderWidth: 1,
    borderColor: '#E7EEF2',
    borderRadius: 12,
    padding: 22,
  },
  emptyTitle: { fontSize: 15, fontWeight: '800', color: '#49677B' },
  emptyText: { fontSize: 13, lineHeight: 19, color: '#718894', textAlign: 'center' },
  card: {
    flexDirection: 'row',
    gap: 12,
    backgroundColor: '#fff',
    borderWidth: 1,
    borderColor: '#E7EEF2',
    borderRadius: 13,
    padding: 16,
    marginBottom: 11,
  },
  noticeIcon: { width: 34, height: 34, borderRadius: 10, backgroundColor: '#E7F3FA', alignItems: 'center', justifyContent: 'center' },
  noticeContent: { flex: 1 },
  noticeTitle: { fontSize: 16, fontWeight: '900', color: '#34566D' },
  cancelledTitle: { color: '#A93632' },
  noticeBody: { fontSize: 14, lineHeight: 21, color: '#587589', marginTop: 5 },
  noticeDate: { fontSize: 12, color: '#8296A0', marginTop: 8 },
  retryButton: { backgroundColor: '#EAF4F9', paddingHorizontal: 16, paddingVertical: 9, borderRadius: 8, marginTop: 6 },
  retryText: { color: '#287FA9', fontSize: 11, fontWeight: '900' },
});
