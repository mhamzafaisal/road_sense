export default function States({ loading, error, empty, retry }:
  { loading: boolean; error: string; empty: boolean; retry: () => void }) {
  return (
    <div role="status" className="my-3">
      {loading && !error && <p className="animate-pulse">Loading reports…</p>}
      {error && (
        <p className="rounded-xl border-2 border-red-400 p-3">
          {error} <button className="ml-2 p-2 font-bold underline" onClick={retry}>Try again</button>
        </p>
      )}
      {empty && !error && <p className="text-gray-300">No reports yet. Take a photo to add one.</p>}
    </div>
  );
}
