import { defineConfig, transformWithEsbuild } from "vite";
import react from "@vitejs/plugin-react";

export default defineConfig({
  plugins: [
    {
      name: "treat-js-files-as-jsx",
      enforce: "pre",
      async transform(code, id) {
        const cleanId = id.split("?")[0];
        if (!cleanId.match(/[/\\]src[/\\].*\.js$/)) return null;
        return transformWithEsbuild(code, cleanId, {
          loader: "jsx",
          jsx: "automatic",
        });
      },
    },
    react({ include: /\.(js|mjs)$/ }),
  ],
  optimizeDeps: {
    esbuildOptions: {
      loader: {
        ".js": "jsx",
      },
    },
  },
  server: {
    port: 5173,
    proxy: {
      "/api": {
        target: "http://127.0.0.1:8000",
        changeOrigin: true,
      },
    },
  },
});
