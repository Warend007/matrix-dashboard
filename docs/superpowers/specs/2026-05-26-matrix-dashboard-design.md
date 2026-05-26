# Matrix Pro Dashboard Design Specification

**Date:** 2026-05-26
**Project:** Matrix Pro Real-time Trading Command Center
**Type:** All-in-one cyberpunk-themed trading dashboard
**Team:** Small team (3-4 users)

## Overview

The Matrix Pro Dashboard is a comprehensive real-time trading command center designed for monitoring the Matrix Pro algorithmic trading system. It provides live position tracking, AI Council insights, strategy performance analytics, and system health monitoring in a cyberpunk-themed interface optimized for both desktop and mobile use.

## Requirements Summary

### Functional Requirements
- **All-in-one command center** with comprehensive trading oversight
- **Real-time data** with sub-second updates via WebSocket
- **Mobile-responsive** web interface for monitoring from anywhere
- **Small team focused** (3-4 concurrent users)
- **Professional trading features** with industry-standard charts
- **Matrix cyberpunk aesthetic** with neon themes and terminal styling

### Technical Requirements
- **Hybrid data integration** (real-time streams + API calls)
- **Professional tech stack** (Next.js + TradingView + Socket.io + Styled Components)
- **Extended server architecture** building on existing `live_matrix_server.py`
- **Direct database integration** with Matrix Pro Redis/Postgres
- **Mobile-first responsive design** with touch-friendly interfaces

## Architecture

### System Overview
```
Matrix Pro Engine → Redis/Postgres ← Matrix Dashboard Server → WebSocket → Dashboard Frontend
                                  ↗ REST API ↗
```

### Data Flow Strategy
**Real-time Data (WebSocket):**
- Position updates (entries/exits)
- Live PnL calculations
- Strategy signals (LONG/SHORT/HOLD)
- Risk alerts and notifications
- Market data (prices, volume, volatility)

**Historical Data (REST API):**
- Strategy performance metrics
- Trade history and analytics
- Configuration data
- User management

### State Management
```
Dashboard State
├── Real-time Data (WebSocket)
│   ├── positions: { [strategy]: { entry, pnl, status } }
│   ├── marketData: { [ticker]: { price, volume, change } }
│   └── signals: { [strategy]: { direction, strength, reason } }
├── Historical Data (API)
│   ├── performance: { charts, metrics, comparisons }
│   └── trades: { history, analytics }
└── UI State
    ├── selectedSection: string
    ├── timeframe: string
    └── filters: object
```

## User Interface Design

### Layout Structure

**Desktop Layout (1200px+):**
- Header bar with Matrix logo, system status, user menu, market hours
- Main 3x3 grid with nine dashboard sections
- Footer ticker with scrolling price feed (MSTR, AGQ, BTC)

**Tablet Layout (768px-1199px):**
- 2-column responsive grid
- Collapsible sidebar navigation
- Touch-optimized controls

**Mobile Layout (< 768px):**
- Single column with swipeable section cards
- Bottom navigation with icon-based quick access
- Pull-to-refresh for manual updates

### Navigation Strategy
- **Section tabs** - Click any grid section to expand fullscreen
- **Quick actions** - Floating action button for emergency stops
- **Breadcrumbs** - Clear location awareness
- **Consistent headers** - Section name, last update time, expand/collapse

### Dashboard Sections (3x3 Grid)

#### Row 1: Live Trading Status
1. **🎯 Live Positions**
   - Active position cards with strategy name, ticker, entry price
   - Current PnL with color coding (green profit, red loss)
   - Position size, direction (LONG/SHORT), time in trade
   - Exit conditions (TP/SL levels)

2. **📊 Market Overview**
   - Real-time price widgets (MSTR, AGQ, BTC) with % change
   - Market regime indicator (RANGING/TRENDING/VOLATILE)
   - Fear & Greed Index display
   - Market hours countdown

3. **⚡ Strategy Signals**
   - Live signal feed from active strategies
   - Signal strength meter (0-100) with visual intensity
   - Strategy reasoning display
   - Recent LONG/SHORT/HOLD decisions

#### Row 2: Performance & Risk
4. **💰 PnL Summary**
   - Daily/weekly/monthly P&L charts
   - Win rate and total trades counter
   - Best/worst performing strategies today
   - Overall portfolio performance metrics

5. **🛡️ Risk Monitor**
   - Portfolio heat map showing position sizes by ticker
   - Current drawdown vs maximum allowed limits
   - Leverage and margin utilization meters
   - Risk alerts and warnings

