export function BrandMark({ size = 32, className }: { size?: number; className?: string }) {
  return (
    <svg
      xmlns="http://www.w3.org/2000/svg"
      viewBox="0 0 64 64"
      width={size}
      height={size}
      fill="none"
      role="img"
      aria-label="SynapseTranslate logo"
      className={className}
    >
      <defs>
        <linearGradient id="syn_tile" x1="4" y1="2" x2="60" y2="62" gradientUnits="userSpaceOnUse">
          <stop offset="0%" stopColor="#EB6E1F" />
          <stop offset="100%" stopColor="#B8490A" />
        </linearGradient>
      </defs>

      {/* Saffron editorial squircle tile */}
      <rect x="2" y="2" width="60" height="60" rx="15" fill="url(#syn_tile)" />
      <rect
        x="3"
        y="3"
        width="58"
        height="58"
        rx="14"
        stroke="#FFFDF9"
        strokeOpacity="0.22"
        strokeWidth="1.5"
      />

      {/* Left curly brace `{` */}
      <path
        d="M17.5 16.5C14.2 16.5 13 18.2 13 21.5V27.2C13 29.8 11.7 31.3 9.2 32C11.7 32.7 13 34.2 13 36.8V42.5C13 45.8 14.2 47.5 17.5 47.5"
        stroke="#FFFDF9"
        strokeOpacity="0.92"
        strokeWidth="3.6"
        strokeLinecap="round"
        strokeLinejoin="round"
      />

      {/* Right curly brace `}` */}
      <path
        d="M46.5 16.5C49.8 16.5 51 18.2 51 21.5V27.2C51 29.8 52.3 31.3 54.8 32C52.3 32.7 51 34.2 51 36.8V42.5C51 45.8 49.8 47.5 46.5 47.5"
        stroke="#FFFDF9"
        strokeOpacity="0.92"
        strokeWidth="3.6"
        strokeLinecap="round"
        strokeLinejoin="round"
      />

      {/* Devanagari अ glyph */}
      <text
        x="32"
        y="42.5"
        textAnchor="middle"
        fill="#FFFDF9"
        fontFamily="'Noto Sans Devanagari', 'Nirmala UI', 'Mangal', sans-serif"
        fontSize="30"
        fontWeight="700"
      >
        अ
      </text>
    </svg>
  );
}
