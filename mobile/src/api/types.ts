// Auth payload shapes mirror backend/app/api/system/auth.py (_user_payload,
// _access_token_response, _build_boot_payload). These endpoints return
// untyped JSON in the OpenAPI schema, so the shapes are declared here.

export interface User {
  id: string;
  username: string;
  email: string;
  full_name: string;
  nickname?: string | null;
  contact_number?: string | null;
  avatar_url?: string | null;
  is_superuser: boolean;
  roles: string[];
}

export interface TokenResponse {
  access_token: string;
  token_type: string;
  expires_in: number;
}

export interface LoginResponse extends TokenResponse {
  user: User;
}

export interface MeResponse {
  status: string;
  user: User;
}
