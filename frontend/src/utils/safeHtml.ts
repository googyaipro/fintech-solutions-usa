import { marked } from "marked";

const ALLOWED_ELEMENTS = [
  "h1",
  "h2",
  "h3",
  "h4",
  "p",
  "ul",
  "ol",
  "li",
  "strong",
  "em",
  "code",
  "pre",
  "blockquote",
  "hr",
  "br"
];
const ALLOWED_ATTRIBUTES = ["class"];

interface NativeSanitizerTarget {
  setHTML: (
    html: string,
    options?: { sanitizer?: { elements: string[]; attributes: string[] } }
  ) => void;
}

let domPurifyPromise: Promise<typeof import("dompurify").default> | null = null;

function loadDomPurify() {
  domPurifyPromise ??= import("dompurify").then((mod) => mod.default);
  return domPurifyPromise;
}

/**
 * Safely sanitize and inject untrusted Markdown HTML into a DOM container.
 * Uses native Sanitizer API Element.prototype.setHTML() when available and
 * dynamically imports DOMPurify with strict native-matching flags as fallback.
 */
export async function safeRenderMarkdown(target: HTMLElement, markdown: string): Promise<void> {
  const renderedHtml = await marked.parse(markdown, { async: true, breaks: true });

  if ("setHTML" in Element.prototype) {
    (target as unknown as NativeSanitizerTarget).setHTML(renderedHtml, {
      sanitizer: {
        elements: ALLOWED_ELEMENTS,
        attributes: ALLOWED_ATTRIBUTES
      }
    });
    return;
  }

  const DOMPurify = await loadDomPurify();
  const hasTrustedTypes = typeof window !== "undefined" && "trustedTypes" in window;
  const sanitized = DOMPurify.sanitize(renderedHtml, {
    ALLOWED_TAGS: [...ALLOWED_ELEMENTS, "#text"],
    ALLOWED_ATTR: ALLOWED_ATTRIBUTES,
    ALLOW_ARIA_ATTR: false,
    ALLOW_DATA_ATTR: false,
    KEEP_CONTENT: false,
    RETURN_TRUSTED_TYPE: hasTrustedTypes
  });

  target.innerHTML = sanitized as unknown as string;
}
