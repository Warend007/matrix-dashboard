'use client';

import { MatrixCard } from '@/components/ui/MatrixCard';
import { NeonButton } from '@/components/ui/NeonButton';
import { StatusIndicator } from '@/components/ui/StatusIndicator';
import { GlowText } from '@/components/ui/GlowText';

export default function TestPage() {
  return (
    <div
      style={{
        minHeight: '100vh',
        background: '#0d1117',
        padding: '20px',
        display: 'grid',
        gap: '20px',
        gridTemplateColumns: 'repeat(auto-fit, minmax(300px, 1fr))',
      }}
    >
      {/* Basic card with all core components */}
      <MatrixCard title="System Status" subtitle="Matrix theme test" glowLevel="medium">
        <GlowText size="large" glow>Matrix Dashboard Online</GlowText>
        <div style={{ marginTop: '12px', display: 'flex', gap: '12px', flexWrap: 'wrap' }}>
          <StatusIndicator status="connected" label="API" />
          <StatusIndicator status="warning" label="Database" />
          <StatusIndicator status="error" label="Cache" />
          <StatusIndicator status="disconnected" label="Broker" />
        </div>
        <div style={{ marginTop: '12px', display: 'flex', gap: '8px', flexWrap: 'wrap' }}>
          <NeonButton variant="primary" size="small">Connect</NeonButton>
          <NeonButton variant="error" size="small">Stop</NeonButton>
          <NeonButton variant="warning" size="small">Reset</NeonButton>
        </div>
      </MatrixCard>

      {/* Typing animation card */}
      <MatrixCard title="Typing Demo" subtitle="Animation test" glowLevel="subtle">
        <GlowText size="medium" typing typingSpeed={35}>
          Initializing neural network pathways...
        </GlowText>
        <div style={{ marginTop: '16px' }}>
          <GlowText size="small" variant="secondary">Secondary color text</GlowText>
        </div>
        <div style={{ marginTop: '8px' }}>
          <GlowText size="small" variant="warning">Warning state text</GlowText>
        </div>
        <div style={{ marginTop: '8px' }}>
          <GlowText size="small" variant="error">Error state text</GlowText>
        </div>
        <div style={{ marginTop: '8px' }}>
          <GlowText size="small" variant="dim">Dim / secondary info</GlowText>
        </div>
      </MatrixCard>

      {/* Button variants */}
      <MatrixCard title="Button Variants" subtitle="All sizes and states" glowLevel="none">
        <div style={{ display: 'flex', flexDirection: 'column', gap: '12px' }}>
          <div style={{ display: 'flex', gap: '8px', flexWrap: 'wrap' }}>
            <NeonButton variant="primary" size="small">Primary SM</NeonButton>
            <NeonButton variant="secondary" size="small">Secondary SM</NeonButton>
            <NeonButton variant="success" size="small">Success SM</NeonButton>
          </div>
          <div style={{ display: 'flex', gap: '8px', flexWrap: 'wrap' }}>
            <NeonButton variant="primary" size="medium">Primary MD</NeonButton>
            <NeonButton variant="warning" size="medium">Warning MD</NeonButton>
            <NeonButton variant="error" size="medium">Error MD</NeonButton>
          </div>
          <div style={{ display: 'flex', gap: '8px', flexWrap: 'wrap' }}>
            <NeonButton variant="primary" size="large">Primary LG</NeonButton>
            <NeonButton variant="secondary" size="large" disabled>Disabled LG</NeonButton>
          </div>
        </div>
      </MatrixCard>

      {/* Expandable card */}
      <MatrixCard
        title="Expandable Panel"
        subtitle="Click to toggle"
        glowLevel="intense"
        expandable
        defaultExpanded={false}
      >
        <GlowText size="medium">Hidden content revealed!</GlowText>
        <div style={{ marginTop: '12px' }}>
          <StatusIndicator status="connected" label="All systems nominal" size="large" />
        </div>
      </MatrixCard>

      {/* Status indicator sizes */}
      <MatrixCard title="Status Sizes" subtitle="Small / Medium / Large">
        <div style={{ display: 'flex', flexDirection: 'column', gap: '10px' }}>
          <StatusIndicator status="connected" label="Connected (small)" size="small" />
          <StatusIndicator status="warning" label="Warning (medium)" size="medium" />
          <StatusIndicator status="error" label="Error (large)" size="large" />
          <StatusIndicator status="disconnected" label="Disconnected (no pulse)" size="medium" pulse={false} />
        </div>
      </MatrixCard>

      {/* Text size showcase */}
      <MatrixCard title="Text Sizes" subtitle="All GlowText variants">
        <div style={{ display: 'flex', flexDirection: 'column', gap: '6px' }}>
          <GlowText size="xxl">XXL Text</GlowText>
          <GlowText size="xl">XL Text</GlowText>
          <GlowText size="large">Large Text</GlowText>
          <GlowText size="medium">Medium Text</GlowText>
          <GlowText size="small">Small Text</GlowText>
          <GlowText size="xs">XS Text</GlowText>
        </div>
      </MatrixCard>
    </div>
  );
}
