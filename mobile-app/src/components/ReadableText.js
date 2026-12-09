import React from 'react';
import { StyleSheet, Text as NativeText } from 'react-native';

function increaseFontSize(style) {
  const flattened = StyleSheet.flatten(style);
  if (!flattened || typeof flattened.fontSize !== 'number') return flattened;
  return { ...flattened, fontSize: Math.max(flattened.fontSize + 1, Math.round(flattened.fontSize * 1.12)) };
}

const ReadableText = React.forwardRef(({ style, ...props }, ref) => (
  <NativeText {...props} ref={ref} allowFontScaling style={increaseFontSize(style)} />
));

ReadableText.displayName = 'ReadableText';

export default ReadableText;