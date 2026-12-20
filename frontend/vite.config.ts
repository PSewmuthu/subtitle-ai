import react from "@vitejs/plugin-react";
import { defineConfig, loadEnv } from "vite";

const env = loadEnv("", process.cwd(), "");

// https://vite.dev/config/
export default defineConfig({
	plugins: [react()],
	server: {
		port: env.UI_PORT ? parseInt(env.UI_PORT) : 5173,
	},
});
