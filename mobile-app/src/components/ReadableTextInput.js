import React from 'react';
import { StyleSheet, TextInput as NativeTextInput } from 'react-native';

const ReadableTextInput = React.forwardRef(({ style, ...props }, ref) => {
  const flattened = StyleSheet.flatten(style);
  const readableStyle = typeof flattened?.fontSize === 'number'
    ? { ...flattened, fontSize: Math.max(flattened.fontSize + 1, Math.round(flattened.fontSize * 1.12)) }
    : flattened;
  return <NativeTextInput {...props} ref={ref} allowFontScaling style={readableStyle} />;
});

ReadableTextInput.displayName = 'ReadableTextInput';

export default ReadableTextInput;