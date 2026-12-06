type BrandMarkProps = {
  size?: number
}

export function BrandMark({ size = 28 }: BrandMarkProps) {
  return (
    <svg
      width={size}
      height={size}
      viewBox="0 0 40 40"
      fill="none"
      aria-hidden="true"
    >
      <g
        stroke="currentColor"
        strokeWidth="1.8"
        strokeLinecap="round"
      >
        <path d="M20 5 L35 20 L20 35 L5 20 Z" />
        <path d="M5 20 H35 M20 5 V35" />
      </g>

      {[
        [20, 5],
        [35, 20],
        [20, 35],
        [5, 20],
        [20, 20],
      ].map(([x, y]) => (
        <circle
          key={`${x}-${y}`}
          cx={x}
          cy={y}
          r="3.2"
          fill="var(--surface)"
          stroke="currentColor"
          strokeWidth="1.8"
        />
      ))}
    </svg>
  )
}