'use client';

import React, { useState } from 'react';
import styled, { keyframes, css } from 'styled-components';
import { useMatrixTheme } from '../../hooks/useMatrixTheme';
import { MEDIA_QUERIES } from '../../styles/breakpoints';

export type GlowLevel = 'none' | 'subtle' | 'medium' | 'intense';

export interface MatrixCardProps {
  title?: string;
  subtitle?: string;
  children?: React.ReactNode;
  glowLevel?: GlowLevel;
  expandable?: boolean;
  defaultExpanded?: boolean;
  className?: string;
  style?: React.CSSProperties;
}

const glowAnimation = keyframes`
  0%, 100% { box-shadow: 0 0 5px rgba(0, 212, 255, 0.2), 0 0 10px rgba(0, 212, 255, 0.1); }
  50% { box-shadow: 0 0 10px rgba(0, 212, 255, 0.4), 0 0 20px rgba(0, 212, 255, 0.2); }
`;

const sweepAnimation = keyframes`
  0% { left: -100%; }
  100% { left: 100%; }
`;

const glowStyles: Record<GlowLevel, ReturnType<typeof css>> = {
  none: css`box-shadow: none;`,
  subtle: css`box-shadow: 0 0 5px rgba(0, 212, 255, 0.15), 0 0 10px rgba(0, 212, 255, 0.08);`,
  medium: css`box-shadow: 0 0 10px rgba(0, 212, 255, 0.3), 0 0 20px rgba(0, 212, 255, 0.15); animation: ${glowAnimation} 3s ease-in-out infinite;`,
  intense: css`box-shadow: 0 0 15px rgba(0, 255, 65, 0.4), 0 0 30px rgba(0, 255, 65, 0.2), 0 0 45px rgba(0, 255, 65, 0.1); animation: ${glowAnimation} 2s ease-in-out infinite;`,
};

const CardWrapper = styled.div<{ $glowLevel: GlowLevel }>`
  position: relative;
  overflow: hidden;
  background: linear-gradient(135deg, #1a1f2e 0%, #2d3748 100%);
  border: 1px solid rgba(0, 212, 255, 0.3);
  border-radius: 8px;
  transition: border-color 0.3s ease, transform 0.2s ease;

  ${({ $glowLevel }) => glowStyles[$glowLevel]}

  &:hover {
    border-color: rgba(0, 212, 255, 0.6);
    transform: translateY(-2px);

    &::after {
      animation: ${sweepAnimation} 0.6s ease-in-out;
    }
  }

  &::after {
    content: '';
    position: absolute;
    top: 0;
    left: -100%;
    width: 60%;
    height: 100%;
    background: linear-gradient(
      90deg,
      transparent,
      rgba(0, 212, 255, 0.06),
      transparent
    );
    pointer-events: none;
  }

  ${MEDIA_QUERIES.mobile} {
    border-radius: 6px;
  }
`;

const CardHeader = styled.div`
  display: flex;
  align-items: center;
  justify-content: space-between;
  padding: 16px 20px 12px;
  border-bottom: 1px solid rgba(0, 212, 255, 0.15);

  ${MEDIA_QUERIES.mobile} {
    padding: 12px 16px 10px;
  }
`;

const HeaderLeft = styled.div`
  display: flex;
  flex-direction: column;
  gap: 2px;
`;

const CardTitle = styled.h3`
  margin: 0;
  font-family: 'Courier New', 'Monaco', monospace;
  font-size: 14px;
  font-weight: 700;
  color: #00ff41;
  text-transform: uppercase;
  letter-spacing: 1.5px;
  text-shadow: 0 0 8px rgba(0, 255, 65, 0.5);

  ${MEDIA_QUERIES.mobile} {
    font-size: 12px;
    letter-spacing: 1px;
  }
`;

const CardSubtitle = styled.p`
  margin: 0;
  font-family: 'Courier New', 'Monaco', monospace;
  font-size: 11px;
  color: rgba(0, 212, 255, 0.7);
  letter-spacing: 0.5px;

  ${MEDIA_QUERIES.mobile} {
    font-size: 10px;
  }
`;

const ExpandButton = styled.button`
  background: none;
  border: 1px solid rgba(0, 212, 255, 0.3);
  border-radius: 4px;
  color: #00d4ff;
  font-family: 'Courier New', monospace;
  font-size: 12px;
  padding: 4px 10px;
  cursor: pointer;
  transition: all 0.2s ease;
  flex-shrink: 0;

  &:hover {
    background: rgba(0, 212, 255, 0.1);
    border-color: rgba(0, 212, 255, 0.6);
    box-shadow: 0 0 8px rgba(0, 212, 255, 0.3);
  }

  &:active {
    transform: scale(0.96);
  }

  ${MEDIA_QUERIES.mobile} {
    padding: 4px 8px;
    font-size: 11px;
    min-height: 32px;
  }
`;

const CardBody = styled.div<{ $visible: boolean }>`
  padding: 16px 20px;
  display: ${({ $visible }) => ($visible ? 'block' : 'none')};

  ${MEDIA_QUERIES.mobile} {
    padding: 12px 16px;
  }
`;

const CornerAccent = styled.div`
  position: absolute;
  width: 12px;
  height: 12px;
  pointer-events: none;

  &.top-left {
    top: 0;
    left: 0;
    border-top: 2px solid #00d4ff;
    border-left: 2px solid #00d4ff;
    border-top-left-radius: 8px;
  }

  &.top-right {
    top: 0;
    right: 0;
    border-top: 2px solid #00d4ff;
    border-right: 2px solid #00d4ff;
    border-top-right-radius: 8px;
  }

  &.bottom-left {
    bottom: 0;
    left: 0;
    border-bottom: 2px solid #00d4ff;
    border-left: 2px solid #00d4ff;
    border-bottom-left-radius: 8px;
  }

  &.bottom-right {
    bottom: 0;
    right: 0;
    border-bottom: 2px solid #00d4ff;
    border-right: 2px solid #00d4ff;
    border-bottom-right-radius: 8px;
  }
`;

export const MatrixCard: React.FC<MatrixCardProps> = ({
  title,
  subtitle,
  children,
  glowLevel = 'subtle',
  expandable = false,
  defaultExpanded = true,
  className,
  style,
}) => {
  const [expanded, setExpanded] = useState(defaultExpanded);
  // Consume the theme hook so components participate in the single source of truth.
  // The resolved theme values are available here for any future dynamic styling needs.
  const _theme = useMatrixTheme();

  const showBody = !expandable || expanded;
  const bodyId = title ? `matrix-card-body-${title.replace(/\s+/g, '-').toLowerCase()}` : undefined;

  return (
    <CardWrapper $glowLevel={glowLevel} className={className} style={style}>
      <CornerAccent className="top-left" />
      <CornerAccent className="top-right" />
      <CornerAccent className="bottom-left" />
      <CornerAccent className="bottom-right" />

      {(title || subtitle || expandable) && (
        <CardHeader>
          <HeaderLeft>
            {title && <CardTitle>{title}</CardTitle>}
            {subtitle && <CardSubtitle>{subtitle}</CardSubtitle>}
          </HeaderLeft>
          {expandable && (
            <ExpandButton
              onClick={() => setExpanded(!expanded)}
              aria-expanded={expanded}
              aria-controls={bodyId}
            >
              {expanded ? '[ − ]' : '[ + ]'}
            </ExpandButton>
          )}
        </CardHeader>
      )}

      <CardBody $visible={showBody} id={bodyId}>{children}</CardBody>
    </CardWrapper>
  );
};

export default MatrixCard;
