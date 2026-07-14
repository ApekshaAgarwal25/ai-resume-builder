export default function LoadingSpinner({ label = "Working..." }) {
  return (
    <div className="loading-block" role="status" aria-live="polite">
      <div className="spinner" aria-hidden="true" />
      <span className="loading-label">{label}</span>
    </div>
  );
}
