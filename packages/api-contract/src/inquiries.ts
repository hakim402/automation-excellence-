import type { Locale, Path, ServiceKey } from "./content";

export interface QuoteSelection {
  serviceKey: ServiceKey | null;
  capabilityRef: string | null;
  sourcePath: Path;
}

interface InquiryFields extends QuoteSelection {
  submissionId: string;
  name: string;
  email: string;
  company: string | null;
  phone: string | null;
  description: string;
}

export type AutomexInquiry = InquiryFields & {
  locale: "en";
  location: { countryCode: string };
};

export type InfinityInquiry = InquiryFields & {
  locale: Locale;
  location: { province: string; city: string | null } | { province: null; city: string };
};

export type InquiryRequest = AutomexInquiry | InfinityInquiry;
export type InquiryConfirmation = { status: "received" };
