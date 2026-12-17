import type { TextInputProps } from "react-native";
import type { ProfileUpdateBody } from "@/api/profile";

export type EditableProfileField = Extract<
  keyof ProfileUpdateBody,
  "full_name" | "first_name" | "last_name" | "nickname" | "email" | "contact_number"
>;

export interface ProfileFieldConfig {
  field: EditableProfileField;
  label: string;
  title: string;
  description: string;
  placeholder: string;
  required?: boolean;
  inputProps?: Partial<
    Pick<
      TextInputProps,
      "autoCapitalize" | "autoComplete" | "keyboardType" | "textContentType"
    >
  >;
}

export const profileFieldConfigs: Record<EditableProfileField, ProfileFieldConfig> = {
  full_name: {
    field: "full_name",
    label: "Full name",
    title: "Full name",
    description: "Your full name is shown across OC HQ.",
    placeholder: "Enter your full name",
    required: true,
    inputProps: {
      autoCapitalize: "words",
      autoComplete: "name",
      textContentType: "name",
    },
  },
  first_name: {
    field: "first_name",
    label: "First name",
    title: "First name",
    description: "Your first name can be used for a more personal display name.",
    placeholder: "Enter your first name",
    inputProps: {
      autoCapitalize: "words",
      autoComplete: "given-name",
      textContentType: "givenName",
    },
  },
  last_name: {
    field: "last_name",
    label: "Last name",
    title: "Last name",
    description: "Your last name is part of your profile details.",
    placeholder: "Enter your last name",
    inputProps: {
      autoCapitalize: "words",
      autoComplete: "family-name",
      textContentType: "familyName",
    },
  },
  nickname: {
    field: "nickname",
    label: "Nickname",
    title: "Nickname",
    description: "This is the informal name people may know you by.",
    placeholder: "Enter your nickname",
    inputProps: {
      autoCapitalize: "words",
    },
  },
  email: {
    field: "email",
    label: "Email address",
    title: "Email address",
    description: "This email is used for account communication and recovery.",
    placeholder: "Enter your email address",
    required: true,
    inputProps: {
      autoCapitalize: "none",
      autoComplete: "email",
      keyboardType: "email-address",
      textContentType: "emailAddress",
    },
  },
  contact_number: {
    field: "contact_number",
    label: "Contact number",
    title: "Contact number",
    description: "This number may be used for work-related contact.",
    placeholder: "Enter your contact number",
    inputProps: {
      autoComplete: "tel",
      keyboardType: "phone-pad",
      textContentType: "telephoneNumber",
    },
  },
};

export function isEditableProfileField(value: unknown): value is EditableProfileField {
  return typeof value === "string" && value in profileFieldConfigs;
}
