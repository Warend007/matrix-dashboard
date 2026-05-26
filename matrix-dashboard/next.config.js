const path = require('path')

/** @type {import('next').NextConfig} */
const nextConfig = {
  compiler: {
    styledComponents: true,
  },
  env: {
    DASHBOARD_API_URL: process.env.DASHBOARD_API_URL || 'http://localhost:8080',
    WEBSOCKET_URL: process.env.WEBSOCKET_URL || 'ws://localhost:8080',
  },
  turbopack: {
    root: path.join(__dirname, '..'),
  },
}

module.exports = nextConfig
