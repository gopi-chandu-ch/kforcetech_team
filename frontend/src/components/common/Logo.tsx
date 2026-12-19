import React, { useState } from 'react';

interface LogoProps {
  variant?: 'light' | 'dark';
  size?: 'sm' | 'md' | 'lg' | 'xl';
  showSubtitle?: boolean;
  className?: string;
}

export const Logo: React.FC<LogoProps> = ({
  variant = 'dark',
  size = 'md',
  showSubtitle = true,
  className = '',
}) => {
  const isLight = variant === 'light';
  const [imageError, setImageError] = useState(false);

  const imgHeight = {
    sm: 'h-7',
    md: 'h-9',
    lg: 'h-11',
    xl: 'h-14',
  }[size];

  return (
    <div className={`flex items-center gap-2.5 ${className}`}>
      {!imageError ? (
        <div className={`flex items-center rounded-lg p-1 ${isLight ? 'bg-white/95 shadow-xs' : 'bg-transparent'}`}>
          <img
            src="/kforcetech-logo.png"
            alt="KforceTech Solutions"
            className={`${imgHeight} w-auto object-contain`}
            onError={() => setImageError(true)}
          />
        </div>
      ) : (
        /* Crisp High-Fidelity SVG Monogram fallback with official colors */
        <div className="flex items-center gap-2.5">
          <div className="w-9 h-9 rounded-lg bg-[#3B2384] text-white flex items-center justify-center font-black text-sm shadow-sm relative overflow-hidden">
            <span className="text-white text-base">K</span>
            <div className="absolute top-0 right-0 w-3 h-3 bg-[#F57C00] transform rotate-45 translate-x-1.5 -translate-y-1.5" />
          </div>
          <div className="flex flex-col text-left leading-none">
            <div className="flex items-baseline">
              <span className={`font-black tracking-tight text-lg ${isLight ? 'text-white' : 'text-[#3B2384]'}`}>
                KFORCETECH
              </span>
            </div>
            <span className="text-[10px] font-extrabold tracking-widest uppercase text-[#F57C00] mt-0.5">
              S O L U T I O N S
            </span>
          </div>
        </div>
      )}
    </div>
  );
};
