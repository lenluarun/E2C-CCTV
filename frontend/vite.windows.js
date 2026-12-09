import {defineConfig} from 'vite';
import react from '@vitejs/plugin-react';
export default defineConfig({
  plugins:[react()],
  publicDir:false,
  build:{
    outDir:'dist-windows',
    lib:{entry:'src/WindowsDashboard.jsx', name:'E2CDashboard', formats:['iife'], fileName:()=>'dashboard.js', cssFileName:'dashboard'},
  },
  define:{'process.env.NODE_ENV':JSON.stringify('production')},
});
