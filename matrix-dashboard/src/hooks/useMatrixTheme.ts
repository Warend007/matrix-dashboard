import { useMemo } from 'react';

export interface MatrixTheme {
  colors: {
    background: string;
    surface: string;
    card: string;
    primary: string;
    secondary: string;
    success: string;
    warning: string;
    error: string;
    text: string;
    textSecondary: string;
    border: string;
    glow: string;
  };
  fonts: {
    primary: string;
    secondary: string;
  };
  effects: {
    glow: string;
    textGlow: string;
    borderGlow: string;
  };
  breakpoints: {
    mobile: string;
    tablet: string;
    desktop: string;
  };
}

export const useMatrixTheme = (): MatrixTheme => {
  return useMemo(() => ({
    colors: {
      background: '#0d1117',
      surface: '#1a1f2e',
      card: '#2d3748',
      primary: '#00ff41',
      secondary: '#00d4ff',
      success: '#32ff32',
      warning: '#ff9500',
      error: '#ff1744',
      text: '#00ff41',
      textSecondary: '#00d4ff',
      border: 'rgba(0, 212, 255, 0.3)',
      glow: 'rgba(0, 255, 65, 0.3)',
    },
    fonts: {
      primary: "'Courier New', 'Monaco', monospace",
      secondary: "'Inter', sans-serif",
    },
    effects: {
      glow: '0 0 10px rgba(0, 255, 65, 0.3), 0 0 20px rgba(0, 255, 65, 0.2), 0 0 30px rgba(0, 255, 65, 0.1)',
      textGlow: '0 0 5px currentColor, 0 0 10px currentColor, 0 0 15px currentColor',
      borderGlow: '0 0 5px rgba(0, 212, 255, 0.5), inset 0 0 5px rgba(0, 212, 255, 0.2)',
    },
    breakpoints: {
      mobile: '768px',
      tablet: '1024px',
      desktop: '1200px',
    },
  }), []);
};
