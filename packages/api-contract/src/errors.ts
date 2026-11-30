export type ErrorCode =
  | "invalid_request"
  | "unauthorized"
  | "forbidden"
  | "not_found"
  | "submission_conflict"
  | "validation_failed"
  | "rate_limited"
  | "unavailable";

export type FieldErrorCode =
  | "required"
  | "invalid_email"
  | "invalid_location"
  | "invalid_selection"
  | "invalid_source"
  | "invalid_value"
  | "too_long";

export interface ApiError {
  code: ErrorCode;
  fields: Record<string, FieldErrorCode>;
}
