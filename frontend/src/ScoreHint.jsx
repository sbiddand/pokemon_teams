import { useEffect, useId, useLayoutEffect, useRef, useState } from "react";

export function signedScore(value, digits = 4) {
  return `${value > 0 ? "+" : ""}${value.toFixed(digits)}`;
}

// Hover/focus explains a score; tapping opens it until blur or an outside tap.
export default function ScoreHint({ score, label, digits = 4, children }) {
  const id = useId();
  const root = useRef(null);
  const tooltip = useRef(null);
  const [open, setOpen] = useState(false);
  const [position, setPosition] = useState({ top: 0, left: 0 });

  useLayoutEffect(() => {
    if (!open) return;
    function place() {
      const anchor = root.current.getBoundingClientRect();
      const box = tooltip.current.getBoundingClientRect();
      const below = anchor.bottom + box.height <= window.innerHeight - 12;
      setPosition({
        left: Math.max(
          12,
          Math.min(
            anchor.right - box.width,
            window.innerWidth - box.width - 12,
          ),
        ),
        top: Math.max(
          12,
          Math.min(
            below ? anchor.bottom : anchor.top - box.height,
            window.innerHeight - box.height - 12,
          ),
        ),
      });
    }
    place();
    window.addEventListener("resize", place);
    window.addEventListener("scroll", place, true);
    return () => {
      window.removeEventListener("resize", place);
      window.removeEventListener("scroll", place, true);
    };
  }, [open]);

  useEffect(() => {
    if (!open) return;
    const escape = (event) => {
      if (event.key === "Escape") setOpen(false);
    };
    const outside = (event) => {
      if (!root.current.contains(event.target)) setOpen(false);
    };
    document.addEventListener("keydown", escape);
    document.addEventListener("pointerdown", outside);
    return () => {
      document.removeEventListener("keydown", escape);
      document.removeEventListener("pointerdown", outside);
    };
  }, [open]);

  return (
    <span
      className="score-hint"
      ref={root}
      onMouseEnter={() => setOpen(true)}
      onMouseLeave={() => {
        if (!root.current.contains(document.activeElement)) setOpen(false);
      }}
      onFocus={() => setOpen(true)}
      onBlur={() => setOpen(false)}
    >
      <button
        type="button"
        className="score-trigger"
        aria-label={`Explain edge ${signedScore(score, digits)}: ${label}`}
        aria-describedby={open ? id : undefined}
        onClick={() => setOpen(true)}
      >
        {signedScore(score, digits)}
      </button>
      {open && (
        <span
          className="score-tooltip"
          role="tooltip"
          id={id}
          ref={tooltip}
          style={position}
        >
          <strong>{label}</strong>
          {children}
        </span>
      )}
    </span>
  );
}
