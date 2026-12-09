import React from 'react';
import { ScrollView, StyleSheet, View } from 'react-native';
import Text from '../components/ReadableText';
import { Ionicons } from '@expo/vector-icons';
import ScreenHeader from '../components/ScreenHeader';
import { usePatientInvoicesQuery } from '../api/queries';

function formatMoney(amount) {
  if (amount === null || amount === undefined || amount === '') return 'Chưa cập nhật';
  const value = Number(amount);
  return Number.isFinite(value) ? `${value.toLocaleString('vi-VN')} ₫` : 'Chưa cập nhật';
}

function metricIcon(icon) {
  if (icon === 'heart-pulse') return 'heart-outline';
  if (icon === 'weight') return 'barbell-outline';
  if (icon === 'ruler') return 'resize-outline';
  return 'pulse-outline';
}

function RecordCard({ record, invoice, invoicesPending }) {
  return <View style={s.recordCard}>
    <View style={s.recordHeading}>
      <View style={s.recordIcon}><Ionicons name="document-text-outline" size={17} color="#287FA9" /></View>
      <View style={s.recordIdentity}>
        <Text style={s.recordDepartment}>{record.department || 'Khám bệnh'}</Text>
        <Text style={s.recordMeta}>{record.date} · {record.doctor}</Text>
      </View>
    </View>
    <View style={s.recordDetails}>
      <Text style={s.recordText}><Text style={s.recordLabel}>Kết quả khám: </Text>{record.exam || 'Chưa ghi nhận'}</Text>
      <Text style={s.recordText}><Text style={s.recordLabel}>Chẩn đoán: </Text>{record.diagnosis || 'Chưa ghi nhận'}</Text>
      {record.treatment ? <Text style={s.recordText}><Text style={s.recordLabel}>Hướng điều trị: </Text>{record.treatment}</Text> : null}
      {record.advice ? <Text style={s.recordText}><Text style={s.recordLabel}>Lời dặn: </Text>{record.advice}</Text> : null}
    </View>
    {invoice ? <View style={s.invoiceRow}>
      <Ionicons name="receipt-outline" size={16} color="#26866B" />
      <Text style={s.invoiceText}>Hóa đơn · {invoice.status === 'PAID' ? 'Đã thanh toán' : 'Cần thanh toán'} · {formatMoney(invoice.amount)}</Text>
    </View> : <Text style={s.noInvoice}>{invoicesPending ? 'Đang tải trạng thái hóa đơn...' : 'Hóa đơn chưa được tạo'}</Text>}
  </View>;
}

export default function HealthRecordsScreen({ overview }) {
  const { data: invoices = [], isError: invoicesError, isPending: invoicesPending } = usePatientInvoicesQuery();
  const patient = overview?.patient || {};
  const metrics = overview?.healthMetrics || [];
  const records = overview?.medicalRecords || [];
  const invoiceBySession = new Map(invoices.map((invoice) => [String(invoice.sessionId), invoice]));

  return <ScrollView contentContainerStyle={s.content} showsVerticalScrollIndicator={false}>
    <ScreenHeader title="Chỉ số sức khỏe" subtitle="Theo dõi chỉ số gần nhất và lịch sử khám bệnh" />
    <View style={s.patientCard}>
      <View style={s.patientAvatar}><Ionicons name="person-outline" size={20} color="#287FA9" /></View>
      <View><Text style={s.patientName}>{patient.name || 'Người bệnh'}</Text></View>
      <Ionicons style={s.verified} name="shield-checkmark-outline" size={18} color="#2BA786" />
    </View>

    <View style={s.sectionHeading}><Text style={s.heading}>Chỉ số sức khỏe gần nhất</Text><Text style={s.count}>{metrics.length} chỉ số</Text></View>
    {metrics.length ? <View style={s.metrics}>{metrics.map((metric) => <View key={metric.label} style={s.metric}>
      <View style={[s.metricIcon, { backgroundColor: metric.color || '#EAF4F9' }]}><Ionicons name={metricIcon(metric.icon)} size={16} color={metric.ink || '#287FA9'} /></View>
      <Text style={s.metricLabel}>{metric.label}</Text>
      <Text style={s.metricValue}>{String(metric.value)} <Text style={s.metricUnit}>{metric.unit}</Text></Text>
      <Text style={s.metricNote}>{metric.note}</Text>
    </View>)}</View> : <View style={s.emptyCard}><Text style={s.emptyText}>Chưa có chỉ số sinh hiệu được lưu.</Text></View>}

    <View style={s.sectionHeading}><Text style={s.heading}>Lịch sử khám bệnh</Text><Text style={s.count}>{records.length} phiên</Text></View>
    {records.length ? records.map((record) => <RecordCard key={record.id} record={record} invoice={invoiceBySession.get(String(record.id))} invoicesPending={invoicesPending} />)
      : <View style={s.emptyCard}><Text style={s.emptyText}>Kết quả khám và hóa đơn sẽ hiển thị sau khi phiên khám được hoàn tất.</Text></View>}
    {invoicesError && <Text style={s.invoiceError}>Không tải được trạng thái hóa đơn. Vui lòng mở mục Hóa đơn để thử lại.</Text>}
  </ScrollView>;
}

