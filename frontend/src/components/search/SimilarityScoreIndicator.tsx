import React from 'react';

interface SimilarityScoreIndicatorProps {
  score: number;
  className?: string;
}

/**
 * Defensively clamp score to 0.0–1.0 range.
 */
function clampScore(value: number): number {
  if (typeof value !== 'number' || isNaN(value)) return 0;
  return Math.max(0, Math.min(1, value));
}

function getRelevanceConfig(score: number): {
  label: string;
  color: string;
  textColor: string;
  glowColor: string;
} {
  if (score >= 0.7) {
    return {
      label: 'High',
      color: '#10b981',
      textColor: 'text-emerald-400',
      glowColor: 'rgba(16, 185, 129, 0.2)',
    };
  }
  if (score >= 0.4) {
    return {
      label: 'Medium',
      color: '#6366f1',
      textColor: 'text-indigo-400',
      glowColor: 'rgba(99, 102, 241, 0.2)',
    };
  }
  return {
    label: 'Low',
    color: '#64748b',
    textColor: 'text-slate-400',
    glowColor: 'rgba(100, 116, 139, 0.2)',
  };
}

export const SimilarityScoreIndicator: React.FC<SimilarityScoreIndicatorProps> = ({
  score,
  className = '',
}) => {
  const clamped = clampScore(score);
  const config = getRelevanceConfig(clamped);
  const percent = Math.round(clamped * 100);

  // SVG circular ring params
  const size = 36;
  const strokeWidth = 3;
  const radius = (size - strokeWidth) / 2;
  const circumference = 2 * Math.PI * radius;
  const dashOffset = circumference * (1 - clamped);

  return (
    <div className={`flex items-center gap-2 ${className}`} title={`${config.label} Relevance: ${percent}%`}>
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
