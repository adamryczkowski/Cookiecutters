import react from "@vitejs/plugin-react-swc";
import process from "node:process";
import { dirname, resolve } from "node:path";
import { fileURLToPath } from "node:url";
import { defineConfig, UserConfig } from "vite";

const __dirname = dirname(fileURLToPath(import.meta.url));

export default defineConfig(() => {
  const isProd = process.env.NODE_ENV === "production";
  const isDev = !isProd;

  // Output to the Python package's frontend directory
  const outDir = resolve(__dirname, "../{{ cookiecutter.package_name }}/frontend");

  return {
    base: "./",
    plugins: [
      react({
        jsxImportSource: "@emotion/react",
      }),
    ],
    define: {
      "process.env.NODE_ENV": JSON.stringify(process.env.NODE_ENV),
    },
    build: {
      minify: isDev ? false : "esbuild",
      outDir,
      emptyOutDir: true,
      sourcemap: isDev,
      lib: {
        entry: "./src/index.tsx",
        name: "{{ cookiecutter.package_name | replace('_', ' ') | title | replace(' ', '') }}",
        formats: ["es"],
        fileName: "index-[hash]",
      },
      ...(!isDev && {
        esbuild: {
          drop: ["console", "debugger"],
          minifyIdentifiers: true,
          minifySyntax: true,
          minifyWhitespace: true,
        },
      }),
    },
  } satisfies UserConfig;
});