6. **🤖 AI Council**
   - Live conviction scores from DeepSeek/Gemini/Claude (0-100)
   - Recent AI reasoning snippets and disagreements
   - Council voting history and accuracy tracking
   - Multi-model decision insights

#### Row 3: Analytics & System
7. **📈 Strategy Performance**
   - Performance leaderboard (Sharpe ratio, win rate, total PnL)
   - Strategy category breakdown (core/momentum/advanced)
   - Cooldown status indicators for each strategy
   - Historical performance trends

8. **🧬 Evolution Metrics**
   - Current generation numbers for each strategy
   - Recent mutations and performance impact
   - Kill/create events from evolution engine
   - Bot optimization statistics

9. **⚙️ System Health**
   - WebSocket connection status and latency
   - Database and Redis performance metrics
   - API response times and error rates
   - Infrastructure monitoring

## Visual Design System

### Matrix Theme Color Palette
```
Primary Colors:
├── Matrix Green: #00ff41 (profits, long positions, success)
├── Electric Blue: #00d4ff (neutral data, charts, borders)
├── Warning Amber: #ff9500 (alerts, pending states)
├── Danger Red: #ff1744 (losses, short positions, errors)
└── Deep Black: #0d1117 (primary background)

Supporting Shades:
├── Dark Gray: #1a1f2e (section backgrounds)
├── Lighter Gray: #2d3748 (card backgrounds)
├── Neon Glow: rgba(0,255,65,0.3) (hover effects)
└── Subtle Grid: rgba(0,212,255,0.1) (borders, dividers)
```

### Typography & Effects
- **Primary Font:** `'Courier New', 'Monaco', monospace` (terminal feel)
- **Secondary Font:** `'Inter', sans-serif` (data readability)
- **Glow Effects:** Text-shadow on key metrics and headers
- **Scan Lines:** Subtle CSS animation overlay for CRT monitor feel
- **Typing Animation:** Number counters that "type" new values

### Visual Patterns
**Cards & Containers:**
- Dark backgrounds with subtle neon borders
- Rounded corners with inner glow effects
- Hover states add outer glow and slight scale
- Active/profitable positions get enhanced green glow

**Interactive Elements:**
- Glass-morphism buttons with neon borders
- Sliding dropdown animations with terminal selections
- Full-screen modal overlays with matrix rain background
- Animated loading states with terminal cursor effects

**Responsive Adaptations:**
- Mobile: Larger touch targets, simplified effects (performance)
- Desktop: Full visual effects, hover animations, particle backgrounds
- High-DPI: Crisp neon effects optimized for retina displays

## Technical Implementation

### Technology Stack
- **Frontend:** Next.js 16 with TypeScript
- **Styling:** Styled Components for theming + Matrix effects
- **Charts:** TradingView Lightweight Charts (industry standard)
- **Real-time:** Socket.io for WebSocket connections
- **State:** React Query (API) + Zustand (WebSocket state)
- **Deployment:** Vercel with custom domain

### Component Architecture
```
src/
├── components/
│   ├── dashboard/                 # Nine dashboard sections
│   │   ├── LivePositions.tsx
│   │   ├── MarketOverview.tsx
│   │   ├── StrategySignals.tsx
│   │   ├── PnLSummary.tsx
│   │   ├── RiskMonitor.tsx
│   │   ├── AICouncil.tsx
│   │   ├── StrategyPerformance.tsx
│   │   ├── EvolutionMetrics.tsx
│   │   └── SystemHealth.tsx
│   ├── ui/                        # Reusable Matrix-themed components
│   │   ├── MatrixCard.tsx
│   │   ├── NeonButton.tsx
│   │   ├── GlowText.tsx
│   │   └── StatusIndicator.tsx
│   └── charts/                    # Trading visualizations
│       ├── TradingViewChart.tsx
│       ├── PnLChart.tsx
│       └── PerformanceChart.tsx
├── hooks/
│   ├── useWebSocket.ts           # Real-time connection management
│   ├── useMatrixTheme.ts         # Theme system
│   └── useTradeData.ts           # Trading data state
├── services/
│   ├── websocketService.ts       # Socket.io client
│   ├── apiService.ts             # REST API calls
│   └── matrixProIntegration.ts   # Matrix Pro bridge
└── styles/
    ├── globals.css               # Matrix theme variables
    ├── matrix-effects.css        # Animations and glows
    └── responsive.css            # Mobile adaptations
```

### Backend Integration

