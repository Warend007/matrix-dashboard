'use client';

import React from 'react';
import styled, { css, keyframes } from 'styled-components';
import { MEDIA_QUERIES } from '../../styles/breakpoints';

export type ButtonVariant = 'primary' | 'secondary' | 'success' | 'warning' | 'error';
export type ButtonSize = 'small' | 'medium' | 'large';

export interface NeonButtonProps {
  variant?: ButtonVariant;
  size?: ButtonSize;
  disabled?: boolean;
  onClick?: (e: React.MouseEvent<HTMLButtonElement>) => void;
  children?: React.ReactNode;
  type?: 'button' | 'submit' | 'reset';
  className?: string;
  style?: React.CSSProperties;
}

const variantColors: Record<ButtonVariant, { color: string; glow: string; hoverBg: string }> = {
  primary: {
    color: '#00ff41',
    glow: 'rgba(0, 255, 65, 0.5)',
    hoverBg: 'rgba(0, 255, 65, 0.1)',
  },
  secondary: {
    color: '#00d4ff',
    glow: 'rgba(0, 212, 255, 0.5)',
    hoverBg: 'rgba(0, 212, 255, 0.1)',
  },
  success: {
    color: '#32ff32',
    glow: 'rgba(50, 255, 50, 0.5)',
    hoverBg: 'rgba(50, 255, 50, 0.1)',
  },
  warning: {
    color: '#ff9500',
    glow: 'rgba(255, 149, 0, 0.5)',
    hoverBg: 'rgba(255, 149, 0, 0.1)',
  },
  error: {
    color: '#ff1744',
    glow: 'rgba(255, 23, 68, 0.5)',
    hoverBg: 'rgba(255, 23, 68, 0.1)',
  },
};

const sizeStyles: Record<ButtonSize, ReturnType<typeof css>> = {
  small: css`
    font-size: 11px;
    padding: 6px 14px;
    letter-spacing: 1px;
    min-height: 32px;

    ${MEDIA_QUERIES.mobile} {
      min-height: 36px;
      padding: 8px 16px;
    }
  `,
  medium: css`
    font-size: 13px;
    padding: 10px 20px;
    letter-spacing: 1.5px;
    min-height: 40px;

    ${MEDIA_QUERIES.mobile} {
      min-height: 44px;
      padding: 12px 20px;
    }
  `,
  large: css`
    font-size: 15px;
    padding: 14px 28px;
    letter-spacing: 2px;
    min-height: 48px;

    ${MEDIA_QUERIES.mobile} {
      min-height: 52px;
      padding: 14px 24px;
    }
  `,
};

// Pre-generated at module scope — avoids creating new keyframes objects on every render
const glowPulsePrimary = keyframes`
  0%, 100% { box-shadow: 0 0 5px rgba(0, 255, 65, 0.5), 0 0 10px rgba(0, 255, 65, 0.5); }
  50% { box-shadow: 0 0 10px rgba(0, 255, 65, 0.5), 0 0 20px rgba(0, 255, 65, 0.5), 0 0 30px rgba(0, 255, 65, 0.5); }
`;
const glowPulseSecondary = keyframes`
  0%, 100% { box-shadow: 0 0 5px rgba(0, 212, 255, 0.5), 0 0 10px rgba(0, 212, 255, 0.5); }
  50% { box-shadow: 0 0 10px rgba(0, 212, 255, 0.5), 0 0 20px rgba(0, 212, 255, 0.5), 0 0 30px rgba(0, 212, 255, 0.5); }
`;
const glowPulseSuccess = keyframes`
  0%, 100% { box-shadow: 0 0 5px rgba(50, 255, 50, 0.5), 0 0 10px rgba(50, 255, 50, 0.5); }
  50% { box-shadow: 0 0 10px rgba(50, 255, 50, 0.5), 0 0 20px rgba(50, 255, 50, 0.5), 0 0 30px rgba(50, 255, 50, 0.5); }
`;
const glowPulseWarning = keyframes`
  0%, 100% { box-shadow: 0 0 5px rgba(255, 149, 0, 0.5), 0 0 10px rgba(255, 149, 0, 0.5); }
  50% { box-shadow: 0 0 10px rgba(255, 149, 0, 0.5), 0 0 20px rgba(255, 149, 0, 0.5), 0 0 30px rgba(255, 149, 0, 0.5); }
`;
const glowPulseError = keyframes`
  0%, 100% { box-shadow: 0 0 5px rgba(255, 23, 68, 0.5), 0 0 10px rgba(255, 23, 68, 0.5); }
  50% { box-shadow: 0 0 10px rgba(255, 23, 68, 0.5), 0 0 20px rgba(255, 23, 68, 0.5), 0 0 30px rgba(255, 23, 68, 0.5); }
`;

const glowPulseByVariant: Record<ButtonVariant, ReturnType<typeof keyframes>> = {
  primary: glowPulsePrimary,
  secondary: glowPulseSecondary,
  success: glowPulseSuccess,
  warning: glowPulseWarning,
  error: glowPulseError,
};

const StyledButton = styled.button<{
  $variant: ButtonVariant;
  $size: ButtonSize;
  $glowPulse: ReturnType<typeof keyframes>;
}>`
  position: relative;
  overflow: hidden;
  display: inline-flex;
  align-items: center;
  justify-content: center;
  gap: 6px;
  background: rgba(0, 0, 0, 0.4);
  border-radius: 4px;
  font-family: 'Courier New', 'Monaco', monospace;
  font-weight: 700;
  text-transform: uppercase;
  cursor: pointer;
  transition: all 0.2s ease;
  white-space: nowrap;
  -webkit-tap-highlight-color: transparent;

  ${({ $variant, $glowPulse }) => {
    const v = variantColors[$variant];
    return css`
      color: ${v.color};
      border: 1px solid ${v.color};
      box-shadow: 0 0 6px ${v.glow}88;

      &:hover:not(:disabled) {
        background: ${v.hoverBg};
        box-shadow: 0 0 10px ${v.glow}, 0 0 20px ${v.glow}66;
        transform: translateY(-1px);
        animation: ${$glowPulse} 1.5s ease-in-out infinite;
      }

      &:active:not(:disabled) {
        transform: translateY(0) scale(0.97);
        animation: none;
      }

      &::before {
        content: '';
        position: absolute;
        inset: 0;
        background: linear-gradient(135deg, ${v.hoverBg}, transparent);
        opacity: 0;
        transition: opacity 0.2s ease;
      }

      &:hover:not(:disabled)::before {
        opacity: 1;
      }
    `;
  }}

  ${({ $size }) => sizeStyles[$size]}

  &:disabled {
    opacity: 0.35;
    cursor: not-allowed;
    filter: grayscale(40%);
    transform: none !important;
    animation: none !important;
  }
`;

export const NeonButton: React.FC<NeonButtonProps> = ({
  variant = 'primary',
  size = 'medium',
  disabled = false,
  onClick,
  children,
  type = 'button',
  className,
  style,
}) => {
  return (
    <StyledButton
      $variant={variant}
      $size={size}
      $glowPulse={glowPulseByVariant[variant]}
      disabled={disabled}
      onClick={onClick}
      type={type}
      className={className}
      style={style}
    >
      {children}
    </StyledButton>
  );
};

export default NeonButton;
