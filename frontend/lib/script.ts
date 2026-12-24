const URDU_SCRIPT = /[\u0600-\u06FF\u0750-\u077F\uFB50-\uFDFF\uFE70-\uFEFF]/;

export function isUrduScript(text: string): boolean {
  return URDU_SCRIPT.test(text);
}
