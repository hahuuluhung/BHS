import React from 'react';
import { View, ScrollView, StyleSheet } from 'react-native';
import Text from '../components/ReadableText';
import { Ionicons, MaterialCommunityIcons } from '@expo/vector-icons';
import ScreenHeader from '../components/ScreenHeader';

const guideItems = [
  'Kiểm tra ngày, giờ và chuyên khoa trên phiếu hẹn trước khi đến bệnh viện.',
  'Chuẩn bị giấy tờ tùy thân và thẻ bảo hiểm y tế nếu sử dụng.',
  'Mang theo đơn thuốc, kết quả xét nghiệm hoặc hồ sơ khám trước đây có liên quan.',
  'Đến sớm theo hướng dẫn của bệnh viện để hoàn tất thủ tục tiếp nhận.',
];

export default function SupportScreen() {
  return (
    <ScrollView contentContainerStyle={s.content} showsVerticalScrollIndicator={false}>
      <ScreenHeader title="Hỗ trợ" subtitle="Hướng dẫn trước khi khám và cách nhận hỗ trợ" />

      <View style={s.sectionCard}>
        <View style={s.sectionHeading}>
          <View style={s.iconBox}><MaterialCommunityIcons name="book-open-page-variant-outline" size={21} color="#287FA9" /></View>
          <View style={s.headingCopy}>
            <Text style={s.sectionTitle}>Cẩm nang khám bệnh</Text>
            <Text style={s.sectionSubtitle}>Những điều cần chuẩn bị trước khi khám</Text>
          </View>
        </View>
        {guideItems.map((item, index) => (
          <View style={s.guideRow} key={item}>
            <Text style={s.number}>{index + 1}</Text>
            <Text style={s.guideText}>{item}</Text>
          </View>
        ))}
      </View>

      <View style={s.sectionCard}>
        <View style={s.sectionHeading}>
          <View style={[s.iconBox, { backgroundColor: '#EAF7F2' }]}><Ionicons name="headset-outline" size={21} color="#218B75" /></View>
          <View style={s.headingCopy}>
            <Text style={s.sectionTitle}>Hỗ trợ người bệnh</Text>
            <Text style={s.sectionSubtitle}>Hướng dẫn khi cần trợ giúp</Text>
          </View>
        </View>
        <Text style={s.bodyText}>
          Khi cần hỗ trợ về thủ tục, lịch khám hoặc hồ sơ, người bệnh vui lòng liên hệ quầy tiếp đón hoặc bộ phận chăm sóc người bệnh tại bệnh viện.
        </Text>
      </View>
    </ScrollView>
  );
}

const s = StyleSheet.create({
  content: { padding: 18, paddingBottom: 35, backgroundColor: '#F4F8FB' },
  sectionCard: { backgroundColor: '#fff', borderWidth: 1, borderColor: '#E7EEF2', borderRadius: 13, padding: 14, marginBottom: 12 },
  sectionHeading: { flexDirection: 'row', alignItems: 'center', gap: 10, marginBottom: 12 },
  iconBox: { width: 40, height: 40, borderRadius: 12, backgroundColor: '#E7F3FA', alignItems: 'center', justifyContent: 'center' },
  headingCopy: { flex: 1 },
  sectionTitle: { fontSize: 11, fontWeight: '900', color: '#34566D' },
  sectionSubtitle: { fontSize: 8, color: '#91A5B1', marginTop: 4 },
  guideRow: { flexDirection: 'row', alignItems: 'flex-start', gap: 9, paddingVertical: 8, borderTopWidth: 1, borderTopColor: '#F0F3F5' },
  number: { width: 21, height: 21, borderRadius: 11, overflow: 'hidden', textAlign: 'center', textAlignVertical: 'center', backgroundColor: '#EAF5FA', color: '#287FA9', fontSize: 8, fontWeight: '900' },
  guideText: { flex: 1, fontSize: 9, lineHeight: 15, color: '#587487' },
  bodyText: { fontSize: 9, lineHeight: 15, color: '#587487' },
});
