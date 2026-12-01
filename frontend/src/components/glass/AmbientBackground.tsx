export function AmbientBackground() {
  return (
    <div
      aria-hidden="true"
      className="pointer-events-none fixed inset-0 overflow-hidden z-0"
    >
      {/* Base depth gradient */}
      <div
        className="absolute inset-0"
        style={{
          background:
            'radial-gradient(ellipse 80% 60% at 50% -10%, rgba(142, 165, 255, 0.10), transparent 65%), radial-gradient(ellipse 60% 50% at 85% 20%, rgba(169, 154, 255, 0.07), transparent 60%), radial-gradient(ellipse 55% 45% at 15% 85%, rgba(133, 221, 245, 0.05), transparent 60%)',
        }}
      />

      {/* Restrained ambient light diffusion */}
      <div
        className="absolute -top-40 left-1/3 w-[560px] h-[560px] rounded-full opacity-35 blur-[130px]"
        style={{
          background: 'radial-gradient(circle, rgba(142,165,255,0.28) 0%, transparent 70%)',
        }}
      />
      <div
        className="absolute bottom-[-180px] right-1/4 w-[480px] h-[480px] rounded-full opacity-25 blur-[130px]"
        style={{
          background: 'radial-gradient(circle, rgba(169,154,255,0.24) 0%, transparent 70%)',
        }}
      />

      {/* Subtle local SVG noise texture (zero external requests) */}
      <div
        className="absolute inset-0 opacity-[0.022]"
        style={{
          backgroundImage:
            "url(\"data:image/svg+xml,%3Csvg viewBox='0 0 200 200' xmlns='http://www.w3.org/2000/svg'%3E%3Cfilter id='n'%3E%3CfeTurbulence type='fractalNoise' baseFrequency='0.8' numOctaves='3' stitchTiles='stitch'/%3E%3C/filter%3E%3Crect width='100%25' height='100%25' filter='url(%23n)'/%3E%3C/svg%3E\")",
        }}
      />
    </div>
  );
}
