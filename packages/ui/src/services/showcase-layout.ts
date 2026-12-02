const featureRows = ["feature", "lead", "stack", "stack", "feature"] as const;

export function showcaseLayout(index: number, count: number) {
  if (index === 0) return "feature";
  if (count >= 4 && index < featureRows.length) return featureRows[index];
  return index === count - 1 && count % 2 === 0 ? "closing" : "pair";
}
