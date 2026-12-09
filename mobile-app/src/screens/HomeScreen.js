import React from 'react';
import { View, ScrollView, TouchableOpacity, StyleSheet } from 'react-native';
import Text from '../components/ReadableText';
import { Ionicons, MaterialCommunityIcons } from '@expo/vector-icons';

const services = [
  { id: 'book', label: 'Đặt khám', detail: 'Chọn chuyên khoa, bác sĩ', icon: 'calendar-plus', color: '#2B8BC3', bg: '#E7F3FA' },
  { id: 'health', label: 'Chỉ số sức khỏe', detail: 'Theo dõi chỉ số và lịch sử khám bệnh', icon: 'clipboard-pulse-outline', color: '#1B9B8E', bg: '#E7F6F2' },
  { id: 'profile', label: 'Hồ sơ', detail: 'Thông tin hồ sơ cá nhân của bạn', icon: 'account-box-outline', color: '#6E7FC1', bg: '#EEF0FB' },
  { id: 'invoice', label: 'Hóa đơn khám', detail: 'Theo dõi số tiền và trạng thái', icon: 'file-document-check-outline', color: '#55986D', bg: '#EAF5EC' },
];

export default function HomeScreen({ overview, onBook, onNavigate }) {
  const patient = overview?.patient;

  return <ScrollView showsVerticalScrollIndicator={false} contentContainerStyle={s.content}>
    <View style={s.welcomeRow}>
      <View style={{ flex: 1 }}>
        <Text style={s.welcomeEyebrow}>CỔNG THÔNG TIN NGƯỜI BỆNH</Text>
        <Text style={s.welcomeTitle}>Chào mừng đến với <Text style={s.brandBlue}>BHS</Text></Text>
        <Text style={s.welcomeSub}>Xin chào {patient?.name || 'bạn'}, bạn cần hỗ trợ gì hôm nay?</Text>
      </View>
      
    </View>

    <View style={s.serviceGrid}>
      {services.map(item => <TouchableOpacity key={item.label} style={s.serviceCard} onPress={() => {
        if (item.id === 'book') onBook();
        else onNavigate(item.id);
      }}>
        <View style={[s.serviceIcon, { backgroundColor: item.bg }]}>
          <MaterialCommunityIcons name={item.icon} size={22} color={item.color}/>
        </View>
        <View style={s.serviceCopy}>
          <Text style={s.serviceName}>{item.label}</Text>
          <Text style={s.serviceDetail}>{item.detail}</Text>
        </View>
      </TouchableOpacity>)}
    </View>

    <TouchableOpacity style={s.hospitalBanner} onPress={() => onNavigate('support')}>
      <View style={s.bannerCopy}>
        <Text style={s.bannerEyebrow}>CHĂM SÓC SỨC KHỎE TOÀN DIỆN</Text>
        <Text style={s.bannerTitle}>Đồng hành cùng bạn{ '\n' }trên hành trình khỏe mạnh</Text>
        <Text style={s.bannerDesc}>Đặt khám trực tuyến và theo dõi thông tin sức khỏe thuận tiện hơn.</Text>
        <View style={s.bannerButton}><Text style={s.bannerButtonText}>Tìm hiểu thêm</Text><Ionicons name="arrow-forward" size={13} color="#147EAF"/></View>
      </View>
      <View style={s.buildingArt}>
        <MaterialCommunityIcons name="hospital-building" size={87} color="#4F9CC1" />
        <View style={s.buildingBase}/>
      </View>
    </TouchableOpacity>


  </ScrollView>;
}

const s = StyleSheet.create({
  content: { padding: 15, paddingBottom: 25, backgroundColor: '#F4F8FB' },
  welcomeRow: { flexDirection: 'row', alignItems: 'center', marginBottom: 16 },
  welcomeEyebrow: { color: '#72A4BE', fontSize: 7, fontWeight: '900', letterSpacing: 1 },
  welcomeTitle: { color: '#194F72', fontSize: 19, lineHeight: 26, fontWeight: '800', marginTop: 4 },
  brandBlue: { color: '#168BB7' },
  welcomeSub: { color: '#8BA1AF', fontSize: 9, marginTop: 4, lineHeight: 14 },
  serviceGrid: { flexDirection: 'row', flexWrap: 'wrap', justifyContent: 'space-between', marginBottom: 15 },
  serviceCard: { width: '48.7%', minHeight: 75, backgroundColor: '#fff', borderWidth: 1, borderColor: '#E6EEF3', borderRadius: 10, marginBottom: 8, paddingHorizontal: 9, paddingVertical: 9, flexDirection: 'row', alignItems: 'center', gap: 8, position: 'relative' },
  serviceIcon: { width: 35, height: 35, borderRadius: 9, alignItems: 'center', justifyContent: 'center' },
  serviceCopy: { flex: 1, justifyContent: 'center' },
  serviceName: { fontSize: 9, lineHeight: 12, color: '#34566D', fontWeight: '800' },
  serviceDetail: { fontSize: 7, lineHeight: 10, color: '#9AADB8', marginTop: 3 },
  hospitalBanner: { minHeight: 144, borderRadius: 11, backgroundColor: '#DFF0F8', borderWidth: 1, borderColor: '#D1E8F2', padding: 14, overflow: 'hidden', flexDirection: 'row', alignItems: 'center', marginBottom: 18 },
  bannerCopy: { flex: 1, zIndex: 2 },
  bannerEyebrow: { color: '#3A8EAF', fontSize: 6, fontWeight: '900', letterSpacing: .8 },
  bannerTitle: { color: '#15547A', fontSize: 15, fontWeight: '900', lineHeight: 20, marginTop: 7 },
  bannerDesc: { maxWidth: 205, fontSize: 7, lineHeight: 11, color: '#648CA3', marginTop: 5 },
  bannerButton: { flexDirection: 'row', alignItems: 'center', gap: 6, alignSelf: 'flex-start', borderRadius: 6, backgroundColor: '#fff', paddingHorizontal: 9, paddingVertical: 6, marginTop: 8 },
  bannerButtonText: { fontSize: 7, color: '#147EAF', fontWeight: '800' },
  buildingArt: { position: 'absolute', right: -5, bottom: 3, width: 115, height: 112, alignItems: 'center', justifyContent: 'flex-end', opacity: .48 },
  buildingBase: { position: 'absolute', bottom: 0, width: 110, height: 8, backgroundColor: '#7CB4CB', borderRadius: 3 },
});
