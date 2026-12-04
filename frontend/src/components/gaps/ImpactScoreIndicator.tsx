import React from 'react';

interface ImpactScoreIndicatorProps {
  score: number;
  className?: string;
}

/**
 * Clamp score to 0.0–1.0 range defensively before rendering.
 */
function clampScore(value: number): number {
  if (typeof value !== 'number' || isNaN(value)) return 0;
  const normalized = value > 1 ? value / 100 : value;
  return Math.max(0, Math.min(1, normalized));
}

function getImpactConfig(score: number): {
  label: string;
  color: string;
  textColor: string;
  glowColor: string;
} {
  if (score >= 0.8) {
    return {
      label: 'Critical',
      color: '#ef4444',
      textColor: 'text-rose-400',
      glowColor: 'rgba(239, 68, 68, 0.2)',
    };
  }
  if (score >= 0.6) {
    return {
      label: 'High',
      color: '#f97316',
      textColor: 'text-orange-400',
      glowColor: 'rgba(249, 115, 22, 0.2)',
    };
  }
  if (score >= 0.4) {
    return {
      label: 'Moderate',
      color: '#f59e0b',
      textColor: 'text-amber-400',
      glowColor: 'rgba(245, 158, 11, 0.2)',
    };
  }
  return {
    label: 'Low',
    color: '#64748b',
    textColor: 'text-slate-400',
    glowColor: 'rgba(100, 116, 139, 0.2)',
  };
}

export const ImpactScoreIndicator: React.FC<ImpactScoreIndicatorProps> = ({
  score,
  className = '',
}) => {
  const clamped = clampScore(score);
  const config = getImpactConfig(clamped);
  const percent = Math.round(clamped * 100);

  // SVG circular ring params
  const size = 36;
  const strokeWidth = 3;
  const radius = (size - strokeWidth) / 2;
  const circumference = 2 * Math.PI * radius;
  const dashOffset = circumference * (1 - clamped);

  return (
    <div className={`flex items-center gap-2 ${className}`} title={`${config.label} Impact: ${percent}%`}>
      <div className="relative" style={{ width: size, height: size }}>
        <svg width={size} height={size} className="-rotate-90">
          {/* Background ring */}
          <circle
            cx={size / 2}
            cy={size / 2}
            r={radius}
            fill="none"
            stroke="rgba(51, 65, 85, 0.4)"
            strokeWidth={strokeWidth}
          />
          {/* Foreground ring with animated fill */}
          <circle
            cx={size / 2}
            cy={size / 2}
            r={radius}
            fill="none"
            stroke={config.color}
            strokeWidth={strokeWidth}
            strokeLinecap="round"
            strokeDasharray={circumference}
            strokeDashoffset={dashOffset}
            style={{
              transition: 'stroke-dashoffset 0.8s cubic-bezier(0.4, 0, 0.2, 1)',
              filter: `drop-shadow(0 0 4px ${config.glowColor})`,
            }}
          />
        </svg>
        {/* Center text */}
        <div className="absolute inset-0 flex items-center justify-center">
          <span className={`text-[10px] font-bold tabular-nums ${config.textColor}`}>
            {percent}
          </span>
        </div>
      </div>
      <span className={`text-[10px] font-semibold uppercase tracking-wide ${config.textColor}`}>
        {config.label}
      </span>
    </div>
  );
};
