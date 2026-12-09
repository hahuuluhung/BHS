import React, { useMemo, useState } from 'react';
import {
  ActivityIndicator,
  ScrollView,
  TouchableOpacity,
  View,
  StyleSheet,
} from 'react-native';
import Text from '../components/ReadableText';
import { Ionicons } from '@expo/vector-icons';
import ScreenHeader from '../components/ScreenHeader';
import { usePatientInvoicesQuery } from '../api/queries';

const TABS = [
  { key: 'PENDING', label: 'Cần thanh toán' },
  { key: 'PAID', label: 'Đã thanh toán' },
];

function formatMoney(amount) {
  if (amount === null || amount === undefined || amount === '') {
    return 'Chưa cập nhật';
  }
  const value = Number(amount);
  return Number.isFinite(value)
    ? `${value.toLocaleString('vi-VN')} ₫`
    : 'Chưa cập nhật';
}

function InvoiceCard({ invoice }) {
  const paid = invoice.status === 'PAID';

  return (
    <View style={s.invoiceCard}>
      <View style={s.cardTop}>
        <View style={s.invoiceIcon}>
          <Ionicons name="receipt-outline" size={21} color="#287FA9" />
        </View>
        <View style={s.invoiceIdentity}>
          <Text style={s.invoiceNumber}>Hóa đơn khám</Text>
        </View>
        <View style={[s.statusBadge, paid ? s.paidBadge : s.unpaidBadge]}>
          <Text style={[s.statusText, paid ? s.paidText : s.unpaidText]}>
            {paid ? 'Đã thanh toán' : 'Cần thanh toán'}
          </Text>
        </View>
      </View>

      <View style={s.detailDivider} />
      <View style={s.amountPanel}>
        <Text style={s.amountLabel}>TỔNG TIỀN</Text>
        <Text style={s.amountValue}>{formatMoney(invoice.amount)}</Text>
      </View>
    </View>
  );
}

export default function InvoiceScreen() {
  const [activeTab, setActiveTab] = useState('PENDING');
  const {
    data: invoices = [],
    isPending,
    isError,
    error,
    refetch,
    isRefetching,
  } = usePatientInvoicesQuery();

  const filteredInvoices = useMemo(
    () => invoices.filter((invoice) => invoice.status === activeTab),
    [invoices, activeTab],
  );

  return (
    <ScrollView contentContainerStyle={s.content} showsVerticalScrollIndicator={false}>
      <ScreenHeader
        title="Hóa đơn"
        subtitle="Theo dõi số tiền và trạng thái thanh toán"
      />

      <View style={s.tabs}>
        {TABS.map((tab) => {
          const active = activeTab === tab.key;
          const count = invoices.filter((invoice) => invoice.status === tab.key).length;
          return (
            <TouchableOpacity
              key={tab.key}
              onPress={() => setActiveTab(tab.key)}
              style={[s.tab, active && s.activeTab]}
            >
              <Text style={[s.tabText, active && s.activeTabText]}>{tab.label}</Text>
              <View style={[s.countBadge, active && s.activeCountBadge]}>
                <Text style={[s.countText, active && s.activeCountText]}>{count}</Text>
              </View>
            </TouchableOpacity>
          );
        })}
      </View>

      {isPending ? (
        <View style={s.stateCard}>
          <ActivityIndicator size="large" color="#287FA9" />
          <Text style={s.stateText}>Đang tải hóa đơn...</Text>
        </View>
      ) : isError ? (
        <View style={s.stateCard}>
          <Ionicons name="cloud-offline-outline" size={30} color="#9AABB5" />
          <Text style={s.stateTitle}>Không tải được hóa đơn</Text>
          <Text style={s.stateText}>{error?.message || 'Vui lòng kiểm tra kết nối Backend.'}</Text>
          <TouchableOpacity
            style={s.retryButton}
            onPress={() => refetch()}
            disabled={isRefetching}
          >
            <Text style={s.retryText}>{isRefetching ? 'Đang tải...' : 'Thử lại'}</Text>
          </TouchableOpacity>
        </View>
      ) : filteredInvoices.length === 0 ? (
        <View style={s.stateCard}>
          <View style={s.emptyIcon}>
            <Ionicons name="receipt-outline" size={29} color="#5A91AF" />
          </View>
          <Text style={s.stateTitle}>
            {activeTab === 'PENDING'
              ? 'Chưa có bill cần thanh toán'
              : 'Chưa có bill đã thanh toán'}
          </Text>
          <Text style={s.stateText}>
            Bill tự xuất hiện tại đây sau khi phiên khám được bệnh viện xác nhận hoàn tất.
          </Text>
        </View>
      ) : (
        filteredInvoices.map((invoice) => (
          <InvoiceCard key={invoice.id} invoice={invoice} />
        ))
      )}

      <View style={s.note}>
        <Ionicons name="information-circle-outline" size={15} color="#9A7A48" />
        <Text style={s.noteText}>
          Tổng tiền và trạng thái được cập nhật theo thông tin bệnh viện. Chưa tích hợp thanh toán trực tuyến.
        </Text>
      </View>
    </ScrollView>
  );
}

