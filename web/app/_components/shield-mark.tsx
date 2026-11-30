export function ShieldMark() {
  return (
    <span className="grid size-11 place-items-center rounded-[15px] bg-brand shadow-[0_8px_20px_rgba(165,0,100,0.2)]" aria-hidden="true">
      <svg viewBox="0 0 24 24" fill="none" className="size-6 text-white">
        <path d="M12 3.2 19 6v5.1c0 4.6-3 7.9-7 9.7-4-1.8-7-5.1-7-9.7V6l7-2.8Z" stroke="currentColor" strokeWidth="1.7" strokeLinejoin="round" />
        <path d="m9 12 2 2 4-4" stroke="currentColor" strokeWidth="1.7" strokeLinecap="round" strokeLinejoin="round" />
      </svg>
    </span>
  );
}
