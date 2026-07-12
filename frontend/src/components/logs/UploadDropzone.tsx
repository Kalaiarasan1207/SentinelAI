import { useRef, useState, type DragEvent } from "react";
import { useMutation, useQueryClient } from "@tanstack/react-query";
import { uploadLogFile } from "@/api/logs";
import { LOG_INDEX_TYPES } from "@/types";
import type { LogUpload } from "@/types";

function formatLabel(value: string): string {
  return value
    .split("_")
    .map((word) => word.charAt(0).toUpperCase() + word.slice(1))
    .join(" ");
}

export function UploadDropzone() {
  const queryClient = useQueryClient();
  const fileInputRef = useRef<HTMLInputElement>(null);
  const [isDragging, setIsDragging] = useState(false);
  const [indexType, setIndexType] = useState<string>(LOG_INDEX_TYPES[1]); // default: security_logs
  const [history, setHistory] = useState<LogUpload[]>([]);

  const mutation = useMutation({
    mutationFn: (file: File) => uploadLogFile(file, indexType),
    onSuccess: (upload) => {
      setHistory((prev) => [upload, ...prev].slice(0, 10));
      queryClient.invalidateQueries({ queryKey: ["logs"] });
      queryClient.invalidateQueries({ queryKey: ["log-statistics"] });
    },
  });

  function handleFiles(files: FileList | null) {
    if (!files || files.length === 0) return;
    mutation.mutate(files[0]);
  }

  function handleDrop(e: DragEvent<HTMLDivElement>) {
    e.preventDefault();
    setIsDragging(false);
    handleFiles(e.dataTransfer.files);
  }

  return (
    <div className="space-y-6">
      <div>
        <label className="mb-1 block text-xs font-medium text-muted">Target Index</label>
        <select
          value={indexType}
          onChange={(e) => setIndexType(e.target.value)}
          className="w-full max-w-xs rounded-md border border-border bg-surface-alt px-3 py-2 text-sm text-white outline-none focus:border-primary sm:w-auto"
        >
          {LOG_INDEX_TYPES.map((type) => (
            <option key={type} value={type}>
              {formatLabel(type)}
            </option>
          ))}
        </select>
      </div>

      <div
        onDragOver={(e) => {
          e.preventDefault();
          setIsDragging(true);
        }}
        onDragLeave={() => setIsDragging(false)}
        onDrop={handleDrop}
        onClick={() => fileInputRef.current?.click()}
        className={`flex cursor-pointer flex-col items-center justify-center gap-2 rounded-lg border-2 border-dashed p-12 text-center transition-colors ${
          isDragging ? "border-primary bg-primary/5" : "border-border hover:border-primary/60"
        }`}
      >
        <input
          ref={fileInputRef}
          type="file"
          accept=".csv,.json,.ndjson,.log"
          className="hidden"
          onChange={(e) => handleFiles(e.target.files)}
        />
        <p className="text-sm font-medium text-white">
          {mutation.isPending ? "Uploading..." : "Drag & drop a log file here, or click to browse"}
        </p>
        <p className="text-xs text-muted">Supports CSV and JSON/NDJSON, up to 50MB</p>
      </div>

      {mutation.isError && (
        <p className="text-sm text-danger">{(mutation.error as Error).message}</p>
      )}

      {history.length > 0 && (
        <div>
          <h3 className="mb-2 text-sm font-semibold text-white">Recent Uploads (this session)</h3>
          <div className="overflow-hidden rounded-lg border border-border">
            <table className="w-full text-left text-sm">
              <thead>
                <tr className="border-b border-border text-xs uppercase tracking-wide text-muted">
                  <th className="px-4 py-2 font-medium">File</th>
                  <th className="px-4 py-2 font-medium">Index</th>
                  <th className="px-4 py-2 font-medium">Status</th>
                  <th className="px-4 py-2 font-medium">Records</th>
                </tr>
              </thead>
              <tbody>
                {history.map((upload) => (
                  <tr key={upload.id} className="border-b border-border/60 last:border-0">
                    <td className="px-4 py-2 text-white">{upload.filename}</td>
                    <td className="px-4 py-2 text-muted">{formatLabel(upload.index_type)}</td>
                    <td className="px-4 py-2">
                      <span
                        className={
                          upload.status === "completed"
                            ? "text-success"
                            : upload.status === "failed"
                              ? "text-danger"
                              : "text-warning"
                        }
                      >
                        {upload.status}
                      </span>
                    </td>
                    <td className="px-4 py-2 text-muted">
                      {upload.indexed_records ?? 0} / {upload.total_records ?? 0}
                      {upload.failed_records ? ` (${upload.failed_records} failed)` : ""}
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        </div>
      )}
    </div>
  );
}