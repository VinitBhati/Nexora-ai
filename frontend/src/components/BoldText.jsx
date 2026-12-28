// Shows **text** as bold and *text* as italic, the way the AI writes its answers.
// It builds normal React text, never raw HTML, so an answer cannot run any code on the page.
const PATTERN = /(\*\*[^*]+\*\*|\*[^\s*](?:[^*\n]*[^\s*])?\*)/g;

export default function BoldText({ text }) {
  return String(text || "")
    .split(PATTERN)
    .map((part, i) => {
      if (i % 2 === 0) return part; // normal text between the marked parts
      if (part.startsWith("**")) return <strong key={i}>{part.slice(2, -2)}</strong>;
      return <em key={i}>{part.slice(1, -1)}</em>;
    });
}
