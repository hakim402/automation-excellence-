import feedback from "./artwork/job-prep/feedback.webp";
import interview from "./artwork/job-prep/interview.webp";
import seller from "./artwork/intellicart/seller.webp";
import storefront from "./artwork/intellicart/storefront.webp";

export const projectArt = {
  intellicart: { start: storefront, end: seller, theme: "marketplace", labels: "intl" },
  "job-prep": { start: interview, end: feedback, theme: "interview", labels: "job" },
} as const;
