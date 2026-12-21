import { defineConfig } from "vite";
import vue from "@vitejs/plugin-vue";

export default defineConfig(({ command }) => ({
  plugins: [vue()],
  // 开发时页面由 Vite 在 5173 端口提供；构建后页面放在 FastAPI 的 /static 下。
  base: command === "build" ? "/static/" : "/",
  server: {
    port: 5173,
    proxy: {
      "/api": "http://127.0.0.1:8000",
    },
  },
  build: {
    // 构建结果直接写入 FastAPI 当前使用的静态目录。
    outDir: "../app/static",
    emptyOutDir: true,
  },
}));
