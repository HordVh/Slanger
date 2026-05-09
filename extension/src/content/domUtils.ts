import { SKIP_TAGS, MIN_TEXT_LENGTH, MAX_TEXT_LENGTH } from "@/shared/constants";

export function extractTextNodes(root: Element): Text[] {
  const walker = document.createTreeWalker(root, NodeFilter.SHOW_TEXT, {
    acceptNode(node) {
      const parent = node.parentElement;
      if (!parent) return NodeFilter.FILTER_REJECT;
      if (SKIP_TAGS.has(parent.tagName)) return NodeFilter.FILTER_REJECT;
      if (parent.isContentEditable) return NodeFilter.FILTER_REJECT;
      if (parent.closest("[contenteditable]")) return NodeFilter.FILTER_REJECT;

      const text = (node as Text).textContent?.trim() ?? "";
      if (text.length < MIN_TEXT_LENGTH || text.length > MAX_TEXT_LENGTH) {
        return NodeFilter.FILTER_SKIP;
      }
      // Skip if mostly non-letter characters (code, symbols, etc.)
      const letters = [...text].filter((c) => /\p{L}/u.test(c)).length;
      if (letters / text.length < 0.5) return NodeFilter.FILTER_SKIP;

      return NodeFilter.FILTER_ACCEPT;
    },
  });

  const nodes: Text[] = [];
  let node: Node | null;
  while ((node = walker.nextNode())) {
    nodes.push(node as Text);
  }
  return nodes;
}

export function replaceNodeText(node: Text, newText: string): void {
  const original = node.textContent ?? "";
  // Preserve leading/trailing whitespace so layout doesn't shift
  const leading = original.match(/^\s*/)?.[0] ?? "";
  const trailing = original.match(/\s*$/)?.[0] ?? "";
  node.textContent = leading + newText + trailing;
}
