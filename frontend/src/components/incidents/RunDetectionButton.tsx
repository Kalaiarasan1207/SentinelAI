import { useMutation, useQueryClient } from "@tanstack/react-query";
import { runDetection } from "@/api/alerts";

export function RunDetectionButton() {
  const queryClient = useQueryClient();

  const mutation = useMutation({
    mutationFn: () => runDetection({ limit: 100 }),
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ["alerts"] });
      queryClient.invalidateQueries({ queryKey: ["alert-statistics"] });
      queryClient.invalidateQueries({ queryKey: ["incidents"] });
    },
  });

  return (
    <div className="flex flex-col items-end gap-1">
      <button
        onClick={() => mutation.mutate()}
        disabled={mutation.isPending}
        className="rounded-md bg-primary px-4 py-2 text-sm font-medium text-white hover:bg-primary-hover disabled:opacity-60"
      >
        {mutation.isPending ? "Running Detection..." : "Run Detection"}
      </button>

      {mutation.isSuccess && (
        <p className="text-xs text-muted">
          Scanned {mutation.data.logs_scanned} logs, found {mutation.data.detections_found}{" "}
          detection(s), created {mutation.data.incidents_created} incident(s).
        </p>
      )}
      {mutation.isError && (
        <p className="text-xs text-danger">{(mutation.error as Error).message}</p>
      )}
    </div>
  );
}