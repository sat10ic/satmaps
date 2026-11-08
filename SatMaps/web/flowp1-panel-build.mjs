import { build } from 'vite';
import react from '@vitejs/plugin-react';
import path from 'node:path';
await build({
  configFile: false, envDir: false, publicDir: false, root: path.resolve('web'),
  define: { 'process.env.NODE_ENV': JSON.stringify('production') },
  plugins: [react()], resolve: { alias: { '@': path.resolve('web/src') } },
  build: { outDir: path.resolve('design/agent_briefs/_preview_flowp1_panel'),
    minify: true, sourcemap: false, reportCompressedSize: false,
    lib: { entry: path.resolve('web/flowp1-preview.tsx'), name: 'FlowP1', formats: ['iife'], fileName: () => 'flowp1.js', cssFileName: 'flowp1' },
  },
});
