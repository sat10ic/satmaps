/** Where a name sits on tonight's Focus list. Exact copy. */
export function listLine(place: "focus" | "watch" | "off", rank: number | null, cap: number): string {
  if (place === "focus") return `Focus ${rank} of ${cap}.`;
  if (place === "watch") return "Watch next. Not in the five.";
  return "Not on the Focus list.";
}
