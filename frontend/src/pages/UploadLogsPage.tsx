import { UploadDropzone } from "@/components/logs/UploadDropzone";

export function UploadLogsPage() {
  return (
    <div className="space-y-6">
      <div>
        <h2 className="text-xl font-semibold text-white">Upload Logs</h2>
        <p className="text-sm text-muted">
          Upload CSV or JSON log files. They'll be parsed, normalized, and indexed for search.
        </p>
      </div>
      <UploadDropzone />
    </div>
  );
}