const s = StyleSheet.create({
  content: { flexGrow: 1, padding: 18, paddingBottom: 35, backgroundColor: '#F4F8FB' },
  patientCard: { flexDirection: 'row', alignItems: 'center', gap: 11, padding: 13, marginBottom: 21, borderWidth: 1, borderColor: '#E8EFF3', borderRadius: 12, backgroundColor: '#fff' },
  patientAvatar: { width: 42, height: 42, borderRadius: 13, alignItems: 'center', justifyContent: 'center', backgroundColor: '#E7F3F9' },
  patientName: { color: '#36566C', fontSize: 13, fontWeight: '800' },
  verified: { marginLeft: 'auto' },
  sectionHeading: { flexDirection: 'row', alignItems: 'center', justifyContent: 'space-between', marginBottom: 10 },
  heading: { color: '#2A4A60', fontSize: 15, fontWeight: '800' },
  count: { color: '#8298A5', fontSize: 10 },
  metrics: { flexDirection: 'row', flexWrap: 'wrap', gap: 9, marginBottom: 20 },
  metric: { width: '48%', padding: 12, borderWidth: 1, borderColor: '#E9EFF3', borderRadius: 11, backgroundColor: '#fff' },
  metricIcon: { width: 32, height: 32, alignItems: 'center', justifyContent: 'center', marginBottom: 8, borderRadius: 9 },
  metricLabel: { color: '#718894', fontSize: 11 },
  metricValue: { marginTop: 4, color: '#2D4C61', fontSize: 21, fontWeight: '800' },
  metricUnit: { color: '#8FA2AE', fontSize: 10, fontWeight: '400' },
  metricNote: { marginTop: 5, color: '#8298A5', fontSize: 9 },
  recordCard: { padding: 12, marginBottom: 9, borderWidth: 1, borderColor: '#E9EFF3', borderRadius: 11, backgroundColor: '#fff' },
  recordHeading: { flexDirection: 'row', alignItems: 'center', gap: 9 },
  recordIcon: { width: 34, height: 34, alignItems: 'center', justifyContent: 'center', borderRadius: 9, backgroundColor: '#EAF4FA' },
  recordIdentity: { flex: 1, gap: 4 },
  recordDepartment: { color: '#38566B', fontSize: 12, fontWeight: '800' },
  recordMeta: { color: '#8298A5', fontSize: 9 },
  recordDetails: { gap: 5, paddingTop: 10 },
  recordText: { color: '#617B8D', fontSize: 10, lineHeight: 15 },
  recordLabel: { color: '#45677C', fontWeight: '800' },
  invoiceRow: { flexDirection: 'row', alignItems: 'flex-start', gap: 6, paddingTop: 9, marginTop: 9, borderTopWidth: 1, borderTopColor: '#EDF2F5' },
  invoiceText: { flex: 1, color: '#397B69', fontSize: 10, lineHeight: 15 },
  noInvoice: { paddingTop: 9, marginTop: 9, borderTopWidth: 1, borderTopColor: '#EDF2F5', color: '#8298A5', fontSize: 10 },
  emptyCard: { padding: 16, marginBottom: 19, borderWidth: 1, borderColor: '#E9EFF3', borderRadius: 11, backgroundColor: '#fff' },
  emptyText: { color: '#879AA7', fontSize: 10, lineHeight: 15, textAlign: 'center' },
  invoiceError: { marginTop: 8, color: '#9A6E44', fontSize: 10, lineHeight: 15 },
});