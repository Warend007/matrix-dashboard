'use client';

import React, { useEffect, useState } from 'react';
import styled, { css, keyframes } from 'styled-components';
import { useMatrixTheme } from '../../hooks/useMatrixTheme';
import { MEDIA_QUERIES } from '../../styles/breakpoints';

export type TextVariant = 'primary' | 'secondary' | 'success' | 'warning' | 'error' | 'dim';
export type TextSize = 'xs' | 'small' | 'medium' | 'large' | 'xl' | 'xxl';

export interface GlowTextProps {
  children?: React.ReactNode;
  variant?: TextVariant;
  size?: TextSize;
  glow?: boolean;
  typing?: boolean;
  typingSpeed?: number;
  className?: string;
  style?: React.CSSProperties;
  as?: keyof React.JSX.IntrinsicElements;
}

const variantColors: Record<TextVariant, string> = {
  primary: '#00ff41',
  secondary: '#00d4ff',
  success: '#32ff32',
  warning: '#ff9500',
  error: '#ff1744',
  dim: 'rgba(0, 255, 65, 0.45)',
};

const fontSizes: Record<TextSize, { base: string; mobile: string }> = {
  xs: { base: '10px', mobile: '10px' },
  small: { base: '12px', mobile: '11px' },
  medium: { base: '14px', mobile: '13px' },
  large: { base: '18px', mobile: '16px' },
  xl: { base: '24px', mobile: '20px' },
  xxl: { base: '32px', mobile: '26px' },
};

const cursorBlink = keyframes`
  0%, 100% { opacity: 1; }
  50% { opacity: 0; }
`;

const StyledText = styled.span<{
  $color: string;
  $size: TextSize;
  $glow: boolean;
}>`
  font-family: 'Courier New', 'Monaco', monospace;
  color: ${({ $color }) => $color};
  font-size: ${({ $size }) => fontSizes[$size].base};
  line-height: 1.5;
  transition: color 0.3s ease;

  ${({ $glow, $color }) =>
    $glow &&
    css`
      text-shadow: 0 0 5px ${$color}aa, 0 0 10px ${$color}66, 0 0 20px ${$color}33;
    `}

  ${MEDIA_QUERIES.mobile} {
    font-size: ${({ $size }) => fontSizes[$size].mobile};
  }
`;

const Cursor = styled.span<{ $color: string }>`
  display: inline-block;
  margin-left: 2px;
  color: ${({ $color }) => $color};
  animation: ${cursorBlink} 0.8s step-end infinite;
`;

function useTypingEffect(text: string, speed: number, enabled: boolean): { displayed: string; done: boolean } {
  // displayed is built character-by-character exclusively from within the async interval
  const [displayed, setDisplayed] = useState('');

  useEffect(() => {
    if (!enabled) return;

    let currentIndex = 0;
    let stopped = false;

    function tick() {
      if (stopped) return;
      currentIndex += 1;
      setDisplayed(text.slice(0, currentIndex));
      if (currentIndex < text.length) {
        setTimeout(tick, speed);
      }
    }

    // First character fires after one delay — all setState calls are async
    const timerId = setTimeout(tick, speed);

    return () => {
      stopped = true;
      clearTimeout(timerId);
    };
  }, [text, speed, enabled]);

  if (!enabled) {
    return { displayed: text, done: true };
  }

  return { displayed, done: displayed.length >= text.length };
}

export const GlowText: React.FC<GlowTextProps> = ({
  children,
  variant = 'primary',
  size = 'medium',
  glow = true,
  typing = false,
  typingSpeed = 40,
  className,
  style,
  as = 'span',
}) => {
  // Participate in the single theme source of truth
  const _theme = useMatrixTheme();

  if (typing && typeof children !== 'string' && process.env.NODE_ENV === 'development') {
    console.warn(
      '[GlowText] The `typing` prop is set to true, but `children` is not a string. ' +
      'The typing animation will be disabled. Pass a string child to use the typing effect.'
    );
  }

  const color = variantColors[variant];
  const rawText = typeof children === 'string' ? children : '';
  const { displayed, done } = useTypingEffect(rawText, typingSpeed, typing && typeof children === 'string');

  const content = typing && typeof children === 'string' ? displayed : children;

  return (
    <StyledText
      as={as as React.ElementType}
      $color={color}
      $size={size}
      $glow={glow}
      className={className}
      style={style}
    >
      {content}
      {typing && !done && <Cursor $color={color}>▋</Cursor>}
    </StyledText>
  );
};

export default GlowText;
