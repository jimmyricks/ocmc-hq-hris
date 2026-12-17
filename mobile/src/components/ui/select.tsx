import { absoluteApiUrl } from '@/api/config';
import { Avatar, AvatarFallback, AvatarImage } from '@/components/ui/avatar';
import {
  Combobox,
  ComboboxContent,
  ComboboxEmpty,
  ComboboxGroup,
  ComboboxInput,
  ComboboxItem,
  ComboboxList,
  ComboboxTrigger,
  ComboboxValue,
  type OptionType,
} from '@/components/ui/combobox';
import { Text } from '@/components/ui/text';
import { View } from '@/components/ui/view';
import { useColor } from '@/hooks/useColor';
import { BORDER_RADIUS, HEIGHT } from '@/theme/globals';
import React from 'react';
import { TextStyle, ViewStyle } from 'react-native';

export interface SelectOption {
  label: string;
  value: string;
  description?: string;
  disabled?: boolean;
  avatarUrl?: string | null;
  showAvatar?: boolean;
}

export interface SelectSection {
  title?: string;
  options: SelectOption[];
}

interface SelectProps {
  options?: SelectOption[];
  sections?: SelectSection[];
  value?: string;
  values?: string[];
  onValueChange?: (value: string) => void;
  onValuesChange?: (values: string[]) => void;
  multiple?: boolean;
  label?: string;
  placeholder?: string;
  error?: string;
  disabled?: boolean;
  variant?: 'outline' | 'filled' | 'group';
  searchable?: boolean;
  searchPlaceholder?: string;
  modalTitle?: string;
  haptic?: boolean;
  style?: ViewStyle;
  inputStyle?: TextStyle;
  labelStyle?: TextStyle;
  errorStyle?: TextStyle;
}


function initials(label: string): string {
  return (
    label
      .split(/\s+/)
      .filter(Boolean)
      .slice(0, 2)
      .map((part) => part.charAt(0).toUpperCase())
      .join('') || '?'
  );
}

function SelectOptionRow({
  option,
  isSelected = false,
}: {
  option: SelectOption;
  isSelected?: boolean;
}) {
  const textColor = useColor('text');
  const mutedColor = useColor('textMuted');

  return (
    <View style={{ flex: 1, flexDirection: 'row', alignItems: 'center', gap: 10, minWidth: 0 }}>
      {option.showAvatar ? (
        <Avatar size={30}>
          {option.avatarUrl ? <AvatarImage source={{ uri: absoluteApiUrl(option.avatarUrl) }} /> : null}
          <AvatarFallback textStyle={{ fontSize: 12 }}>{initials(option.label)}</AvatarFallback>
        </Avatar>
      ) : null}
      <View style={{ flex: 1, minWidth: 0, gap: 1 }}>
        <Text
          numberOfLines={1}
          ellipsizeMode="tail"
          style={{
            fontSize: 16,
            color: textColor,
            fontWeight: isSelected ? '600' : '400',
          }}
        >
          {option.label}
        </Text>
        {option.description ? (
          <Text
            variant="caption"
            numberOfLines={1}
            ellipsizeMode="tail"
            style={{ fontSize: 13, color: mutedColor }}
          >
            {option.description}
          </Text>
        ) : null}
      </View>
    </View>
  );
}

function optionObjects(options: SelectOption[], selectedValues: string[] = []): OptionType[] {
  return selectedValues
    .map((selected) => options.find((option) => option.value === selected))
    .filter((option): option is SelectOption => Boolean(option))
    .map(({ label, value }) => ({ label, value }));
}

