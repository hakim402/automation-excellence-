import feedback from "../../../../designs/public-website/automex/work/card-images/feedback.webp";
import interview from "../../../../designs/public-website/automex/work/card-images/interview.webp";
import seller from "../../../../designs/public-website/automex/work/card-images/seller.webp";
import storefront from "../../../../designs/public-website/automex/work/card-images/storefront.webp";

export const projectArt = {
  intellicart: { start: storefront, end: seller, theme: "marketplace", labels: "intl" },
  "job-prep": { start: interview, end: feedback, theme: "interview", labels: "job" },
} as const;