const s = StyleSheet.create({
  content: { flexGrow: 1, padding: 18, paddingBottom: 35, backgroundColor: '#F4F8FB' },
  tabs: { flexDirection: 'row', backgroundColor: '#E8EFF4', borderRadius: 11, padding: 4, marginBottom: 14 },
  tab: { flex: 1, minHeight: 39, flexDirection: 'row', alignItems: 'center', justifyContent: 'center', gap: 6, borderRadius: 8, paddingHorizontal: 5 },
  activeTab: { backgroundColor: '#FFFFFF', shadowColor: '#24465A', shadowOpacity: 0.08, shadowRadius: 4, elevation: 1 },
  tabText: { fontSize: 9, fontWeight: '700', color: '#8095A3' },
  activeTabText: { color: '#236F9B' },
  countBadge: { minWidth: 18, height: 18, borderRadius: 9, alignItems: 'center', justifyContent: 'center', backgroundColor: '#DCE5EB', paddingHorizontal: 4 },
  activeCountBadge: { backgroundColor: '#E5F2F8' },
  countText: { fontSize: 7, fontWeight: '900', color: '#78909F' },
  activeCountText: { color: '#287FA9' },
  invoiceCard: { backgroundColor: '#FFFFFF', borderWidth: 1, borderColor: '#E5EDF2', borderRadius: 13, padding: 13, marginBottom: 11 },
  cardTop: { flexDirection: 'row', alignItems: 'center', gap: 9 },
  invoiceIcon: { width: 39, height: 39, borderRadius: 11, alignItems: 'center', justifyContent: 'center', backgroundColor: '#EAF4F9' },
  invoiceIdentity: { flex: 1 },
  invoiceNumber: { fontSize: 10, fontWeight: '900', color: '#34566D' },
  invoiceDate: { fontSize: 8, color: '#91A4B0', marginTop: 4 },
  statusBadge: { paddingHorizontal: 8, paddingVertical: 5, borderRadius: 20 },
  unpaidBadge: { backgroundColor: '#FFF3E1' },
  paidBadge: { backgroundColor: '#E8F7F1' },
  statusText: { fontSize: 7, fontWeight: '900' },
  unpaidText: { color: '#B77B2A' },
  paidText: { color: '#208B69' },
  detailDivider: { height: 1, backgroundColor: '#EDF2F5', marginVertical: 11 },
  amountPanel: { backgroundColor: '#F5F9FB', borderRadius: 9, padding: 11, marginTop: 4 },
  amountLabel: { fontSize: 7, fontWeight: '900', color: '#8AA0AD' },
  amountValue: { fontSize: 16, fontWeight: '900', color: '#236F9B', marginTop: 5 },
  stateCard: { minHeight: 205, backgroundColor: '#FFFFFF', borderWidth: 1, borderColor: '#E5EDF2', borderRadius: 12, padding: 22, alignItems: 'center', justifyContent: 'center', gap: 8 },
  emptyIcon: { width: 57, height: 57, borderRadius: 18, backgroundColor: '#EAF4F9', alignItems: 'center', justifyContent: 'center', marginBottom: 3 },
  stateTitle: { fontSize: 11, fontWeight: '900', color: '#34566D', textAlign: 'center' },
  stateText: { fontSize: 8, lineHeight: 13, color: '#8A9EAA', textAlign: 'center' },
  retryButton: { backgroundColor: '#EAF4F9', paddingHorizontal: 16, paddingVertical: 8, borderRadius: 8, marginTop: 5 },
  retryText: { color: '#287FA9', fontSize: 8, fontWeight: '900' },
  note: { flexDirection: 'row', alignItems: 'flex-start', gap: 7, backgroundColor: '#FFF8EC', borderRadius: 9, padding: 10, marginTop: 13 },
  noteText: { flex: 1, fontSize: 7, lineHeight: 12, color: '#947642' },
});