export function Select({
  options = [],
  sections = [],
  value,
  values = [],
  onValueChange,
  onValuesChange,
  multiple = false,
  label,
  placeholder = 'Select an option...',
  error,
  disabled = false,
  variant = 'outline',
  searchable = false,
  searchPlaceholder = 'Search options...',
  modalTitle,
  haptic = true,
  style,
  inputStyle,
  labelStyle,
  errorStyle,
}: SelectProps) {
  const inputBorderColor = useColor('input');
  const cardColor = useColor('card');
  const mutedColor = useColor('textMuted');
  const errorColor = useColor('red');
  const borderColor = useColor('border');

  const flatOptions = sections.length > 0 ? sections.flatMap((section) => section.options) : options;
  const selectedOptions = optionObjects(flatOptions, values);
  const selectedOption = optionObjects(flatOptions, value ? [value] : [])[0] ?? null;
  const hasStackedLabel = Boolean(label && variant !== 'group');

  function renderItem(option: SelectOption) {
    return (
      <ComboboxItem
        key={option.value}
        value={option.value}
        label={option.label}
        disabled={option.disabled}
        searchValue={[option.label, option.description].filter(Boolean).join(' ')}
      >
        <SelectOptionRow option={option} />
      </ComboboxItem>
    );
  }

  return (
    <View>
      <Combobox
        value={selectedOption}
        values={selectedOptions}
        multiple={multiple}
        disabled={disabled}
        haptic={haptic}
        onValueChange={(option) => {
          if (option) onValueChange?.(option.value);
        }}
        onValuesChange={(nextOptions) => {
          onValuesChange?.(nextOptions.map((option) => option.value));
        }}
      >
        <ComboboxTrigger
          error={Boolean(error)}
          style={{
            minHeight: hasStackedLabel ? HEIGHT + 14 : HEIGHT,
            height: hasStackedLabel ? HEIGHT + 14 : HEIGHT,
            borderRadius: BORDER_RADIUS,
            borderWidth: variant === 'group' ? 0 : 1,
            borderColor: error ? errorColor : inputBorderColor,
            backgroundColor: variant === 'filled' ? cardColor : 'transparent',
            paddingHorizontal: variant === 'group' ? 0 : 16,
            ...style,
          }}
        >
          <View
            style={{
              flex: 1,
              flexDirection: hasStackedLabel ? 'column' : 'row',
              alignItems: hasStackedLabel ? 'stretch' : 'center',
              justifyContent: 'center',
              gap: hasStackedLabel ? 4 : 8,
            }}
          >
            {label ? (
              <Text
                variant="caption"
                numberOfLines={1}
                ellipsizeMode="tail"
                style={{
                  fontSize: 13,
                  color: error ? errorColor : mutedColor,
                  ...labelStyle,
                }}
              >
                {label}
              </Text>
            ) : null}
            <ComboboxValue
              placeholder={placeholder}
              style={{
                fontSize: 16,
                flex: hasStackedLabel ? 0 : 1,
                ...inputStyle,
              }}
            />
          </View>
        </ComboboxTrigger>

        <ComboboxContent maxHeight={340} centered>
          {modalTitle ? (
            <View
              style={{
                paddingHorizontal: 14,
                paddingVertical: 12,
                borderBottomWidth: 1,
                borderBottomColor: borderColor,
              }}
            >
              <Text style={{ fontSize: 15, fontWeight: '600' }}>{modalTitle}</Text>
            </View>
          ) : null}
          {searchable ? <ComboboxInput placeholder={searchPlaceholder} autoFocus={false} /> : null}
          <ComboboxList>
            <ComboboxEmpty>No results found.</ComboboxEmpty>
            {sections.length > 0
              ? sections.map((section, index) => (
                  <ComboboxGroup key={section.title ?? index} heading={section.title}>
                    {section.options.map(renderItem)}
                  </ComboboxGroup>
                ))
              : options.map(renderItem)}
          </ComboboxList>
        </ComboboxContent>
      </Combobox>

      {error ? (
        <Text
          variant="caption"
          style={{
            color: errorColor,
            marginTop: 4,
            marginLeft: 14,
            fontSize: 13,
            ...errorStyle,
          }}
        >
          {error}
        </Text>
      ) : null}
    </View>
  );
}
