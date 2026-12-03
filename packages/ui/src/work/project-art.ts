import feedback from "../assets/work/feedback.webp";
import interview from "../assets/work/interview.webp";
import seller from "../assets/work/seller.webp";
import storefront from "../assets/work/storefront.webp";

export const projectArt = {
  intellicart: { start: storefront, end: seller, theme: "marketplace", labels: "intl" },
  "job-prep": { start: interview, end: feedback, theme: "interview", labels: "job" },
} as const;
