import {defineConfig} from 'vite'
import react from '@vitejs/plugin-react'
import tailwindcss from '@tailwindcss/vite'
import svgr from 'vite-plugin-svgr';

// Read envs for dev server (these are provided by docker-compose)
const DEV_HOST = process.env.VITE_DEV_HOST ?? '0.0.0.0'             // where Vite binds
const DEV_PORT = Number(process.env.VITE_DEV_PORT ?? 3000)         // external map 3000:3000

// Backend proxy
const BACKEND_API_URL = `http://${process.env.VITE_BACKEND_API_URL ?? 'sgc-energy-backend:5001'}`
const OPTIMIZATION_API_URL = `http://${process.env.VITE_OPTIMIZATION_API_URL ?? 'sgc-energy-optimization:6000'}`


// https://vite.dev/config/
export default defineConfig({
    plugins: [
        react(),
        tailwindcss(),
        svgr()
    ],
    clearScreen: false,
    server: {
        host: DEV_HOST,         // 0.0.0.0 so it’s reachable from host
        port: DEV_PORT,
        strictPort: true,
        watch: {
            usePolling: true,   // crucial for Docker bind mounts
            interval: 100       // ms
        },
        proxy: {
            '/api/backend': {
                target: BACKEND_API_URL,
                changeOrigin: false,
                rewrite: (p) => p.replace(/^\/api\/backend/, ''),
            },
            '/api/opt': {
                target: OPTIMIZATION_API_URL,
                changeOrigin: false,
                rewrite: (p) => p.replace(/^\/api\/opt/, ''),
            },
        },
    },
})
