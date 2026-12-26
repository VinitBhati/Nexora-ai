import { useEffect, useState } from "react";
import { File } from "lucide-react";
import { apiFile } from "../lib/api";

// Shows an uploaded image that only logged-in users may open.
export default function ProtectedImage({ url, alt, className }) {
  const [src, setSrc] = useState("");

  useEffect(() => {
    let active = true;
    let objectUrl = "";
    setSrc("");
    apiFile(url)
      .then((blob) => {
        if (!active) return;
        objectUrl = URL.createObjectURL(blob);
        setSrc(objectUrl);
      })
      .catch(() => {}); // the file icon below stays visible
    return () => {
      active = false;
      if (objectUrl) URL.revokeObjectURL(objectUrl); // free the memory
    };
  }, [url]);

  if (!src) return <File className="w-8 h-8 text-[var(--text-muted)]" />;
  return <img src={src} alt={alt} className={className} />;
}
