/** Matches the backend's structured error shape. */
export interface ApiError {
  error: {
    code: string;
    message: string;
    context?: Record<string, unknown>;
  };
}

/** Matches backend TokenResponse (signup + login). */
export interface TokenResponse {
  access_token: string;
  token_type: string;
  user: import('./user').User;
  wallet: import('./wallet').Wallet;
}