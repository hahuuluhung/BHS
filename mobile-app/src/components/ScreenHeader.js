import React from 'react';
import { View, StyleSheet } from 'react-native';
import Text from './ReadableText';

export default function ScreenHeader({ title, subtitle }) {
  return (
    <View style={styles.row}>
      <View>
        <Text style={styles.title}>{title}</Text>
        {subtitle ? <Text style={styles.subtitle}>{subtitle}</Text> : null}
      </View>
    </View>
  );
}

const styles = StyleSheet.create({
  row: { marginBottom: 18 },
  title: { fontSize: 21, fontWeight: '800', color: '#24465D', letterSpacing: -0.4 },
  subtitle: { fontSize: 11, color: '#91A3AF', marginTop: 4 },
});
