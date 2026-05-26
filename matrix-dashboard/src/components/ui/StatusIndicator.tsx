'use client';

import React from 'react';
import styled, { keyframes, css } from 'styled-components';
import { useMatrixTheme } from '../../hooks/useMatrixTheme';

export type StatusType = 'connected' | 'disconnected' | 'warning' | 'error';
export type IndicatorSize = 'small' | 'medium' | 'large';

export interface StatusIndicatorProps {
  status: StatusType;
  label?: string;
  pulse?: boolean;
  size?: IndicatorSize;
  className?: string;
  style?: React.CSSProperties;
}

const statusConfig: Record<StatusType, { color: string; label: string }> = {
  connected: { color: '#32ff32', label: 'Connected' },
  disconnected: { color: '#4a5568', label: 'Disconnected' },
  warning: { color: '#ff9500', label: 'Warning' },
  error: { color: '#ff1744', label: 'Error' },
};

const dotSizes: Record<IndicatorSize, string> = {
  small: '8px',
  medium: '10px',
  large: '14px',
};

const fontSizes: Record<IndicatorSize, string> = {
  small: '10px',
  medium: '12px',
  large: '14px',
};

const pulseAnimation = (color: string) => keyframes`
  0% {
    box-shadow: 0 0 0 0 ${color}88;
    transform: scale(1);
  }
  50% {
    transform: scale(1.1);
  }
  70% {
    box-shadow: 0 0 0 6px ${color}00;
  }
  100% {
    box-shadow: 0 0 0 0 ${color}00;
    transform: scale(1);
  }
`;

const Wrapper = styled.div`
  display: inline-flex;
  align-items: center;
  gap: 6px;
`;

const Dot = styled.span<{
  $color: string;
  $size: IndicatorSize;
  $pulse: boolean;
}>`
  display: inline-block;
  border-radius: 50%;
  flex-shrink: 0;
  background-color: ${({ $color }) => $color};
  width: ${({ $size }) => dotSizes[$size]};
  height: ${({ $size }) => dotSizes[$size]};
  box-shadow: 0 0 4px ${({ $color }) => $color}88;
  transition: background-color 0.3s ease;

  ${({ $pulse, $color }) =>
    $pulse &&
    css`
      animation: ${pulseAnimation($color)} 1.8s ease-out infinite;
    `}
`;

const Label = styled.span<{ $color: string; $size: IndicatorSize }>`
  font-family: 'Courier New', 'Monaco', monospace;
  font-size: ${({ $size }) => fontSizes[$size]};
  color: ${({ $color }) => $color};
  text-shadow: 0 0 4px ${({ $color }) => $color}66;
  letter-spacing: 0.5px;
  white-space: nowrap;
`;

export const StatusIndicator: React.FC<StatusIndicatorProps> = ({
  status,
  label,
  pulse = true,
  size = 'medium',
  className,
  style,
}) => {
  // Participate in the single theme source of truth
  const _theme = useMatrixTheme();

  const config = statusConfig[status];
  const displayLabel = label ?? config.label;

  return (
    <Wrapper className={className} style={style}>
      <Dot $color={config.color} $size={size} $pulse={pulse && status !== 'disconnected'} />
      <Label $color={config.color} $size={size}>
        {displayLabel}
      </Label>
    </Wrapper>
  );
};

export default StatusIndicator;
