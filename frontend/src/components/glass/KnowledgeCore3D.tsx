import { useEffect, useState } from 'react';

/**
 * Abstract 3D Liquid Glass Knowledge Core.
 * Pure CSS 3D sphere + delicate layered orbital rings + soft specular reflection.
 * Pauses animation when document is hidden for CPU efficiency.
 */
export function KnowledgeCore3D() {
  const [hidden, setHidden] = useState(false);

  useEffect(() => {
    const onVis = () => setHidden(document.hidden);
    document.addEventListener('visibilitychange', onVis);
    return () => document.removeEventListener('visibilitychange', onVis);
  }, []);

  return (
    <div
      aria-hidden="true"
      className="relative w-36 h-36 mx-auto flex items-center justify-center select-none"
      style={{ perspective: '900px' }}
    >
      {/* Soft ambient halo behind the core */}
      <div
        className="absolute inset-2 rounded-full blur-2xl opacity-55"
        style={{
          background:
            'radial-gradient(circle, rgba(142,165,255,0.36) 0%, rgba(169,154,255,0.16) 55%, transparent 75%)',
        }}
      />

      {/* 3D Floating Container */}
      <div
        className={`relative w-28 h-28 flex items-center justify-center ${
          hidden ? '' : 'animate-core-float'
        }`}
        style={{ transformStyle: 'preserve-3d' }}
      >
        {/* Outer Orbital Glass Ring */}
        <div
          className={`absolute inset-[-10px] rounded-full border border-[rgba(142,165,255,0.28)] ${
            hidden ? '' : 'animate-ring-slow'
          }`}
          style={{
            boxShadow: 'inset 0 0 12px rgba(142,165,255,0.15), 0 0 18px rgba(142,165,255,0.10)',
          }}
        />

        {/* Inner Orbital Ring */}
        <div
          className={`absolute inset-[2px] rounded-full border border-[rgba(133,221,245,0.24)] ${
            hidden ? '' : 'animate-ring-reverse'
          }`}
          style={{
            boxShadow: 'inset 0 0 10px rgba(169,154,255,0.16)',
          }}
        />

        {/* Translucent Glass Sphere */}
        <div
          className="relative w-20 h-20 rounded-full border border-white/25 backdrop-blur-xl"
          style={{
            background:
              'radial-gradient(circle at 32% 28%, rgba(255,255,255,0.38) 0%, rgba(142,165,255,0.22) 28%, rgba(169,154,255,0.14) 60%, rgba(13,15,21,0.55) 100%)',
            boxShadow:
              'inset -8px -10px 22px rgba(8,9,13,0.65), inset 4px 4px 14px rgba(255,255,255,0.28), 0 16px 36px -10px rgba(142,165,255,0.32)',
          }}
        >
          {/* Specular Highlight */}
          <div
            className="absolute top-2.5 left-3.5 w-6 h-3.5 rounded-full opacity-75 blur-[1px] -rotate-25"
            style={{
              background: 'linear-gradient(180deg, rgba(255,255,255,0.85), rgba(255,255,255,0))',
            }}
          />
        </div>
      </div>
    </div>
  );
}