**Extend Existing Infrastructure:**
Transform `live_matrix_server.py` → `matrix_dashboard_server.py`

**New WebSocket Endpoints:**
```python
# Real-time dashboard events
@socketio.on('subscribe_positions')
@socketio.on('subscribe_signals')
@socketio.on('subscribe_market_data')
@socketio.on('subscribe_risk_alerts')
```

**New REST API Endpoints:**
```python
# Historical and configuration data
GET /api/dashboard/positions          # Current portfolio state
GET /api/dashboard/performance/:days  # Historical performance
GET /api/dashboard/strategies/status  # Strategy states
GET /api/dashboard/ai-council/recent  # Recent AI decisions
GET /api/dashboard/risk/metrics       # Risk calculations
POST /api/dashboard/emergency-stop    # Panic button
```

**Database Integration:**
- Direct connection to Matrix Pro Redis/Postgres
- Read-only access for safety (dashboard won't modify trading state)
- Optimized queries for real-time performance

### Connection Management
- **Auto-reconnection:** Socket.io handles network drops gracefully
- **Fallback polling:** API polling every 5 seconds if WebSocket fails
- **Status indicator:** Always-visible connection dot (green/yellow/red)
- **Offline mode:** Cache last known state, show warning overlay

## Development Plan

### Phase 1: Foundation (Week 1)
1. Set up Next.js project with TypeScript and Matrix theme system
2. Implement responsive grid layout and navigation
3. Create base Matrix-themed UI components (cards, buttons, indicators)
4. Extend `live_matrix_server.py` with WebSocket and API endpoints

### Phase 2: Core Sections (Week 2)
1. **Live Positions** - Most critical for active trading
2. **Market Overview** - Essential market context
3. **PnL Summary** - Key performance metrics
4. **Risk Monitor** - Safety and exposure tracking

### Phase 3: Advanced Features (Week 3)
1. **Strategy Signals** - Live strategy recommendations
2. **AI Council** - Multi-model decision insights (requires AI Council implementation)
3. **Strategy Performance** - Historical analytics and leaderboards
4. **System Health** - Technical monitoring

### Phase 4: Polish & Optimization (Week 4)
1. **Evolution Metrics** - Bot optimization statistics
2. Mobile responsiveness fine-tuning and touch optimization
3. Performance optimization and caching strategies
4. Team user testing, feedback integration, and deployment

### Deployment Strategy
- **Development:** Local dev server with hot reload and live data
- **Staging:** Vercel preview deployment for team testing
- **Production:** Vercel deployment with custom domain and SSL

## Success Criteria

### Functional Success
- ✅ Real-time position and PnL updates with sub-second latency
- ✅ Comprehensive view of all trading operations in single interface
- ✅ Mobile accessibility for monitoring from anywhere
- ✅ Professional-grade charts and analytics
- ✅ Team collaboration features for shared monitoring

### Technical Success
- ✅ 99.9% uptime during trading hours
- ✅ WebSocket reconnection within 5 seconds of network issues
- ✅ Page load times under 3 seconds on mobile
- ✅ Responsive design across all device sizes
- ✅ Safe integration without affecting trading engine performance

### User Experience Success
- ✅ Intuitive navigation requiring minimal training
- ✅ Matrix aesthetic that feels engaging and professional
- ✅ Quick access to critical trading actions and information
- ✅ Effective alerts and notifications for important events
- ✅ Smooth real-time updates without performance degradation

## Risk Considerations

### Technical Risks
- **WebSocket reliability:** Mitigated by fallback polling and auto-reconnection
- **Performance with real-time updates:** Addressed through optimized state management
- **Mobile performance:** Simplified effects and efficient rendering
- **Integration complexity:** Minimized by extending existing server vs. rebuilding

### Business Risks
- **Trading interruption:** Dashboard is read-only, cannot affect core engine
- **Data consistency:** Direct database access ensures accurate state
- **Team adoption:** User testing and iterative feedback during development
- **Maintenance burden:** Clean architecture separates concerns effectively

## Future Enhancements

### Near-term (1-3 months)
- Advanced charting with custom technical indicators
- Team collaboration features (shared annotations, alerts)
- Historical backtesting integration
- Custom dashboard layouts per user

### Long-term (3-12 months)
- Mobile native app for iOS/Android
- Voice commands and alerts
- Integration with external trading platforms
- Client-facing portfolio views with white-label options

---

**Specification Status:** ✅ Approved for Implementation
**Next Phase:** Create detailed implementation plan using writing-plans skill