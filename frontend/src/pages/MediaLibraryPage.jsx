import { useEffect, useState } from "react";
import { Copy, File, FolderOpen, Trash2, Upload } from "lucide-react";
import ProtectedImage from "../components/ProtectedImage";
import { useAuth } from "../context/AuthContext";
import { useConfirm } from "../context/ConfirmContext";
import { useToast } from "../context/ToastContext";
import { apiRequest, apiUpload } from "../lib/api";

export default function MediaLibraryPage() {
  const { workspaceVersion } = useAuth();
  const toast = useToast();
  const confirm = useConfirm();
  const [assets, setAssets] = useState([]);
  const [folder, setFolder] = useState("General");

  async function load() {
    const res = await apiRequest("/media");
    setAssets(res.assets || []);
  }

  useEffect(() => {
    load().catch((e) => toast.error(e.message));
  }, [workspaceVersion]);

  async function handleUpload(e) {
    const file = e.target.files?.[0];
    if (!file) return;
    const fd = new FormData();
    fd.append("file", file);
    fd.append("folder", folder);
    try {
      await apiUpload("/media/upload", fd);
      toast.success("Asset uploaded");
      load();
    } catch (err) {
      toast.error(err.message);
    }
    e.target.value = "";
  }

  async function handleDelete(asset) {
    if (!(await confirm({ title: `Delete the file "${asset.original_name}"?` }))) return;
    try {
      await apiRequest(`/media/${asset.id}`, { method: "DELETE" });
      toast.success("Asset deleted");
      load();
    } catch (err) {
      toast.error(err.message);
    }
  }

  return (
    <div className="space-y-5">
      <div className="flex flex-col sm:flex-row sm:items-center sm:justify-between gap-3">
        <div>
          <h1 className="text-lg font-semibold tracking-tight flex items-center gap-2">
            <FolderOpen className="w-5 h-5 text-[var(--accent)]" />
            Media Library
          </h1>
          <p className="text-xs text-[var(--text-secondary)] mt-0.5">
            Centralized images, videos, and brand assets for campaigns &amp; social publishing
          </p>
        </div>

        <div className="flex items-center gap-2">
          <select value={folder} onChange={(e) => setFolder(e.target.value)} className="nx-input">
            <option value="General">General</option>
            <option value="Campaigns">Campaigns</option>
            <option value="Brand">Brand</option>
          </select>
          <label className="nx-btn-primary inline-flex items-center gap-1.5 cursor-pointer">
            <Upload className="w-3.5 h-3.5" />
            Upload Asset
            <input type="file" className="hidden" onChange={handleUpload} />
          </label>
        </div>
      </div>

      {assets.length === 0 ? (
        <div className="nx-card p-10 text-center text-xs text-[var(--text-muted)]">
          No media assets uploaded yet. Upload an image, video, or PDF above.
        </div>
      ) : (
        <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-4 gap-4">
          {assets.map((a) => (
            <div key={a.id} className="nx-card p-3 space-y-2.5">
              <div className="h-32 rounded-lg nx-elevated flex items-center justify-center overflow-hidden">
                {a.mime_type.startsWith("image/") ? (
                  <ProtectedImage url={a.url} alt={a.original_name} className="w-full h-full object-cover" />
                ) : (
                  <File className="w-8 h-8 text-[var(--text-muted)]" />
                )}
              </div>
              <div className="text-xs font-medium truncate">{a.original_name}</div>
              <div className="flex items-center justify-between text-[11px] text-[var(--text-muted)]">
                <span>{a.folder} · {(a.size_bytes / 1024).toFixed(1)} KB</span>
                <div className="flex gap-2">
                  <button
                    onClick={() => {
                      navigator.clipboard.writeText(a.url);
                      toast.success("URL copied");
                    }}
                    className="hover:text-[var(--accent)] cursor-pointer"
                    title="Copy URL"
                  >
                    <Copy className="w-3.5 h-3.5" />
                  </button>
                  <button
                    onClick={() => handleDelete(a)}
                    className="hover:text-rose-500 cursor-pointer"
                    title="Delete"
                  >
                    <Trash2 className="w-3.5 h-3.5" />
                  </button>
                </div>
              </div>
            </div>
          ))}
        </div>
      )}
    </div>
  );
}
