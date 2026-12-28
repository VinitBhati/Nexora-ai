import { createContext, useCallback, useContext, useEffect, useRef, useState } from "react";

const ConfirmContext = createContext(null);

// One "Are you sure?" popup for the whole app.
// Use: if (!(await confirm({ title: "Delete this task?" }))) return;
export function ConfirmProvider({ children }) {
  const [box, setBox] = useState(null); // the open question, or null
  const cancelRef = useRef(null);

  // Opens the popup and waits: true = the user said yes, false = the user said no.
  const confirm = useCallback(
    (options) => new Promise((resolve) => setBox({ action: "Delete", ...options, resolve })),
    []
  );

  function answer(yes) {
    box.resolve(yes);
    setBox(null);
  }

  useEffect(() => {
    if (!box) return undefined;
    cancelRef.current?.focus(); // so pressing Enter by mistake does not delete
    const onKey = (e) => e.key === "Escape" && answer(false);
    window.addEventListener("keydown", onKey);
    return () => window.removeEventListener("keydown", onKey);
  }, [box]);

  return (
    <ConfirmContext.Provider value={confirm}>
      {children}
      {box && (
        <div className="fixed inset-0 z-[60] bg-black/50 flex items-center justify-center p-4">
          <div role="alertdialog" aria-modal="true" aria-label={box.title} className="nx-card w-full max-w-sm p-5 space-y-3">
            <h2 className="text-sm font-semibold break-words">{box.title}</h2>
            <p className="text-xs text-[var(--text-secondary)]">{box.message || "You cannot undo this."}</p>
            <div className="flex justify-end gap-2 pt-1">
              <button ref={cancelRef} type="button" onClick={() => answer(false)} className="nx-btn-secondary">
                Cancel
              </button>
              <button
                type="button"
                onClick={() => answer(true)}
                className="px-3 py-1.5 rounded-lg text-xs font-medium bg-rose-600 hover:bg-rose-700 text-white cursor-pointer"
              >
                {box.action}
              </button>
            </div>
          </div>
        </div>
      )}
    </ConfirmContext.Provider>
  );
}

export function useConfirm() {
  return useContext(ConfirmContext);
}
