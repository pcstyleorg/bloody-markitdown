import { defineConfig } from 'blume'
import { orama } from 'blume/search'

export default defineConfig({
  title: 'Bloody MarkItDown',
  description: 'Convert documents to Markdown with the native CLI and MCP server.',
  basePath: '/docs',
  deployment: { site: 'https://bloody-markitdown.vercel.app' },
  theme: {
    mode: 'dark',
    accent: 'red',
    fonts: {
      body: { name: 'Manrope', variants: [{ src: 'Manrope.woff2', weight: '200..800' }] },
      display: { name: 'Schibsted', variants: [{ src: 'Schibsted.woff2', weight: '400..900' }] },
    },
  },
  navigation: {
    sidebar: ['/', '/install', '/formats', '/performance', '/development'],
    actions: [{ label: 'GitHub', href: 'https://github.com/pcstyleorg/bloody-markitdown' }],
    cta: { label: 'Download', href: 'https://bloody-markitdown.vercel.app/' },
  },
  search: orama(),
})
